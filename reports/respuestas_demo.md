# Respuestas de ejemplo del agente

Generado con `python src/preguntar.py --demo`. Datos sintéticos.

## ¿Qué segmento subió su PD este mes?

- Modo: `prueba`
- Intención: `datos`
- Camino en el grafo: `interpretar -> consultar_tabla -> responder`

> En noviembre 2026, frente a octubre 2026, 3 segmentos subieron su PD a 12 meses: Tarjetas (5.87% a 6.37%, +0.50 pp); Pyme (4.46% a 4.83%, +0.37 pp); Empresas (1.26% a 1.27%, +0.01 pp). El mayor cambio fue en Tarjetas.

## ¿Qué segmento tiene la PD más baja?

- Modo: `prueba`
- Intención: `datos`
- Camino en el grafo: `interpretar -> consultar_tabla -> responder`

> En noviembre 2026, la PD a 12 meses más baja es la de Corporativo (0.55%). Orden completo: Corporativo 0.55%, Hipotecario 1.01%, Empresas 1.27%, Consumo 4.28%, Pyme 4.83%, Tarjetas 6.37%.

## ¿Cómo fue la evolución de la PD de Pyme?

- Modo: `prueba`
- Intención: `datos`
- Camino en el grafo: `interpretar -> consultar_tabla -> responder`

> La PD a 12 meses de Pyme pasó de 3.65% en diciembre 2025 a 4.83% en noviembre 2026 (+1.18 pp). El valor más alto fue 4.83% en noviembre 2026.

## ¿Cuál es la mora de Tarjetas?

- Modo: `prueba`
- Intención: `datos`
- Camino en el grafo: `interpretar -> consultar_tabla -> responder`

> La mora mayor a 30 días de Tarjetas en noviembre 2026 es 5.46%. En octubre 2026 era 5.43%, así que subió 0.03 pp.

## ¿Qué es la etapa 2?

- Modo: `prueba`
- Intención: `concepto`
- Camino en el grafo: `interpretar -> explicar_concepto -> responder`

> Etapas 1, 2 y 3: IFRS 9 clasifica cada crédito en tres etapas. Etapa 1: sin aumento significativo del riesgo, ECL a 12 meses. Etapa 2: el riesgo subió de forma significativa desde el origen, ECL de vida. Etapa 3: crédito deteriorado o en default, ECL de vida y los intereses se calculan sobre el saldo neto de provisión. En el reporte: Columnas pct_etapa1, pct_etapa2 y pct_etapa3: % del saldo en cada etapa.

## Explícame qué es la pérdida esperada y cuánta ECL tiene Pyme este mes

- Modo: `prueba`
- Intención: `ambos`
- Camino en el grafo: `interpretar -> consultar_tabla -> explicar_concepto -> responder`

> La pérdida esperada (ECL) de Pyme en noviembre 2026 es S/ 177.4 mm. En octubre 2026 era S/ 161.6 mm, así que subió S/ 15.8 mm.
>
> ECL (pérdida crediticia esperada): Provisión que pide IFRS 9. En su forma más simple es PD x LGD x EAD. En la etapa 1 se usa la PD a 12 meses y en las etapas 2 y 3 la pérdida de toda la vida del crédito. En el reporte: Columna ecl_mm, en millones de soles, y cobertura_pct = ECL / saldo.

## ¿Cuál es el tipo de cambio hoy?

- Modo: `prueba`
- Intención: `fuera_de_alcance`
- Camino en el grafo: `interpretar -> responder`

> Solo puedo responder sobre el reporte de riesgo de crédito (PD, mora, ECL, saldo, cobertura y etapas por segmento) y explicar conceptos de IFRS 9. Prueba con: "¿Qué segmento subió su PD este mes?" o "¿Qué es la etapa 2?".
