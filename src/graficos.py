"""Gráficos del reporte para el README.

Crea dos imágenes en reports/img/:
- pd_por_segmento.png: PD a 12 meses de cada segmento en los 12 meses.
- cambio_pd_ultimo_mes.png: cambio de la PD frente al mes anterior.

Uso:
    python src/graficos.py
"""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

import herramientas as h
from config import CARPETA_IMG, NOMBRE_MES

SUBE = "#f47230"     # naranja: la PD subió
BAJA = "#257de0"     # azul: la PD bajó
CONTEXTO = "#b5b5b5"  # gris para los segmentos que no se destacan
TEXTO = "#191919"
TEXTO_2 = "#666666"


def _estilo(ax):
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color("#cccccc")
    ax.tick_params(colors=TEXTO_2, labelsize=9)
    ax.grid(axis="y", color="#eeeeee", linewidth=0.8)
    ax.set_axisbelow(True)


def grafico_pd_por_segmento(df, ruta):
    meses = h.meses_disponibles(df)
    ultimo, previo = meses[-1], meses[-2]
    tabla = df.pivot(index="mes", columns="segmento", values="pd_12m_pct")
    cambio = (tabla.loc[ultimo] - tabla.loc[previo]).sort_values(ascending=False)
    # Se destacan los dos segmentos con mayor alza en el último mes.
    destacados = list(cambio.index[:2])
    colores = {destacados[0]: SUBE, destacados[1]: "#6a4ce2"}

    fig, ax = plt.subplots(figsize=(9, 5), dpi=150)
    x = range(len(meses))
    for seg in tabla.columns:
        color = colores.get(seg, CONTEXTO)
        ancho = 2.4 if seg in colores else 1.6
        ax.plot(x, tabla[seg], color=color, linewidth=ancho, zorder=3 if seg in colores else 2)
        ax.text(len(meses) - 0.8, tabla[seg].iloc[-1], f"{seg} {tabla[seg].iloc[-1]:.2f}%",
                va="center", fontsize=9, color=TEXTO if seg in colores else TEXTO_2,
                fontweight="bold" if seg in colores else "normal")

    etiquetas = [f"{NOMBRE_MES[int(m[5:])][:3]}\n{m[:4]}" if i in (0, len(meses) - 1) or m.endswith("-01")
                 else NOMBRE_MES[int(m[5:])][:3] for i, m in enumerate(meses)]
    ax.set_xticks(list(x), etiquetas)
    ax.set_xlim(-0.3, len(meses) + 1.6)
    ax.set_ylim(0, tabla.max().max() * 1.12)
    ax.set_ylabel("PD a 12 meses (%)", color=TEXTO_2, fontsize=9)
    ax.set_title("PD a 12 meses por segmento", loc="left", fontsize=13, color=TEXTO,
                 fontweight="bold", pad=24)
    ax.text(0, 1.025, f"Destacados: los dos segmentos que más subieron en {NOMBRE_MES[int(ultimo[5:])]}. "
            "Datos sintéticos.", transform=ax.transAxes, fontsize=9, color=TEXTO_2)
    _estilo(ax)
    # Evita que las etiquetas de la derecha se encimen.
    _separar_etiquetas(ax)
    fig.tight_layout()
    fig.savefig(ruta)
    plt.close(fig)


def _separar_etiquetas(ax, distancia_min=0.28):
    textos = sorted(ax.texts[:-1], key=lambda t: t.get_position()[1])
    for anterior, actual in zip(textos, textos[1:]):
        x, y = actual.get_position()
        y_prev = anterior.get_position()[1]
        if y - y_prev < distancia_min:
            actual.set_position((x, y_prev + distancia_min))


def grafico_cambio_pd(df, ruta):
    meses = h.meses_disponibles(df)
    ultimo, previo = meses[-1], meses[-2]
    tabla = df.pivot(index="mes", columns="segmento", values="pd_12m_pct")
    cambio = (tabla.loc[ultimo] - tabla.loc[previo]).round(2).sort_values()

    fig, ax = plt.subplots(figsize=(8, 4.2), dpi=150)
    colores = [SUBE if c > 0 else BAJA if c < 0 else CONTEXTO for c in cambio]
    ax.barh(cambio.index, cambio.values, color=colores, height=0.55, zorder=3)
    ax.axvline(0, color="#999999", linewidth=1, zorder=4)
    margen = max(abs(cambio).max() * 0.04, 0.01)
    for i, (seg, c) in enumerate(cambio.items()):
        texto = "sin cambio" if c == 0 else f"{c:+.2f} pp"
        ax.text(c + (margen if c >= 0 else -margen), i, texto, va="center",
                ha="left" if c >= 0 else "right", fontsize=9, color=TEXTO)
    limite = abs(cambio).max() * 1.35
    ax.set_xlim(-limite, limite)
    ax.set_xlabel("Cambio en puntos porcentuales (pp)", color=TEXTO_2, fontsize=9)
    nombre_ultimo, nombre_previo = NOMBRE_MES[int(ultimo[5:])], NOMBRE_MES[int(previo[5:])]
    ax.set_title(f"Cambio de la PD a 12 meses: {nombre_ultimo} frente a {nombre_previo}",
                 loc="left", fontsize=12, color=TEXTO, fontweight="bold")
    _estilo(ax)
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", color="#eeeeee", linewidth=0.8)
    fig.tight_layout()
    fig.savefig(ruta)
    plt.close(fig)


def main():
    df = h.cargar_reporte()
    CARPETA_IMG.mkdir(parents=True, exist_ok=True)
    grafico_pd_por_segmento(df, CARPETA_IMG / "pd_por_segmento.png")
    grafico_cambio_pd(df, CARPETA_IMG / "cambio_pd_ultimo_mes.png")
    print(f"Gráficos guardados en {CARPETA_IMG.relative_to(CARPETA_IMG.parents[1])}")


if __name__ == "__main__":
    main()
