# Agente de riesgo de crédito con LangGraph

Proyecto en Python que arma un **agente con LangGraph** capaz de leer un reporte mensual de riesgo de crédito y responder preguntas en español como *"¿Qué segmento subió su PD este mes?"*. El agente decide solo si tiene que **consultar la tabla** o **explicar un concepto de IFRS 9**, y puede dejar las **trazas en LangSmith** para ver paso a paso lo que hizo.

Corre de dos formas:

- **Modo prueba** (por defecto): sin clave de API ni internet. Un enrutador de reglas hace el trabajo del modelo de lenguaje.
- **Modo LLM**: con una clave de un proveedor compatible con la API de OpenAI, el modelo interpreta la pregunta y redacta la respuesta.

En los dos modos **los números salen siempre de la tabla**, nunca del modelo. Eso es lo que evita que el agente invente cifras.

Está pensado para quien trabaja o estudia riesgo de crédito y quiere dar el primer paso con agentes de IA usando un caso conocido.

## Objetivo

- Entender qué es un grafo de LangGraph: estado, nodos y aristas condicionales.
- Separar las tareas del modelo (entender y redactar) de las tareas del código (calcular).
- Tener un agente que funciona sin clave de API, para aprender y probar gratis.
- Activar las trazas de LangSmith con dos variables de entorno.
- Repasar los conceptos básicos de IFRS 9 con un reporte de ejemplo.

## ¿Qué aprenderás?

| Tema | Dónde está |
|---|---|
| Generar un reporte sintético coherente (PD, etapas, ECL) | `src/generar_datos.py` |
| Definir el estado, los nodos y las aristas condicionales del grafo | `src/agente.py` |
| Interpretar preguntas con reglas o con salida estructurada de un LLM | `src/interpretacion.py` |
| Herramientas que leen la tabla con pandas y quedan trazadas en LangSmith | `src/herramientas.py` |
| Glosario corto de IFRS 9 para las explicaciones | `src/glosario.py` |
| Conectar un LLM real solo con variables de entorno | `src/llm.py` y `.env.example` |
| Probar el modo LLM sin clave, con un modelo falso | `tests/test_agente.py` |

## Cómo funciona

```mermaid
flowchart TD
    A(["Pregunta"]) --> B["interpretar<br/>reglas o LLM"]
    B -- "datos" --> C["consultar_tabla<br/>herramientas con pandas"]
    B -- "ambos" --> C
    B -- "concepto" --> D["explicar_concepto<br/>glosario IFRS 9"]
    B -- "fuera de alcance" --> E["responder"]
    C -- "datos" --> E
    C -- "ambos" --> D
    D --> E
    E --> F(["Respuesta"])
```

1. **interpretar** lee la pregunta y llena una estructura fija: intención (`datos`, `concepto`, `ambos` o `fuera_de_alcance`), operación, métrica, segmento, mes y concepto. Esa estructura es la que decide el camino.
2. **consultar_tabla** llama a una de cinco herramientas:

   | Operación | Pregunta típica | Herramienta |
   |---|---|---|
   | `cambio` | ¿Qué segmento subió su PD este mes? | `cambio_por_segmento` |
   | `ranking` | ¿Qué segmento tiene la mayor mora? | `ranking_segmentos` |
   | `valor` | ¿Cuál es la ECL de Pyme? | `valor_segmento` |
   | `serie` | ¿Cómo fue la evolución de la PD de Pyme? | `serie_segmento` |
   | `resumen` | Dame un resumen del mes | `resumen_mes` |

3. **explicar_concepto** busca el término en el glosario (PD, LGD, EAD, CCF, ECL, etapas, SICR, default, cobertura, mora, información prospectiva e IFRS 9).
4. **responder** junta los hechos. En modo LLM le pide al modelo que los redacte sin agregar números; en modo prueba los devuelve tal cual.

El estado guarda la lista `ruta` con los nodos visitados, así puedes ver el camino que tomó cada pregunta. LangGraph también puede dibujar su propio grafo: `python src/preguntar.py --demo` lo guarda en `reports/grafo.mmd`.

### Los datos

`data/reporte_riesgo.csv` tiene una fila por segmento y por mes, de diciembre 2025 a noviembre 2026 (72 filas). El último mes, noviembre 2026, es *"este mes"* para el agente.

| Columna | Qué es |
|---|---|
| `mes`, `segmento` | Mes de cierre (AAAA-MM) y segmento: Corporativo, Empresas, Pyme, Consumo, Tarjetas e Hipotecario |
| `clientes`, `saldo_mm` | Número de clientes y saldo en millones de soles |
| `pd_12m_pct` | PD a 12 meses del segmento, en % |
| `mora_30_pct` | Saldo con más de 30 días de atraso, en % |
| `pct_etapa1`, `pct_etapa2`, `pct_etapa3` | % del saldo en cada etapa de IFRS 9 |
| `lgd_pct` | Pérdida dado el default, en % |
| `ecl_mm`, `cobertura_pct` | Pérdida esperada en millones de soles y ECL / saldo en % |

La ECL se calcula a partir de las otras columnas, con la EAD igual al saldo. En la etapa 1 se usa la PD a 12 meses, en la etapa 2 la PD de vida y en la etapa 3 el crédito ya está en default:

$$
\mathrm{ECL} = \mathrm{Saldo} \cdot \mathrm{LGD} \cdot \left( s_1 \cdot \mathrm{PD}_{12m} + s_2 \cdot \mathrm{PD}_{vida} + s_3 \right)
$$

donde $s_1$, $s_2$ y $s_3$ son las proporciones del saldo en cada etapa. La PD de vida se aproxima con la vida remanente promedio del segmento, $T$ años:

$$
\mathrm{PD}_{vida} = 1 - \left(1 - \mathrm{PD}_{12m}\right)^{T}
$$

La proporción en etapa 2 crece cuando la PD del segmento sube frente a su nivel de diciembre 2025, que es una forma simple de imitar el **aumento significativo del riesgo de crédito** (SICR). Por eso, cuando la PD de un segmento sube, su ECL sube más que proporcionalmente.

> Los datos son sintéticos. Los segmentos, saldos y clientes no corresponden a ninguna entidad real.

## Estructura

```text
credit-risk-agent/
├── src/
│   ├── config.py          # segmentos, meses, métricas y rutas
│   ├── generar_datos.py   # crea data/reporte_riesgo.csv
│   ├── glosario.py        # conceptos de IFRS 9
│   ├── herramientas.py    # consultas a la tabla (con trazas de LangSmith)
│   ├── interpretacion.py  # estructura de la pregunta y enrutador de reglas
│   ├── llm.py             # modo prueba o LLM según variables de entorno
│   ├── agente.py          # el grafo de LangGraph
│   ├── graficos.py        # imágenes del README
│   └── preguntar.py       # uso desde la terminal
├── data/
│   └── reporte_riesgo.csv
├── reports/
│   ├── respuestas_demo.md
│   ├── grafo.mmd
│   └── img/
├── tests/
│   └── test_agente.py
├── .env.example
└── requirements.txt
```

## Pasos para replicarlo

1. Clona el repositorio y entra a la carpeta.

   ```bash
   git clone https://github.com/cordovatorres8/credit-risk-agent.git
   cd credit-risk-agent
   ```

2. Crea un entorno virtual e instala las librerías. Necesitas Python 3.10 o más reciente.

   ```bash
   python -m venv .venv
   # Windows: .venv\Scripts\activate
   # Mac o Linux: source .venv/bin/activate
   pip install -r requirements.txt
   ```

3. Genera el reporte sintético y los gráficos. La semilla es fija, así que obtendrás los mismos números.

   ```bash
   python src/generar_datos.py
   python src/graficos.py
   ```

4. Hazle una pregunta al agente. Sin configurar nada, corre en modo prueba.

   ```bash
   python src/preguntar.py "¿Qué segmento subió su PD este mes?"
   ```

   También puedes conversar con `python src/preguntar.py` (escribe `salir` para terminar) o correr todas las preguntas de ejemplo con `python src/preguntar.py --demo`, que guarda `reports/respuestas_demo.md`.

5. Corre las pruebas.

   ```bash
   python -m pytest -q
   ```

### Usar un modelo de lenguaje real (opcional)

Copia `.env.example` como `.env` y llena estas variables:

```bash
LLM_PROVIDER=openai
OPENAI_API_KEY=tu-clave
LLM_MODEL=gpt-4o-mini
```

`LLM_MODEL` es el modelo que quieras usar de tu proveedor. Si usas un servicio compatible con la API de OpenAI, agrega también `OPENAI_BASE_URL`. Si el modelo falla al interpretar, el agente sigue con las reglas y te avisa en la terminal.

### Ver las trazas en LangSmith (opcional)

Crea una cuenta en LangSmith, genera una clave y agrega a tu `.env`:

```bash
LANGSMITH_TRACING=true
LANGSMITH_API_KEY=tu-clave
LANGSMITH_PROJECT=credit-risk-agent
```

Cada pregunta aparece como una traza llamada `agente_riesgo_credito`, con un paso por nodo del grafo y, dentro de `consultar_tabla`, la herramienta que se usó con sus datos de entrada y salida. Funciona también en modo prueba. Sin estas variables no se envía nada.

## Resultados

Respuestas reales del agente en modo prueba (el detalle completo está en `reports/respuestas_demo.md`):

| Pregunta | Camino en el grafo | Respuesta (resumida) |
|---|---|---|
| ¿Qué segmento subió su PD este mes? | interpretar → consultar_tabla → responder | Tarjetas (5.87% a 6.37%, +0.50 pp), Pyme (4.46% a 4.83%, +0.37 pp) y Empresas (+0.01 pp) |
| ¿Qué segmento tiene la PD más baja? | interpretar → consultar_tabla → responder | Corporativo, con 0.55% |
| ¿Cómo fue la evolución de la PD de Pyme? | interpretar → consultar_tabla → responder | De 3.65% en diciembre 2025 a 4.83% en noviembre 2026 (+1.18 pp) |
| ¿Qué es la etapa 2? | interpretar → explicar_concepto → responder | Definición de las tres etapas y dónde se ven en el reporte |
| Explícame qué es la pérdida esperada y cuánta ECL tiene Pyme este mes | interpretar → consultar_tabla → explicar_concepto → responder | S/ 177.4 mm (S/ 15.8 mm más que en octubre) y la definición de ECL |
| ¿Cuál es el tipo de cambio hoy? | interpretar → responder | Explica que está fuera de su alcance |

![Cambio de la PD a 12 meses en el último mes](reports/img/cambio_pd_ultimo_mes.png)

Tarjetas tuvo el mayor salto en noviembre, pero Pyme es el caso que más preocupa: su PD sube desde agosto, mes tras mes.

![PD a 12 meses por segmento](reports/img/pd_por_segmento.png)

En Pyme se ve el efecto de las etapas: entre diciembre 2025 y noviembre 2026 la PD subió de 3.65% a 4.83%, el saldo en etapa 2 pasó de 10.2% a 15.5% y la ECL creció 46%, de S/ 121.7 mm a S/ 177.4 mm. Solo entre octubre y noviembre la ECL total subió de S/ 724.3 mm a S/ 759.3 mm, y casi todo el aumento vino de Tarjetas (+S/ 20.3 mm) y Pyme (+S/ 15.8 mm).

## Supuestos y límites

- **El enrutador de reglas es simple:** entiende las preguntas típicas, pero no frases muy distintas. Para eso está el modo LLM.
- **La EAD es igual al saldo:** no se modela la línea no usada (CCF) de tarjetas.
- **Sin información prospectiva:** IFRS 9 pide ajustar la PD con escenarios macroeconómicos. Este reporte solo tiene historia.
- **El agente no explica causas:** puede decir que la PD de Pyme subió, pero no por qué. Para eso necesitaría más datos, como mora por cosecha o variables macro.

## Ideas para seguir practicando

- Agregar una herramienta que compare dos segmentos o dos meses cualesquiera.
- Darle memoria al agente con un *checkpointer* de LangGraph para que entienda preguntas de seguimiento como *"¿y la mora?"*.
- Añadir un nodo que genere un gráfico cuando la pregunta pida una evolución.
- Medir en LangSmith qué tan bien enruta el agente con un conjunto de preguntas de prueba.

## Licencia

MIT.
