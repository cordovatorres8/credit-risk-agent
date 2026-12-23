"""Herramientas que el agente usa para leer el reporte.

Los números de las respuestas salen siempre de aquí, nunca del modelo de
lenguaje. Cada función devuelve un diccionario con:
- tipo: qué consulta se hizo
- filas: los datos que respaldan la respuesta
- texto: un resumen en español listo para mostrar
"""

from functools import lru_cache

import pandas as pd
from langsmith import traceable

from config import METRICAS, NOMBRE_MES, RUTA_DATOS


@lru_cache(maxsize=1)
def cargar_reporte(ruta: str = str(RUTA_DATOS)) -> pd.DataFrame:
    return pd.read_csv(ruta, dtype={"mes": str})


def meses_disponibles(df: pd.DataFrame) -> list[str]:
    return sorted(df["mes"].unique())


def nombre_mes(mes: str) -> str:
    anio, m = mes.split("-")
    return f"{NOMBRE_MES[int(m)]} {anio}"


def mes_anterior(df: pd.DataFrame, mes: str) -> str | None:
    meses = meses_disponibles(df)
    i = meses.index(mes)
    return meses[i - 1] if i > 0 else None


def _fmt(valor: float, unidad: str) -> str:
    if unidad == "%":
        return f"{valor:.2f}%"
    return f"S/ {valor:,.1f} mm"


def _fmt_cambio(cambio: float, unidad: str) -> str:
    if abs(cambio) < 0.005:
        return "sin cambio"
    signo = "+" if cambio >= 0 else "-"
    if unidad == "%":
        return f"{signo}{abs(cambio):.2f} pp"
    return f"{signo}S/ {abs(cambio):,.1f} mm"


def _tabla_cambios(df: pd.DataFrame, metrica: str, mes: str) -> pd.DataFrame:
    """Valor de la métrica en el mes y en el mes anterior, por segmento."""
    col = METRICAS[metrica]["columna"]
    previo = mes_anterior(df, mes)
    if previo is None:
        raise ValueError(f"{nombre_mes(mes)} es el primer mes del reporte: no hay mes anterior para comparar.")
    actual = df[df["mes"] == mes].set_index("segmento")[col]
    antes = df[df["mes"] == previo].set_index("segmento")[col]
    tabla = pd.DataFrame({"anterior": antes, "actual": actual})
    tabla["cambio"] = (tabla["actual"] - tabla["anterior"]).round(2)
    return tabla


@traceable(run_type="tool", name="cambio_por_segmento")
def cambio_por_segmento(df: pd.DataFrame, metrica: str, mes: str, direccion: str = "sube") -> dict:
    """Segmentos que subieron (o bajaron) la métrica frente al mes anterior."""
    info = METRICAS[metrica]
    tabla = _tabla_cambios(df, metrica, mes)
    previo = mes_anterior(df, mes)
    ascendente = direccion == "baja"
    tabla = tabla.sort_values("cambio", ascending=ascendente)
    elegidos = tabla[tabla["cambio"] > 0] if direccion == "sube" else tabla[tabla["cambio"] < 0]

    verbo = "subieron" if direccion == "sube" else "bajaron"
    if elegidos.empty:
        singular = "subió" if direccion == "sube" else "bajó"
        texto = (f"Ningún segmento {singular} su {info['nombre']} en {nombre_mes(mes)} "
                 f"frente a {nombre_mes(previo)}.")
    else:
        partes = [
            f"{seg} ({_fmt(r.anterior, info['unidad'])} a {_fmt(r.actual, info['unidad'])}, "
            f"{_fmt_cambio(r.cambio, info['unidad'])})"
            for seg, r in elegidos.iterrows()
        ]
        principal = elegidos.index[0]
        n = len(elegidos)
        cuantos = f"{n} segmentos {verbo}" if n > 1 else f"1 segmento {'subió' if direccion == 'sube' else 'bajó'}"
        texto = (f"En {nombre_mes(mes)}, frente a {nombre_mes(previo)}, {cuantos} "
                 f"su {info['nombre']}: " + "; ".join(partes) + ". "
                 f"El mayor cambio fue en {principal}.")

    return {
        "tipo": "cambio",
        "metrica": metrica,
        "mes": mes,
        "mes_anterior": previo,
        "filas": tabla.reset_index().to_dict(orient="records"),
        "texto": texto,
    }


@traceable(run_type="tool", name="ranking_segmentos")
def ranking_segmentos(df: pd.DataFrame, metrica: str, mes: str, direccion: str = "sube") -> dict:
    """Segmentos ordenados por la métrica en un mes (de mayor a menor por defecto)."""
    info = METRICAS[metrica]
    col = info["columna"]
    datos = df[df["mes"] == mes][["segmento", col]].sort_values(col, ascending=direccion == "baja")
    primero = datos.iloc[0]
    palabra = "más alta" if direccion == "sube" else "más baja"
    lista = ", ".join(f"{r.segmento} {_fmt(r[col], info['unidad'])}" for _, r in datos.iterrows())
    texto = (f"En {nombre_mes(mes)}, la {info['nombre']} {palabra} es la de {primero.segmento} "
             f"({_fmt(primero[col], info['unidad'])}). Orden completo: {lista}.")
    return {
        "tipo": "ranking",
        "metrica": metrica,
        "mes": mes,
        "filas": datos.rename(columns={col: "valor"}).to_dict(orient="records"),
        "texto": texto,
    }


@traceable(run_type="tool", name="valor_segmento")
def valor_segmento(df: pd.DataFrame, metrica: str, mes: str, segmento: str) -> dict:
    """Valor de la métrica de un segmento en un mes y su cambio frente al mes anterior."""
    info = METRICAS[metrica]
    col = info["columna"]
    actual = df[(df["mes"] == mes) & (df["segmento"] == segmento)][col].iloc[0]
    previo = mes_anterior(df, mes)
    texto = f"La {info['nombre']} de {segmento} en {nombre_mes(mes)} es {_fmt(actual, info['unidad'])}"
    fila = {"segmento": segmento, "actual": actual}
    if previo is not None:
        antes = df[(df["mes"] == previo) & (df["segmento"] == segmento)][col].iloc[0]
        cambio = round(actual - antes, 2)
        if cambio > 0:
            sentido = "subió"
        elif cambio < 0:
            sentido = "bajó"
        else:
            sentido = "no cambió"
        texto += (f". En {nombre_mes(previo)} era {_fmt(antes, info['unidad'])}, así que {sentido}"
                  + ("" if cambio == 0 else f" {_fmt_cambio(abs(cambio), info['unidad']).lstrip('+')}"))
        fila.update({"anterior": antes, "cambio": cambio})
    return {
        "tipo": "valor",
        "metrica": metrica,
        "mes": mes,
        "mes_anterior": previo,
        "filas": [fila],
        "texto": texto + ".",
    }


@traceable(run_type="tool", name="serie_segmento")
def serie_segmento(df: pd.DataFrame, metrica: str, segmento: str) -> dict:
    """Evolución de la métrica de un segmento en todos los meses del reporte."""
    info = METRICAS[metrica]
    col = info["columna"]
    serie = df[df["segmento"] == segmento][["mes", col]].sort_values("mes")
    inicio, fin = serie.iloc[0], serie.iloc[-1]
    maximo = serie.loc[serie[col].idxmax()]
    cambio = round(fin[col] - inicio[col], 2)
    texto = (f"La {info['nombre']} de {segmento} pasó de {_fmt(inicio[col], info['unidad'])} en "
             f"{nombre_mes(inicio.mes)} a {_fmt(fin[col], info['unidad'])} en {nombre_mes(fin.mes)} "
             f"({_fmt_cambio(cambio, info['unidad'])}). El valor más alto fue "
             f"{_fmt(maximo[col], info['unidad'])} en {nombre_mes(maximo.mes)}.")
    return {
        "tipo": "serie",
        "metrica": metrica,
        "segmento": segmento,
        "filas": serie.rename(columns={col: "valor"}).to_dict(orient="records"),
        "texto": texto,
    }


@traceable(run_type="tool", name="resumen_mes")
def resumen_mes(df: pd.DataFrame, mes: str) -> dict:
    """Foto del mes: saldo, ECL y cobertura total, y la PD y su cambio por segmento."""
    datos = df[df["mes"] == mes]
    saldo = datos["saldo_mm"].sum()
    ecl = datos["ecl_mm"].sum()
    cambios = _tabla_cambios(df, "pd", mes) if mes_anterior(df, mes) else None
    partes = []
    for _, r in datos.sort_values("pd_12m_pct", ascending=False).iterrows():
        linea = f"{r.segmento} {r.pd_12m_pct:.2f}%"
        if cambios is not None:
            linea += f" ({_fmt_cambio(cambios.loc[r.segmento, 'cambio'], '%')})"
        partes.append(linea)
    texto = (f"Resumen de {nombre_mes(mes)}: saldo total S/ {saldo:,.1f} mm, ECL S/ {ecl:,.1f} mm "
             f"y cobertura {ecl / saldo * 100:.2f}%. PD a 12 meses por segmento: " + ", ".join(partes) + ".")
    return {
        "tipo": "resumen",
        "mes": mes,
        "filas": datos.to_dict(orient="records"),
        "texto": texto,
    }
