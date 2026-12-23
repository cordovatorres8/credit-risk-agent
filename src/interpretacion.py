"""Cómo entiende el agente una pregunta.

La interpretación es un objeto con campos fijos (intención, operación, métrica,
segmento, mes y concepto). Se puede llenar de dos formas:
- con reglas de palabras clave (modo prueba, no necesita clave de API), o
- con un modelo de lenguaje que devuelve la misma estructura (modo LLM).

En ambos casos el resto del grafo funciona igual.
"""

import re
import unicodedata
from typing import Literal, Optional

from pydantic import BaseModel, Field

from config import METRICAS, NOMBRE_MES, SEGMENTOS
from glosario import GLOSARIO

Intencion = Literal["datos", "concepto", "ambos", "fuera_de_alcance"]
Operacion = Literal["cambio", "ranking", "valor", "serie", "resumen"]


class Interpretacion(BaseModel):
    """Lo que el agente entendió de la pregunta."""

    intencion: Intencion = Field(description="datos: consultar la tabla; concepto: explicar IFRS 9; ambos; o fuera_de_alcance")
    operacion: Optional[Operacion] = Field(None, description="Tipo de consulta a la tabla, si intencion es datos o ambos")
    direccion: Literal["sube", "baja"] = Field("sube", description="sube: subidas o de mayor a menor; baja: bajadas o de menor a mayor")
    metrica: Literal[tuple(METRICAS)] = Field("pd", description="Métrica de la tabla")
    segmento: Optional[Literal[tuple(SEGMENTOS)]] = Field(None, description="Segmento mencionado, si hay uno")
    mes: Optional[str] = Field(None, description="Mes en formato AAAA-MM; vacío para el último mes")
    concepto: Optional[Literal[tuple(GLOSARIO)]] = Field(None, description="Concepto de IFRS 9 a explicar")


def normalizar(texto: str) -> str:
    """Minúsculas, sin tildes y sin signos, para comparar palabras."""
    texto = unicodedata.normalize("NFKD", texto.lower())
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9\- ]", " ", texto)


def _contiene(texto: str, frases) -> bool:
    return any(re.search(rf"\b{re.escape(f)}\b", texto) for f in frases)


DISPARADORES_CONCEPTO = [
    "que es", "que son", "que significa", "significa", "explica", "explicame", "define",
    "definicion", "para que sirve", "como se calcula", "diferencia", "en que consiste",
]
PALABRAS_SUBE = ["subio", "sube", "subieron", "subida", "alza", "aumento", "aumentaron",
                 "crecio", "crecieron", "empeoro", "empeoraron", "incremento", "se elevo"]
# "baja" queda fuera a propósito: "la PD más baja" es un ranking, no una bajada.
PALABRAS_BAJA = ["bajo", "bajaron", "bajada", "disminuyo", "disminuyeron", "cayo", "cayeron",
                 "mejoro", "mejoraron", "redujo"]
PALABRAS_MAYOR = ["mayor", "mas alta", "mas alto", "maxima", "maximo", "peor", "mas riesgoso", "mas riesgosa"]
PALABRAS_MENOR = ["menor", "mas baja", "mas bajo", "minima", "minimo", "mejor", "menos riesgoso", "menos riesgosa"]
PALABRAS_SERIE = ["evolucion", "tendencia", "historia", "historico", "ultimos meses", "en el ano", "durante el ano"]
PALABRAS_RESUMEN = ["resumen", "como esta", "como estamos", "como va", "panorama", "foto del mes"]

SINONIMOS_METRICA = {
    "etapa2": ["etapa 2", "stage 2"],
    "etapa3": ["etapa 3", "stage 3"],
    "cobertura": ["cobertura"],
    "ecl": ["ecl", "perdida esperada", "provision", "provisiones"],
    "mora": ["mora", "morosidad", "atraso"],
    "saldo": ["saldo", "cartera", "colocaciones"],
    "pd": ["pd", "probabilidad de default", "probabilidad de incumplimiento"],
}
SINONIMOS_SEGMENTO = {
    "Corporativo": ["corporativo", "corporativa", "corporativos"],
    "Empresas": ["empresas", "empresa", "mediana empresa"],
    "Pyme": ["pyme", "pymes", "mype", "mypes"],
    "Consumo": ["consumo"],
    "Tarjetas": ["tarjetas", "tarjeta", "tarjetas de credito"],
    "Hipotecario": ["hipotecario", "hipotecarios", "hipoteca", "hipotecas", "vivienda"],
}


def _buscar(texto: str, sinonimos: dict) -> Optional[str]:
    for clave, palabras in sinonimos.items():
        if _contiene(texto, palabras):
            return clave
    return None


def _buscar_concepto(texto: str) -> Optional[str]:
    # Se prueban primero los sinónimos más largos ("perdida esperada" antes que "pd").
    candidatos = [(s, clave) for clave, e in GLOSARIO.items() for s in e["sinonimos"]]
    for sinonimo, clave in sorted(candidatos, key=lambda x: -len(x[0])):
        if re.search(rf"\b{re.escape(sinonimo)}\b", texto):
            return clave
    return None


def _buscar_mes(texto: str, meses: list[str]) -> Optional[str]:
    """Convierte 'este mes', 'mes pasado' o 'junio 2026' en AAAA-MM."""
    if _contiene(texto, ["mes pasado", "mes anterior"]):
        return meses[-2]
    for numero, nombre in NOMBRE_MES.items():
        coincidencia = re.search(rf"\b{nombre}\b(?:\s+(?:de\s+|del\s+)?(\d{{4}}))?", texto)
        if coincidencia:
            anio = coincidencia.group(1)
            candidatos = [m for m in meses if int(m[5:]) == numero and (anio is None or m[:4] == anio)]
            return candidatos[-1] if candidatos else None
    return None  # vacío = último mes ("este mes")


def interpretar_con_reglas(pregunta: str, meses: list[str]) -> Interpretacion:
    """Modo prueba: interpreta la pregunta solo con palabras clave."""
    t = normalizar(pregunta)

    segmento = _buscar(t, SINONIMOS_SEGMENTO)
    metrica = _buscar(t, SINONIMOS_METRICA)
    mes = _buscar_mes(t, meses)
    concepto = _buscar_concepto(t)
    pide_concepto = _contiene(t, DISPARADORES_CONCEPTO) and concepto is not None

    if _contiene(t, PALABRAS_SUBE):
        operacion, direccion = "cambio", "sube"
    elif _contiene(t, PALABRAS_BAJA):
        operacion, direccion = "cambio", "baja"
    elif _contiene(t, PALABRAS_MAYOR):
        operacion, direccion = "ranking", "sube"
    elif _contiene(t, PALABRAS_MENOR):
        operacion, direccion = "ranking", "baja"
    elif _contiene(t, PALABRAS_SERIE):
        operacion, direccion = "serie", "sube"
    elif _contiene(t, PALABRAS_RESUMEN):
        operacion, direccion = "resumen", "sube"
    elif segmento or (metrica and not pide_concepto):
        operacion, direccion = "valor", "sube"
    else:
        operacion, direccion = None, "sube"

    # Con un segmento, "¿subió la PD de Pyme?" se responde con su valor y su cambio.
    if segmento and operacion in ("cambio", "ranking"):
        operacion = "valor"
    # La evolución necesita un segmento; sin él se muestra el ranking del mes.
    if operacion == "serie" and segmento is None:
        operacion = "ranking"
    # "¿Cuál es la PD?" sin segmento ni operación: foto del mes.
    if operacion == "valor" and segmento is None:
        operacion = "resumen"

    if pide_concepto and operacion and segmento:
        intencion = "ambos"
    elif pide_concepto:
        intencion, operacion = "concepto", None
    elif operacion:
        intencion = "datos"
    else:
        intencion = "fuera_de_alcance"

    return Interpretacion(
        intencion=intencion,
        operacion=operacion,
        direccion=direccion,
        metrica=metrica or "pd",
        segmento=segmento,
        mes=mes,
        concepto=concepto if intencion in ("concepto", "ambos") else None,
    )
