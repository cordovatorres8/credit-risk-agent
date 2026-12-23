import pandas as pd
import pytest
from langchain_core.messages import AIMessage

import herramientas as h
from agente import construir_agente, preguntar
from generar_datos import generar
from interpretacion import Interpretacion, interpretar_con_reglas


@pytest.fixture(scope="module")
def df():
    return generar()


@pytest.fixture(scope="module")
def meses(df):
    return h.meses_disponibles(df)


@pytest.fixture(scope="module")
def agente(df):
    return construir_agente(df=df, modo="prueba")


def test_datos_coherentes(df):
    assert len(df) == 72
    etapas = df["pct_etapa1"] + df["pct_etapa2"] + df["pct_etapa3"]
    assert ((etapas - 100).abs() <= 0.2).all()
    cobertura = (df["ecl_mm"] / df["saldo_mm"] * 100).round(2)
    assert ((cobertura - df["cobertura_pct"]).abs() <= 0.02).all()


@pytest.mark.parametrize("pregunta, intencion, operacion", [
    ("¿Qué segmento subió su PD este mes?", "datos", "cambio"),
    ("¿Qué segmento tiene la PD más baja?", "datos", "ranking"),
    ("¿Cuál es la mora de Tarjetas?", "datos", "valor"),
    ("¿Cómo fue la evolución de la PD de Pyme?", "datos", "serie"),
    ("¿Qué es la etapa 2?", "concepto", None),
    ("Explícame qué es la pérdida esperada y cuánta ECL tiene Pyme", "ambos", "valor"),
    ("¿Cuál es el tipo de cambio?", "fuera_de_alcance", None),
])
def test_router_con_reglas(pregunta, intencion, operacion, meses):
    i = interpretar_con_reglas(pregunta, meses)
    assert i.intencion == intencion
    assert i.operacion == operacion


def test_mes_por_nombre(meses):
    assert interpretar_con_reglas("PD de Pyme en junio", meses).mes == "2026-06"
    assert interpretar_con_reglas("PD de Pyme el mes pasado", meses).mes == meses[-2]
    assert interpretar_con_reglas("PD de Pyme este mes", meses).mes is None


def test_segmentos_que_subieron(df, meses):
    r = h.cambio_por_segmento(df, "pd", meses[-1], "sube")
    tabla = pd.DataFrame(r["filas"]).set_index("segmento")
    esperado = df[df.mes == meses[-1]].set_index("segmento")["pd_12m_pct"] - \
        df[df.mes == meses[-2]].set_index("segmento")["pd_12m_pct"]
    assert tabla["cambio"].idxmax() == esperado.idxmax()
    assert esperado.idxmax() in r["texto"]


def test_camino_por_intencion(agente):
    assert preguntar(agente, "¿Qué segmento subió su PD este mes?")["ruta"] == \
        ["interpretar", "consultar_tabla", "responder"]
    assert preguntar(agente, "¿Qué es SICR?")["ruta"] == \
        ["interpretar", "explicar_concepto", "responder"]
    assert preguntar(agente, "Explícame qué es la PD y cuál es la PD de Pyme")["ruta"] == \
        ["interpretar", "consultar_tabla", "explicar_concepto", "responder"]
    assert preguntar(agente, "Hola, ¿cómo te llamas?")["ruta"] == ["interpretar", "responder"]


def test_primer_mes_sin_comparacion(agente, meses):
    r = preguntar(agente, "¿Qué segmento subió su PD en diciembre 2025?")
    assert "primer mes" in r["respuesta"]


class LLMFalso:
    """Imita un modelo de chat para probar el modo LLM sin clave de API."""

    def __init__(self, interpretacion, falla=False):
        self.interpretacion = interpretacion
        self.falla = falla

    def with_structured_output(self, esquema):
        padre = self

        class Estructurado:
            def invoke(self, mensajes):
                if padre.falla:
                    raise RuntimeError("sin conexión")
                return padre.interpretacion

        return Estructurado()

    def invoke(self, mensajes):
        if self.falla:
            raise RuntimeError("sin conexión")
        hechos = mensajes[-1].content.split("Hechos:\n", 1)[1]
        return AIMessage(content="Según el reporte: " + hechos)


def test_modo_llm_usa_herramientas(df, meses):
    interp = Interpretacion(intencion="datos", operacion="cambio", metrica="pd")
    agente = construir_agente(llm=LLMFalso(interp), df=df)
    r = preguntar(agente, "¿qué segmento empeoró?")
    assert r["modo"] == "llm"
    assert r["respuesta"].startswith("Según el reporte:")
    assert "Tarjetas" in r["respuesta"]


def test_modo_llm_falla_y_sigue_con_reglas(df):
    agente = construir_agente(llm=LLMFalso(None, falla=True), df=df)
    r = preguntar(agente, "¿Qué segmento subió su PD este mes?")
    assert r["interpretacion"]["operacion"] == "cambio"
    assert "Tarjetas" in r["respuesta"]
