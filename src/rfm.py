"""Segmentación RFM (Recency, Frequency, Monetary) de los clientes de Olist.

El score de Recency y Monetary se asigna por quintiles. El de Frequency
no: en Olist el 97% de los clientes tiene una sola compra, así que los
quintiles serían degenerados (todos los cortes caerían en frecuencia 1).
En su lugar se usan reglas fijas documentadas en `asignar_scores`.

La segmentación usa la grilla clásica sobre R y F; el score M se reserva
para caracterizar el valor de cada segmento.
"""

import pandas as pd

# Orden "de mejor a peor" de los segmentos, para tablas y gráficos
ORDEN_SEGMENTOS = [
    "Campeones",
    "Leales",
    "Prometedores",
    "En riesgo",
    "Dormidos",
    "Perdidos",
]


def calcular_rfm(ordenes: pd.DataFrame, fecha_referencia: pd.Timestamp | None = None) -> pd.DataFrame:
    """Calcula Recency, Frequency y Monetary por cliente.

    - recencia: días desde la última compra hasta la fecha de referencia
      (por defecto, el día siguiente a la última orden del dataset).
    - frecuencia: cantidad de órdenes entregadas.
    - monto: total pagado en todas sus órdenes.
    """
    if fecha_referencia is None:
        fecha_referencia = ordenes["fecha_compra"].max() + pd.Timedelta(days=1)

    rfm = ordenes.groupby("customer_unique_id").agg(
        ultima_compra=("fecha_compra", "max"),
        frecuencia=("order_id", "nunique"),
        monto=("monto", "sum"),
    )
    rfm["recencia"] = (fecha_referencia - rfm["ultima_compra"]).dt.days
    return rfm[["recencia", "frecuencia", "monto"]]


def asignar_scores(rfm: pd.DataFrame) -> pd.DataFrame:
    """Asigna scores 1-5 a cada dimensión RFM.

    - R: quintiles de recencia (menos días desde la última compra = score
      más alto).
    - M: quintiles de monto (más gasto = score más alto).
    - F: reglas fijas por la fuerte asimetría de la frecuencia en Olist:
        1 compra  -> 1 (el caso típico: nunca recompró)
        2 compras -> 3 (una recompra ya es señal fuerte acá)
        3 compras -> 4
        4 o más   -> 5
      No existe score F=2: el salto de 1 a 3 refleja que en este negocio
      la segunda compra es el evento que separa a un cliente ocasional
      de uno con potencial de lealtad.
    """
    scores = rfm.copy()

    scores["score_r"] = pd.qcut(scores["recencia"], q=5, labels=[5, 4, 3, 2, 1]).astype(int)
    scores["score_m"] = pd.qcut(scores["monto"], q=5, labels=[1, 2, 3, 4, 5]).astype(int)

    def score_frecuencia(f: int) -> int:
        if f == 1:
            return 1
        if f == 2:
            return 3
        if f == 3:
            return 4
        return 5

    scores["score_f"] = scores["frecuencia"].map(score_frecuencia)

    return scores


def asignar_segmentos(scores: pd.DataFrame) -> pd.DataFrame:
    """Asigna el segmento clásico a cada cliente según sus scores R y F.

    Reglas (cubren todas las combinaciones posibles):
    - Campeones:    compran seguido y hace poco        (R>=4 y F>=4)
    - Leales:       compran seguido, no tan reciente   (R>=3 y F>=3, sin Campeones)
    - Prometedores: compraron hace poco, una sola vez  (R>=4 y F<3)
    - En riesgo:    eran frecuentes y dejaron de venir (R<=2 y F>=3)
    - Dormidos:     una compra, hace bastante          (R entre 2 y 3, F<3)
    - Perdidos:     una compra, hace mucho             (R=1 y F<3)
    """
    segmentados = scores.copy()

    def segmento(fila: pd.Series) -> str:
        r, f = fila["score_r"], fila["score_f"]
        if f >= 4 and r >= 4:
            return "Campeones"
        if f >= 3 and r >= 3:
            return "Leales"
        if f >= 3:  # y r <= 2
            return "En riesgo"
        if r >= 4:
            return "Prometedores"
        if r >= 2:
            return "Dormidos"
        return "Perdidos"

    segmentados["segmento"] = segmentados.apply(segmento, axis=1)
    segmentados["segmento"] = pd.Categorical(
        segmentados["segmento"], categories=ORDEN_SEGMENTOS, ordered=True
    )
    return segmentados


def resumen_segmentos(segmentados: pd.DataFrame) -> pd.DataFrame:
    """Tabla resumen por segmento: tamaño, recencia, frecuencia y valor."""
    resumen = segmentados.groupby("segmento", observed=True).agg(
        clientes=("segmento", "size"),
        recencia_mediana=("recencia", "median"),
        frecuencia_media=("frecuencia", "mean"),
        monto_total=("monto", "sum"),
        gasto_medio=("monto", "mean"),
    )
    resumen["pct_clientes"] = resumen["clientes"] / resumen["clientes"].sum() * 100
    resumen["pct_facturacion"] = resumen["monto_total"] / resumen["monto_total"].sum() * 100

    # Ticket promedio: gasto total del segmento / órdenes del segmento
    ordenes_seg = segmentados.groupby("segmento", observed=True)["frecuencia"].sum()
    resumen["ticket_promedio"] = resumen["monto_total"] / ordenes_seg

    columnas = [
        "clientes",
        "pct_clientes",
        "recencia_mediana",
        "frecuencia_media",
        "ticket_promedio",
        "gasto_medio",
        "pct_facturacion",
    ]
    return resumen[columnas].round(2)


def categorias_por_segmento(
    segmentados: pd.DataFrame, items: pd.DataFrame, top: int = 3
) -> pd.DataFrame:
    """Top de categorías de producto más compradas por cada segmento."""
    items_seg = items.merge(
        segmentados[["segmento"]], left_on="customer_unique_id", right_index=True
    )
    conteos = (
        items_seg.groupby(["segmento", "product_category_name"], observed=True)
        .size()
        .rename("items")
        .reset_index()
    )
    top_categorias = (
        conteos.sort_values(["segmento", "items"], ascending=[True, False])
        .groupby("segmento", observed=True)
        .head(top)
    )
    return top_categorias.reset_index(drop=True)


def estados_por_segmento(
    segmentados: pd.DataFrame, ordenes: pd.DataFrame, top: int = 3
) -> pd.DataFrame:
    """Distribución geográfica: estados con más clientes de cada segmento."""
    estado_cliente = (
        ordenes.groupby("customer_unique_id")["customer_state"].first().rename("estado")
    )
    con_estado = segmentados.join(estado_cliente)

    conteos = (
        con_estado.groupby(["segmento", "estado"], observed=True)
        .size()
        .rename("clientes")
        .reset_index()
    )
    conteos["pct_segmento"] = conteos.groupby("segmento", observed=True)[
        "clientes"
    ].transform(lambda c: c / c.sum() * 100)

    top_estados = (
        conteos.sort_values(["segmento", "clientes"], ascending=[True, False])
        .groupby("segmento", observed=True)
        .head(top)
    )
    return top_estados.round(1).reset_index(drop=True)
