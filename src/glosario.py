"""Glosario corto de IFRS 9 que usa el agente para explicar conceptos.

Cada entrada tiene:
- titulo: nombre del concepto
- sinonimos: palabras con las que la gente lo pregunta (sin tildes y en minúscula)
- definicion: explicación en pocas líneas
- en_el_reporte: dónde se ve el concepto en data/reporte_riesgo.csv
"""

GLOSARIO = {
    "ifrs9": {
        "titulo": "IFRS 9",
        "sinonimos": ["ifrs 9", "ifrs9", "niif 9", "niif9"],
        "definicion": (
            "Norma contable internacional para instrumentos financieros. En riesgo de "
            "crédito pide reconocer provisiones por pérdida esperada (ECL) desde que se "
            "otorga el crédito, sin esperar a que el cliente caiga en default."
        ),
        "en_el_reporte": "Todo el reporte sigue esa lógica: PD, LGD, etapas y ECL por segmento.",
    },
    "pd": {
        "titulo": "PD (probabilidad de default)",
        "sinonimos": ["pd", "probabilidad de default", "probabilidad de incumplimiento"],
        "definicion": (
            "Probabilidad de que un cliente caiga en default en un horizonte dado. IFRS 9 "
            "usa la PD a 12 meses para la etapa 1 y la PD de toda la vida del crédito "
            "para las etapas 2 y 3."
        ),
        "en_el_reporte": "Columna pd_12m_pct: PD a 12 meses promedio del segmento, en %.",
    },
    "lgd": {
        "titulo": "LGD (pérdida dado el default)",
        "sinonimos": ["lgd", "perdida dado el default", "severidad"],
        "definicion": (
            "Porcentaje de la exposición que se pierde si el cliente cae en default, "
            "después de recuperar lo que se pueda (garantías, pagos, venta de cartera)."
        ),
        "en_el_reporte": "Columna lgd_pct. Es baja en Hipotecario porque la vivienda respalda el crédito.",
    },
    "ead": {
        "titulo": "EAD (exposición al default)",
        "sinonimos": ["ead", "exposicion al default", "exposicion al incumplimiento"],
        "definicion": (
            "Monto que el banco tendría expuesto en el momento del default. En productos "
            "con línea disponible, como tarjetas, incluye una parte de la línea no usada "
            "(el CCF)."
        ),
        "en_el_reporte": "Se aproxima con saldo_mm, el saldo del segmento en millones de soles.",
    },
    "ccf": {
        "titulo": "CCF (factor de conversión de crédito)",
        "sinonimos": ["ccf", "factor de conversion"],
        "definicion": (
            "Proporción de la línea no utilizada que se espera que el cliente use antes "
            "del default. Sirve para calcular la EAD de tarjetas y líneas revolventes."
        ),
        "en_el_reporte": "No está en este reporte: se asume EAD igual al saldo.",
    },
    "ecl": {
        "titulo": "ECL (pérdida crediticia esperada)",
        "sinonimos": ["ecl", "perdida esperada", "perdida crediticia esperada", "provision", "provisiones"],
        "definicion": (
            "Provisión que pide IFRS 9. En su forma más simple es PD x LGD x EAD. En la "
            "etapa 1 se usa la PD a 12 meses y en las etapas 2 y 3 la pérdida de toda la "
            "vida del crédito."
        ),
        "en_el_reporte": "Columna ecl_mm, en millones de soles, y cobertura_pct = ECL / saldo.",
    },
    "etapas": {
        "titulo": "Etapas 1, 2 y 3",
        "sinonimos": ["etapa", "etapas", "stage", "stages", "etapa 1", "etapa 2", "etapa 3"],
        "definicion": (
            "IFRS 9 clasifica cada crédito en tres etapas. Etapa 1: sin aumento "
            "significativo del riesgo, ECL a 12 meses. Etapa 2: el riesgo subió de forma "
            "significativa desde el origen, ECL de vida. Etapa 3: crédito deteriorado o en "
            "default, ECL de vida y los intereses se calculan sobre el saldo neto de provisión."
        ),
        "en_el_reporte": "Columnas pct_etapa1, pct_etapa2 y pct_etapa3: % del saldo en cada etapa.",
    },
    "sicr": {
        "titulo": "SICR (aumento significativo del riesgo de crédito)",
        "sinonimos": ["sicr", "aumento significativo", "incremento significativo"],
        "definicion": (
            "Criterio para pasar un crédito de etapa 1 a etapa 2. Se compara el riesgo de "
            "hoy con el que tenía al otorgarse, por ejemplo con el cambio en la PD de vida. "
            "La norma presume que hay SICR si el cliente tiene más de 30 días de atraso."
        ),
        "en_el_reporte": "Cuando la PD de un segmento sube, crece su pct_etapa2 (mira Pyme en los últimos meses).",
    },
    "default": {
        "titulo": "Default (incumplimiento)",
        "sinonimos": ["default", "incumplimiento"],
        "definicion": (
            "Situación en la que el cliente no paga. IFRS 9 deja que cada banco lo defina, "
            "pero presume que hay default con más de 90 días de atraso, salvo que se "
            "demuestre otra cosa."
        ),
        "en_el_reporte": "Los créditos en default están en la etapa 3 (pct_etapa3).",
    },
    "forward_looking": {
        "titulo": "Información prospectiva (forward-looking)",
        "sinonimos": ["forward looking", "forward-looking", "prospectiva", "escenarios macroeconomicos", "escenarios"],
        "definicion": (
            "IFRS 9 pide que la ECL refleje lo que se espera del futuro, no solo la historia. "
            "Por eso la PD se ajusta con escenarios macroeconómicos (base, optimista y "
            "pesimista) ponderados por su probabilidad."
        ),
        "en_el_reporte": "Este reporte sintético no incluye escenarios: es una buena idea para extenderlo.",
    },
    "cobertura": {
        "titulo": "Cobertura",
        "sinonimos": ["cobertura", "ratio de cobertura"],
        "definicion": (
            "Provisión dividida entre el saldo. Dice cuántos soles de provisión hay por "
            "cada 100 soles prestados. Aquí se calcula como ECL / saldo."
        ),
        "en_el_reporte": "Columna cobertura_pct.",
    },
    "mora": {
        "titulo": "Mora",
        "sinonimos": ["mora", "morosidad", "atraso"],
        "definicion": (
            "Porcentaje del saldo con pagos atrasados. Es un indicador observado, mientras "
            "que la PD es una estimación de lo que puede pasar en los próximos 12 meses."
        ),
        "en_el_reporte": "Columna mora_30_pct: saldo con más de 30 días de atraso, en %.",
    },
}
