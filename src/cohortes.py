"""Análisis de cohortes mensuales sobre las órdenes limpias de Olist.

Una cohorte agrupa a los clientes según el mes de su primera compra.
La retención del mes k mide qué porcentaje de esa cohorte volvió a
comprar k meses después de su primera compra.
"""

import numpy as np
import pandas as pd


def asignar_cohortes(ordenes: pd.DataFrame) -> pd.DataFrame:
    """Agrega a cada orden la cohorte del cliente y el offset en meses.

    - `mes_cohorte`: mes de la primera compra del cliente.
    - `offset_meses`: meses calendario transcurridos entre la cohorte
      y el mes de esta orden (0 = mes de la primera compra).
    """
    con_cohorte = ordenes.copy()

    primera_compra = con_cohorte.groupby("customer_unique_id")["mes_compra"].transform("min")
    con_cohorte["mes_cohorte"] = primera_compra

    # Diferencia en meses calendario entre la orden y la cohorte
    con_cohorte["offset_meses"] = (
        (con_cohorte["mes_compra"].dt.year - con_cohorte["mes_cohorte"].dt.year) * 12
        + (con_cohorte["mes_compra"].dt.month - con_cohorte["mes_cohorte"].dt.month)
    )

    return con_cohorte


def matriz_retencion(ordenes_cohortes: pd.DataFrame) -> pd.DataFrame:
    """Matriz de retención: cohortes en filas, offset de meses en columnas.

    Cada celda es el porcentaje de clientes de la cohorte que compró en
    ese offset. La columna 0 siempre es 100% (mes de la primera compra).

    Las celdas fuera de la ventana observable de cada cohorte (meses
    posteriores al último mes con datos) quedan como NaN, no como 0:
    un 0 significa "nadie volvió", un NaN significa "todavía no lo
    podemos saber". Confundirlos sesgaría los promedios hacia abajo.
    """
    clientes_activos = (
        ordenes_cohortes.groupby(["mes_cohorte", "offset_meses"])["customer_unique_id"]
        .nunique()
        .unstack(fill_value=0)
    )

    # Completamos los offsets sin compras en ninguna cohorte (columna ausente)
    max_offset = int(clientes_activos.columns.max())
    clientes_activos = clientes_activos.reindex(
        columns=range(max_offset + 1), fill_value=0
    )

    tamano_cohorte = clientes_activos[0]
    retencion = clientes_activos.div(tamano_cohorte, axis=0) * 100

    # Censura: los meses que la cohorte todavía no vivió son NaN
    ultimo_mes = ordenes_cohortes["mes_compra"].max()
    for cohorte in retencion.index:
        limite = (ultimo_mes.year - cohorte.year) * 12 + (
            ultimo_mes.month - cohorte.month
        )
        retencion.loc[cohorte, retencion.columns > limite] = np.nan

    return retencion


def tamanos_cohorte(ordenes_cohortes: pd.DataFrame) -> pd.Series:
    """Cantidad de clientes nuevos por cohorte (mes de primera compra)."""
    return (
        ordenes_cohortes.groupby("mes_cohorte")["customer_unique_id"]
        .nunique()
        .rename("clientes")
    )


def tasa_recompra_global(ordenes: pd.DataFrame) -> float:
    """Porcentaje de clientes con al menos dos órdenes (recompradores)."""
    ordenes_por_cliente = ordenes.groupby("customer_unique_id")["order_id"].nunique()
    return (ordenes_por_cliente >= 2).mean() * 100


def tasa_recompra_por_cohorte(ordenes_cohortes: pd.DataFrame) -> pd.Series:
    """Porcentaje de recompradores dentro de cada cohorte."""
    ordenes_por_cliente = (
        ordenes_cohortes.groupby(["mes_cohorte", "customer_unique_id"])["order_id"]
        .nunique()
        .rename("n_ordenes")
        .reset_index()
    )
    return (
        ordenes_por_cliente.groupby("mes_cohorte")["n_ordenes"]
        .apply(lambda n: (n >= 2).mean() * 100)
        .rename("tasa_recompra")
    )


def dias_entre_primera_y_segunda(ordenes: pd.DataFrame) -> pd.Series:
    """Días entre la primera y la segunda compra de cada recomprador.

    Devuelve una Serie indexada por cliente, solo para quienes tienen
    al menos dos órdenes. Si dos órdenes tienen el mismo timestamp se
    cuentan como 0 días (compras el mismo día).
    """
    ordenado = ordenes.sort_values("fecha_compra").copy()
    ordenado["n_compra"] = ordenado.groupby("customer_unique_id").cumcount()

    primera = ordenado[ordenado["n_compra"] == 0].set_index("customer_unique_id")["fecha_compra"]
    segunda = ordenado[ordenado["n_compra"] == 1].set_index("customer_unique_id")["fecha_compra"]

    dias = (segunda - primera.loc[segunda.index]).dt.days
    return dias.rename("dias_entre_compras")
