"""Genera el reporte mensual sintético de riesgo de crédito.

Crea data/reporte_riesgo.csv con una fila por segmento y por mes. Los números
son inventados, pero se calculan de forma coherente entre sí (la ECL sale de la
PD, la LGD y la distribución por etapas).

Uso:
    python src/generar_datos.py
"""

import numpy as np
import pandas as pd

from config import MESES, RUTA_DATOS, SEGMENTOS, SEMILLA


def trayectoria_pd(segmento: str, n_meses: int, rng: np.random.Generator) -> np.ndarray:
    """PD a 12 meses (en %) de un segmento para cada mes.

    Cada segmento tiene una historia distinta, para que el agente tenga algo
    que contar:
    - Pyme sube con fuerza desde agosto.
    - Tarjetas se mantiene estable y salta en el último mes.
    - Hipotecario y Empresas mejoran poco a poco.
    - Corporativo y Consumo se mueven poco.
    """
    base = SEGMENTOS[segmento]["pd_base"]
    t = np.arange(n_meses)
    ruido = rng.normal(0, 0.012, n_meses)  # ruido relativo de 1.2%

    if segmento == "Pyme":
        alza = np.where(t >= 8, (t - 7) * 0.09, 0.0)  # +9% relativo por mes desde agosto
        factor = 1 + alza
    elif segmento == "Tarjetas":
        factor = 1 + np.where(t == n_meses - 1, 0.10, 0.0)  # salto de 10% al final
    elif segmento in ("Hipotecario", "Empresas"):
        factor = 1 - 0.008 * t  # mejora de 0.8% relativo por mes
    elif segmento == "Consumo":
        factor = 1 + 0.05 * np.sin(t / (n_meses - 1) * np.pi)  # sube a mitad de año y vuelve
    else:
        factor = np.ones(n_meses)

    return base * factor * (1 + ruido)


def generar(semilla: int = SEMILLA) -> pd.DataFrame:
    rng = np.random.default_rng(semilla)
    n = len(MESES)
    filas = []

    for segmento, p in SEGMENTOS.items():
        pd_12m = trayectoria_pd(segmento, n, rng)
        saldo = p["saldo"] * np.cumprod(1 + rng.normal(0.004, 0.006, n))
        clientes = p["clientes"] * np.cumprod(1 + rng.normal(0.003, 0.004, n))

        for i, mes in enumerate(MESES):
            pd_frac = pd_12m[i] / 100
            # Etapa 3 (deteriorado) crece con la PD; etapa 2 crece cuando la PD
            # se aleja de su nivel base (aproximación al aumento significativo
            # del riesgo de crédito).
            etapa3 = pd_12m[i] * 0.55 * (1 + rng.normal(0, 0.02))
            etapa2 = p["etapa2_base"] * (pd_12m[i] / p["pd_base"]) ** 1.5
            etapa1 = 100 - etapa2 - etapa3

            # PD de vida: probabilidad de default en toda la vida remanente.
            pd_vida = 1 - (1 - pd_frac) ** p["vida"]
            lgd = p["lgd"] / 100
            ecl = saldo[i] * lgd * (
                etapa1 / 100 * pd_frac + etapa2 / 100 * pd_vida + etapa3 / 100 * 1.0
            )
            mora_30 = pd_12m[i] * 0.85 * (1 + rng.normal(0, 0.03))

            filas.append({
                "mes": mes,
                "segmento": segmento,
                "clientes": int(round(clientes[i])),
                "saldo_mm": round(saldo[i], 1),
                "pd_12m_pct": round(pd_12m[i], 2),
                "mora_30_pct": round(mora_30, 2),
                "pct_etapa1": round(etapa1, 1),
                "pct_etapa2": round(etapa2, 1),
                "pct_etapa3": round(etapa3, 1),
                "lgd_pct": p["lgd"],
                "ecl_mm": round(ecl, 1),
                "cobertura_pct": round(ecl / saldo[i] * 100, 2),
            })

    return pd.DataFrame(filas).sort_values(["mes", "segmento"]).reset_index(drop=True)


def main() -> None:
    df = generar()
    RUTA_DATOS.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(RUTA_DATOS, index=False)
    print(f"Reporte guardado en {RUTA_DATOS.relative_to(RUTA_DATOS.parents[1])}: "
          f"{len(df)} filas ({df['segmento'].nunique()} segmentos x {df['mes'].nunique()} meses)")


if __name__ == "__main__":
    main()
