"""Agente con LangGraph que responde preguntas sobre el reporte de riesgo.

El grafo tiene cuatro nodos:

    interpretar -> (datos)    -> consultar_tabla -> responder
                -> (concepto) -> explicar_concepto -> responder
                -> (ambos)    -> consultar_tabla -> explicar_concepto -> responder
                -> (fuera de alcance) -> responder

La decisión de qué camino seguir la toma el nodo interpretar: con reglas en
modo prueba o con un LLM si hay clave configurada.
"""

import operator
from typing import Annotated, Optional, TypedDict

import pandas as pd
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import END, START, StateGraph

import herramientas as h
from config import METRICAS, SEGMENTOS
from glosario import GLOSARIO
from interpretacion import Interpretacion, interpretar_con_reglas
from llm import crear_llm, modo_configurado


class Estado(TypedDict, total=False):
    pregunta: str
    modo: str
    interpretacion: dict
    datos: Optional[dict]
    concepto: Optional[dict]
    respuesta: str
    ruta: Annotated[list[str], operator.add]  # nodos visitados, para ver el camino


MENSAJE_FUERA = (
    "Solo puedo responder sobre el reporte de riesgo de crédito (PD, mora, ECL, saldo, "
    "cobertura y etapas por segmento) y explicar conceptos de IFRS 9. Prueba con: "
    "\"¿Qué segmento subió su PD este mes?\" o \"¿Qué es la etapa 2?\"."
)


def _prompt_interpretar(meses: list[str]) -> str:
    return (
        "Eres el enrutador de un agente de riesgo de crédito. Lee la pregunta y llena la "
        "estructura pedida. Reglas:\n"
        "- intencion=datos si pide números del reporte; concepto si pide explicar un término "
        "de IFRS 9; ambos si pide las dos cosas; fuera_de_alcance si no trata de esto.\n"
        "- operacion: cambio (qué segmentos subieron o bajaron frente al mes anterior), "
        "ranking (mayor o menor valor), valor (un segmento), serie (evolución de un segmento), "
        "resumen (foto del mes).\n"
        f"- Segmentos válidos: {', '.join(SEGMENTOS)}.\n"
        f"- Métricas válidas: {', '.join(METRICAS)}. Si no dice cuál, usa pd.\n"
        f"- Meses disponibles: {meses[0]} a {meses[-1]}. 'Este mes' es {meses[-1]}: deja mes vacío. "
        f"'Mes pasado' es {meses[-2]}.\n"
        f"- Conceptos válidos: {', '.join(GLOSARIO)}."
    )


def construir_agente(llm=None, df: Optional[pd.DataFrame] = None, modo: Optional[str] = None):
    """Arma y compila el grafo.

    llm: modelo de chat de LangChain. Si es None y el modo es 'llm', se crea uno.
    df: reporte a usar. Si es None, se lee data/reporte_riesgo.csv.
    modo: 'prueba' o 'llm'. Si es None, se decide con las variables de entorno.
    """
    df = h.cargar_reporte() if df is None else df
    meses = h.meses_disponibles(df)
    modo = modo or ("llm" if llm is not None else modo_configurado())
    if modo == "llm" and llm is None:
        llm = crear_llm()

    def interpretar(estado: Estado) -> dict:
        if modo == "llm":
            try:
                estructurado = llm.with_structured_output(Interpretacion)
                interp = estructurado.invoke([
                    SystemMessage(_prompt_interpretar(meses)),
                    HumanMessage(estado["pregunta"]),
                ])
                if interp.mes not in meses:
                    interp.mes = None
            except Exception as error:  # si el LLM falla, el agente sigue con reglas
                print(f"[aviso] el LLM no pudo interpretar la pregunta ({error}); se usan reglas.")
                interp = interpretar_con_reglas(estado["pregunta"], meses)
        else:
            interp = interpretar_con_reglas(estado["pregunta"], meses)
        return {"interpretacion": interp.model_dump(), "modo": modo, "ruta": ["interpretar"]}

    def consultar_tabla(estado: Estado) -> dict:
        i = estado["interpretacion"]
        mes = i["mes"] or meses[-1]
        op, metrica, segmento = i["operacion"], i["metrica"], i["segmento"]
        try:
            if op == "cambio":
                datos = h.cambio_por_segmento(df, metrica, mes, i["direccion"])
            elif op == "ranking":
                datos = h.ranking_segmentos(df, metrica, mes, i["direccion"])
            elif op == "valor" and segmento:
                datos = h.valor_segmento(df, metrica, mes, segmento)
            elif op == "serie" and segmento:
                datos = h.serie_segmento(df, metrica, segmento)
            else:
                datos = h.resumen_mes(df, mes)
        except ValueError as error:
            datos = {"tipo": "error", "filas": [], "texto": str(error)}
        return {"datos": datos, "ruta": ["consultar_tabla"]}

    def explicar_concepto(estado: Estado) -> dict:
        clave = estado["interpretacion"].get("concepto")
        if clave in GLOSARIO:
            entrada = GLOSARIO[clave]
            texto = f"{entrada['titulo']}: {entrada['definicion']} En el reporte: {entrada['en_el_reporte']}"
        else:
            disponibles = ", ".join(e["titulo"] for e in GLOSARIO.values())
            texto = f"No tengo ese concepto en el glosario. Puedo explicar: {disponibles}."
        return {"concepto": {"clave": clave, "texto": texto}, "ruta": ["explicar_concepto"]}

    def responder(estado: Estado) -> dict:
        partes = []
        if estado.get("datos"):
            partes.append(estado["datos"]["texto"])
        if estado.get("concepto"):
            partes.append(estado["concepto"]["texto"])
        if not partes:
            return {"respuesta": MENSAJE_FUERA, "ruta": ["responder"]}

        hechos = "\n\n".join(partes)
        if modo == "llm":
            try:
                mensaje = llm.invoke([
                    SystemMessage(
                        "Responde en español, en dos a cuatro oraciones, usando SOLO los hechos "
                        "dados. No inventes números ni agregues datos que no estén en los hechos."
                    ),
                    HumanMessage(f"Pregunta: {estado['pregunta']}\n\nHechos:\n{hechos}"),
                ])
                return {"respuesta": mensaje.content, "ruta": ["responder"]}
            except Exception as error:
                print(f"[aviso] el LLM no pudo redactar ({error}); se devuelven los hechos.")
        return {"respuesta": hechos, "ruta": ["responder"]}

    def ruta_desde_interpretar(estado: Estado) -> str:
        intencion = estado["interpretacion"]["intencion"]
        return {"datos": "consultar_tabla", "ambos": "consultar_tabla",
                "concepto": "explicar_concepto"}.get(intencion, "responder")

    def ruta_desde_tabla(estado: Estado) -> str:
        return "explicar_concepto" if estado["interpretacion"]["intencion"] == "ambos" else "responder"

    grafo = StateGraph(Estado)
    grafo.add_node("interpretar", interpretar)
    grafo.add_node("consultar_tabla", consultar_tabla)
    grafo.add_node("explicar_concepto", explicar_concepto)
    grafo.add_node("responder", responder)

    grafo.add_edge(START, "interpretar")
    grafo.add_conditional_edges("interpretar", ruta_desde_interpretar,
                                ["consultar_tabla", "explicar_concepto", "responder"])
    grafo.add_conditional_edges("consultar_tabla", ruta_desde_tabla, ["explicar_concepto", "responder"])
    grafo.add_edge("explicar_concepto", "responder")
    grafo.add_edge("responder", END)
    return grafo.compile()


def preguntar(agente, pregunta: str) -> dict:
    """Ejecuta el agente con una pregunta y devuelve el estado final."""
    return agente.invoke(
        {"pregunta": pregunta, "ruta": []},
        config={"run_name": "agente_riesgo_credito", "tags": ["credit-risk-agent"]},
    )
