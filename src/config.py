"""Parámetros del reporte sintético y rutas del proyecto."""

from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
RUTA_DATOS = RAIZ / "data" / "reporte_riesgo.csv"
CARPETA_REPORTES = RAIZ / "reports"
CARPETA_IMG = CARPETA_REPORTES / "img"

SEMILLA = 2026

# 12 cierres de mes. El último es "este mes" para el agente.
MESES = [
    "2025-12", "2026-01", "2026-02", "2026-03", "2026-04", "2026-05",
    "2026-06", "2026-07", "2026-08", "2026-09", "2026-10", "2026-11",
]

NOMBRE_MES = {
    1: "enero", 2: "febrero", 3: "marzo", 4: "abril", 5: "mayo", 6: "junio",
    7: "julio", 8: "agosto", 9: "septiembre", 10: "octubre", 11: "noviembre",
    12: "diciembre",
}

# Parámetros de cada segmento (valores inventados, pero en rangos razonables).
#   pd_base: PD a 12 meses del primer mes, en %
#   lgd: pérdida dado el default, en %
#   vida: vida remanente promedio en años (para la PD de vida de la etapa 2)
#   saldo: saldo del primer mes en millones de soles
#   clientes: número de clientes del primer mes
#   etapa2_base: % del saldo en etapa 2 cuando la PD está en su nivel base
SEGMENTOS = {
    "Corporativo": {"pd_base": 0.55, "lgd": 40, "vida": 3, "saldo": 12000, "clientes": 850, "etapa2_base": 4.0},
    "Empresas": {"pd_base": 1.40, "lgd": 45, "vida": 4, "saldo": 8000, "clientes": 6200, "etapa2_base": 6.0},
    "Pyme": {"pd_base": 3.60, "lgd": 55, "vida": 3, "saldo": 3500, "clientes": 48000, "etapa2_base": 10.0},
    "Consumo": {"pd_base": 4.30, "lgd": 65, "vida": 3, "saldo": 4200, "clientes": 310000, "etapa2_base": 9.0},
    "Tarjetas": {"pd_base": 5.80, "lgd": 75, "vida": 2, "saldo": 2600, "clientes": 520000, "etapa2_base": 11.0},
    "Hipotecario": {"pd_base": 1.10, "lgd": 20, "vida": 15, "saldo": 6800, "clientes": 41000, "etapa2_base": 7.0},
}

# Métricas que el agente sabe consultar: columna del CSV, nombre legible y unidad.
METRICAS = {
    "pd": {"columna": "pd_12m_pct", "nombre": "PD a 12 meses", "unidad": "%"},
    "mora": {"columna": "mora_30_pct", "nombre": "mora mayor a 30 días", "unidad": "%"},
    "ecl": {"columna": "ecl_mm", "nombre": "pérdida esperada (ECL)", "unidad": "S/ mm"},
    "saldo": {"columna": "saldo_mm", "nombre": "saldo", "unidad": "S/ mm"},
    "cobertura": {"columna": "cobertura_pct", "nombre": "cobertura (ECL / saldo)", "unidad": "%"},
    "etapa2": {"columna": "pct_etapa2", "nombre": "saldo en etapa 2", "unidad": "%"},
    "etapa3": {"columna": "pct_etapa3", "nombre": "saldo en etapa 3", "unidad": "%"},
}
