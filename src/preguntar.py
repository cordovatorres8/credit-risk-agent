"""Hazle preguntas al agente desde la terminal.

Uso:
    python src/preguntar.py "¿Qué segmento subió su PD este mes?"
    python src/preguntar.py            # modo conversación (escribe 'salir' para terminar)
    python src/preguntar.py --demo     # corre preguntas de ejemplo y guarda reports/respuestas_demo.md
"""

import argparse
import os

from agente import construir_agente, preguntar
from config import CARPETA_REPORTES

PREGUNTAS_DEMO = [
    "¿Qué segmento subió su PD este mes?",
    "¿Qué segmento tiene la PD más baja?",
    "¿Cómo fue la evolución de la PD de Pyme?",
    "¿Cuál es la mora de Tarjetas?",
    "¿Qué es la etapa 2?",
    "Explícame qué es la pérdida esperada y cuánta ECL tiene Pyme este mes",
    "¿Cuál es el tipo de cambio hoy?",
]


def mostrar(resultado: dict) -> None:
    i = resultado["interpretacion"]
    print(f"\nModo: {resultado['modo']} | Camino: {' -> '.join(resultado['ruta'])}")
    print(f"Interpretación: intención={i['intencion']}, operación={i['operacion']}, "
          f"métrica={i['metrica']}, segmento={i['segmento']}, mes={i['mes'] or 'último'}")
    print(f"\n{resultado['respuesta']}\n")


def correr_demo(agente) -> None:
    lineas = [
        "# Respuestas de ejemplo del agente",
        "",
        "Generado con `python src/preguntar.py --demo`. Datos sintéticos.",
        "",
    ]
    for pregunta in PREGUNTAS_DEMO:
        r = preguntar(agente, pregunta)
        mostrar(r)
        lineas += [
            f"## {pregunta}",
            "",
            f"- Modo: `{r['modo']}`",
            f"- Intención: `{r['interpretacion']['intencion']}`",
            f"- Camino en el grafo: `{' -> '.join(r['ruta'])}`",
            "",
            *[f"> {parrafo}" if parrafo else ">" for parrafo in r["respuesta"].split("\n")],
            "",
        ]
    ruta_md = CARPETA_REPORTES / "respuestas_demo.md"
    ruta_md.write_text("\n".join(lineas), encoding="utf-8")

    # LangGraph puede dibujar su propio grafo en formato Mermaid.
    ruta_mmd = CARPETA_REPORTES / "grafo.mmd"
    ruta_mmd.write_text(agente.get_graph().draw_mermaid(), encoding="utf-8")
    print(f"Guardado: {ruta_md.relative_to(CARPETA_REPORTES.parent)} y "
          f"{ruta_mmd.relative_to(CARPETA_REPORTES.parent)}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Agente de riesgo de crédito con LangGraph")
    parser.add_argument("pregunta", nargs="?", help="Pregunta en español")
    parser.add_argument("--demo", action="store_true", help="Corre las preguntas de ejemplo")
    args = parser.parse_args()

    agente = construir_agente()
    if os.getenv("LANGSMITH_TRACING", "").lower() == "true":
        print("Trazas activas en LangSmith, proyecto:", os.getenv("LANGSMITH_PROJECT", "default"))

    if args.demo:
        correr_demo(agente)
    elif args.pregunta:
        mostrar(preguntar(agente, args.pregunta))
    else:
        print("Escribe tu pregunta (o 'salir').")
        while True:
            pregunta = input("> ").strip()
            if pregunta.lower() in ("salir", "exit", "q"):
                break
            if pregunta:
                mostrar(preguntar(agente, pregunta))


if __name__ == "__main__":
    main()
