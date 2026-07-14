"""Estilo visual y gráficos del proyecto.

Toda la estética vive acá: paleta, estilo de matplotlib y las funciones
que generan cada gráfico del análisis. El notebook solo las llama, así
los gráficos quedan consistentes y el código no se duplica.

La paleta categórica fue verificada por separación para daltonismo
(deuteranopia y protanopia, ΔE mínimo entre pares 13.5, objetivo >=12).
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap

RUTA_FIGURAS = Path(__file__).resolve().parents[1] / "reports" / "figures"

# --- Paleta -----------------------------------------------------------------

# Un color fijo por segmento RFM, usado en todos los gráficos
PALETA_SEGMENTOS = {
    "Campeones": "#2a78d6",  # azul
    "Leales": "#1baf7a",  # aqua
    "Prometedores": "#008300",  # verde
    "En riesgo": "#eda100",  # amarillo
    "Dormidos": "#4a3aa7",  # violeta
    "Perdidos": "#e34948",  # rojo
}

AZUL = "#2a78d6"  # color principal para series únicas

# Rampa secuencial de azules (claro = poco, oscuro = mucho)
RAMPA_AZULES = ["#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95", "#0d366b"]

# Tinta y chrome del gráfico
SUPERFICIE = "#fcfcfb"
TINTA = "#0b0b0b"
TINTA_SECUNDARIA = "#52514e"
TINTA_TENUE = "#898781"
GRILLA = "#e1e0d9"
EJE = "#c3c2b7"


def aplicar_estilo() -> None:
    """Configura matplotlib con el estilo del proyecto (llamar una vez)."""
    plt.rcParams.update(
        {
            "figure.facecolor": SUPERFICIE,
            "axes.facecolor": SUPERFICIE,
            "savefig.facecolor": SUPERFICIE,
            "font.family": ["Segoe UI", "DejaVu Sans"],
            "text.color": TINTA,
            "axes.labelcolor": TINTA_SECUNDARIA,
            "axes.titlecolor": TINTA,
            "axes.titlesize": 13,
            "axes.titleweight": "semibold",
            "axes.titlelocation": "left",
            "axes.labelsize": 10,
            "xtick.color": TINTA_TENUE,
            "ytick.color": TINTA_TENUE,
            "xtick.labelsize": 9,
            "ytick.labelsize": 9,
            "axes.edgecolor": EJE,
            "axes.linewidth": 0.8,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.grid": True,
            "grid.color": GRILLA,
            "grid.linewidth": 0.6,
            "axes.axisbelow": True,
            "legend.frameon": False,
            "legend.fontsize": 9,
            "figure.dpi": 100,
            "savefig.dpi": 150,
            "savefig.bbox": "tight",
        }
    )


def cmap_azules() -> LinearSegmentedColormap:
    """Colormap secuencial de azules para heatmaps."""
    return LinearSegmentedColormap.from_list("azules_olist", RAMPA_AZULES)


def guardar_figura(fig: plt.Figure, nombre: str) -> Path:
    """Guarda la figura en reports/figures/ y devuelve la ruta."""
    RUTA_FIGURAS.mkdir(parents=True, exist_ok=True)
    ruta = RUTA_FIGURAS / f"{nombre}.png"
    fig.savefig(ruta)
    return ruta


# --- Gráficos ---------------------------------------------------------------


def grafico_ordenes_por_mes(ordenes: pd.DataFrame) -> plt.Figure:
    """Órdenes entregadas por mes: contexto de crecimiento del marketplace."""
    por_mes = ordenes.groupby("mes_compra").size()

    fig, ax = plt.subplots(figsize=(9, 3.8))
    ax.plot(por_mes.index, por_mes.values, color=AZUL, linewidth=2)

    ax.set_title("Olist creció fuerte durante todo el período analizado")
    ax.set_ylabel("Órdenes entregadas por mes")
    ax.set_xlabel("")
    ax.set_ylim(bottom=0)
    ax.grid(axis="x", visible=False)

    # Anotamos el pico de noviembre 2017 (Black Friday)
    mes_pico = por_mes.idxmax()
    ax.annotate(
        f"Black Friday 2017\n({por_mes.max():,.0f} órdenes)",
        xy=(mes_pico, por_mes.max()),
        xytext=(-10, -32),
        textcoords="offset points",
        ha="right",
        fontsize=9,
        color=TINTA_SECUNDARIA,
    )
    return fig


def grafico_heatmap_retencion(retencion: pd.DataFrame, tamanos: pd.Series) -> plt.Figure:
    """Heatmap de retención por cohorte (a partir del mes 1).

    El mes 0 se omite: siempre es 100% (todos compran en su mes de alta)
    y aplastaría la escala de color del resto de la matriz.
    """
    matriz = retencion.drop(columns=0)

    # Celdas sin ventana de observación (cohortes recientes) quedan en blanco
    mascara = matriz.isna()

    etiquetas_y = [
        f"{mes:%Y-%m}  (n={tamanos[mes]:,.0f})" for mes in matriz.index
    ]

    fig, ax = plt.subplots(figsize=(11, 6.5))
    sns.heatmap(
        matriz,
        mask=mascara,
        cmap=cmap_azules(),
        vmin=0,
        annot=True,
        fmt=".1f",
        annot_kws={"fontsize": 7},
        linewidths=1.5,
        linecolor=SUPERFICIE,
        cbar_kws={"label": "% de la cohorte que volvió a comprar", "shrink": 0.8},
        ax=ax,
    )
    ax.set_yticklabels(etiquetas_y, rotation=0, fontsize=8)
    ax.set_title("Retención mensual por cohorte: casi nadie vuelve, en ninguna cohorte")
    ax.set_xlabel("Meses desde la primera compra")
    ax.set_ylabel("Cohorte (mes de primera compra)")
    ax.grid(visible=False)
    return fig


def grafico_curvas_retencion(retencion: pd.DataFrame) -> plt.Figure:
    """Curvas de retención: cada cohorte en gris, el promedio en azul."""
    matriz = retencion.drop(columns=0)

    fig, ax = plt.subplots(figsize=(9, 4.5))

    # Cada cohorte se corta en su ventana observable (los NaN no se dibujan)
    for _, fila in matriz.iterrows():
        valores = fila.dropna()
        ax.plot(valores.index, valores.values, color=GRILLA, linewidth=1, zorder=1)

    promedio = matriz.mean(axis=0, skipna=True)
    ax.plot(promedio.index, promedio.values, color=AZUL, linewidth=2.2, zorder=3)
    ax.annotate(
        "Promedio",
        xy=(promedio.index[len(promedio) // 3], promedio.iloc[len(promedio) // 3]),
        xytext=(0, 8),
        textcoords="offset points",
        color=AZUL,
        fontsize=9,
        fontweight="semibold",
    )

    ax.set_title("La retención cae por debajo del 1% desde el primer mes")
    ax.set_xlabel("Meses desde la primera compra")
    ax.set_ylabel("% de la cohorte activa")
    ax.set_ylim(bottom=0)
    ax.xaxis.set_major_locator(plt.MaxNLocator(integer=True))
    ax.grid(axis="x", visible=False)
    return fig


def grafico_distribucion_segmentos(resumen: pd.DataFrame) -> plt.Figure:
    """Tamaño de cada segmento RFM, con etiquetas directas de valor."""
    datos = resumen.sort_values("clientes")

    fig, ax = plt.subplots(figsize=(9, 4.2))
    colores = [PALETA_SEGMENTOS[s] for s in datos.index]
    ax.barh(datos.index, datos["clientes"], color=colores, height=0.62)

    # Etiquetas directas: cantidad y % de la base (la tinta lleva el texto,
    # el color solo identifica al segmento)
    for i, (clientes, pct) in enumerate(zip(datos["clientes"], datos["pct_clientes"])):
        ax.annotate(
            f"{clientes:,.0f}  ({pct:.1f}%)",
            xy=(clientes, i),
            xytext=(6, 0),
            textcoords="offset points",
            va="center",
            fontsize=9,
            color=TINTA_SECUNDARIA,
        )

    ax.set_title("El 58% de la base está dormida o perdida; menos del 2% es leal")
    ax.set_xlabel("Clientes")
    ax.set_xlim(0, datos["clientes"].max() * 1.18)
    ax.grid(visible=False)
    ax.tick_params(axis="y", labelsize=10, labelcolor=TINTA)
    return fig


def grafico_scatter_rfm(
    segmentados: pd.DataFrame, max_por_segmento: int = 2500, semilla: int = 42
) -> plt.Figure:
    """Frecuencia vs. monto por cliente, coloreado por segmento.

    Se muestrea cada segmento (máx. `max_por_segmento` clientes) para que
    los segmentos chicos no queden tapados por los masivos. La frecuencia
    se dispersa horizontalmente (jitter) porque toma valores enteros.
    """
    rng = np.random.default_rng(semilla)
    muestra = (
        segmentados.groupby("segmento", observed=True)
        .apply(
            lambda g: g.sample(min(len(g), max_por_segmento), random_state=semilla),
            include_groups=False,
        )
        .reset_index()
    )

    jitter = rng.uniform(-0.22, 0.22, size=len(muestra))

    fig, ax = plt.subplots(figsize=(9, 5.2))

    # Dibujamos los segmentos masivos primero para que los chicos
    # (Campeones, Leales) queden arriba y no desaparezcan bajo los puntos
    grupos = dict(iter(muestra.groupby("segmento", observed=True)))
    for segmento in reversed(list(PALETA_SEGMENTOS)):
        if segmento not in grupos:
            continue
        grupo = grupos[segmento]
        ax.scatter(
            grupo["frecuencia"] + jitter[grupo.index],
            grupo["monto"],
            s=14,
            alpha=0.35,
            linewidths=0,
            color=PALETA_SEGMENTOS[segmento],
            label=segmento,
        )

    ax.set_yscale("log")
    ax.set_title("El valor de un cliente crece con cada recompra")
    ax.set_xlabel("Frecuencia (órdenes entregadas)")
    ax.set_ylabel("Gasto total (R$, escala log)")
    ax.set_xticks(range(1, int(muestra["frecuencia"].max()) + 1))
    ax.grid(axis="x", visible=False)

    # Reordenamos la leyenda de mejor a peor segmento (se dibujó al revés)
    manijas, etiquetas = ax.get_legend_handles_labels()
    orden = [etiquetas.index(s) for s in PALETA_SEGMENTOS if s in etiquetas]
    leyenda = ax.legend(
        [manijas[i] for i in orden],
        [etiquetas[i] for i in orden],
        title="Segmento",
        loc="upper right",
        markerscale=1.8,
        ncols=2,
    )
    leyenda.get_title().set_color(TINTA_SECUNDARIA)
    for texto in leyenda.get_texts():
        texto.set_color(TINTA)
    return fig
