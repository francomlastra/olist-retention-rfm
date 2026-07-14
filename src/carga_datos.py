"""Carga y limpieza de los datos crudos de Olist.

Este módulo concentra todas las decisiones de limpieza del proyecto:
qué órdenes se consideran válidas, cómo se identifica a un cliente y
de dónde sale el monto de cada orden. El notebook principal documenta
el porqué de cada decisión; acá vive la implementación.
"""

from pathlib import Path

import pandas as pd

# Rutas relativas a la raíz del repo (funciona desde src/, notebooks/ o la raíz)
RUTA_RAIZ = Path(__file__).resolve().parents[1]
RUTA_RAW = RUTA_RAIZ / "data" / "raw"
RUTA_PROCESSED = RUTA_RAIZ / "data" / "processed"

# Ventana de análisis: 2016 tiene meses sin datos (nov: 0 órdenes, dic: 1)
# y los últimos meses del dataset están incompletos (sep 2018: 16 órdenes).
FECHA_INICIO = "2017-01-01"
FECHA_FIN = "2018-08-31 23:59:59"


def cargar_tablas() -> dict[str, pd.DataFrame]:
    """Carga las tablas crudas de Olist que usa el análisis.

    Devuelve un diccionario con: orders, customers, payments, items,
    products y la traducción de categorías al inglés.
    """
    tablas = {
        "orders": pd.read_csv(
            RUTA_RAW / "olist_orders_dataset.csv",
            parse_dates=["order_purchase_timestamp", "order_delivered_customer_date"],
        ),
        "customers": pd.read_csv(RUTA_RAW / "olist_customers_dataset.csv"),
        "payments": pd.read_csv(RUTA_RAW / "olist_order_payments_dataset.csv"),
        "items": pd.read_csv(RUTA_RAW / "olist_order_items_dataset.csv"),
        "products": pd.read_csv(RUTA_RAW / "olist_products_dataset.csv"),
        "traduccion": pd.read_csv(RUTA_RAW / "product_category_name_translation.csv"),
    }
    return tablas


def construir_ordenes(tablas: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Construye la tabla de órdenes limpia, una fila por orden entregada.

    Decisiones de limpieza aplicadas:
    - Solo órdenes con status 'delivered' (~97% del total). Las canceladas,
      no disponibles o en tránsito no representan una compra concretada.
    - El cliente se identifica con `customer_unique_id`: en Olist,
      `customer_id` es un identificador por orden, no por persona.
    - El monto de la orden es la suma de `payment_value` (lo que el cliente
      pagó realmente, incluye flete y descuenta vouchers).
    - Se descarta la única orden entregada sin registro de pago.
    - Se recorta a la ventana ene-2017 / ago-2018 (bordes con datos
      incompletos fuera de ese rango).
    """
    orders = tablas["orders"]
    customers = tablas["customers"]
    payments = tablas["payments"]

    # 1. Nos quedamos solo con órdenes entregadas
    entregadas = orders[orders["order_status"] == "delivered"].copy()

    # 2. Agregamos la identidad real del cliente y su estado
    entregadas = entregadas.merge(
        customers[["customer_id", "customer_unique_id", "customer_state"]],
        on="customer_id",
        how="left",
    )

    # 3. Monto por orden: una orden puede tener varios pagos (cuotas,
    #    vouchers), así que sumamos payment_value por order_id
    monto_por_orden = (
        payments.groupby("order_id")["payment_value"].sum().rename("monto")
    )
    entregadas = entregadas.merge(monto_por_orden, on="order_id", how="left")

    # 4. Descartamos órdenes sin pago registrado (1 caso en el dataset)
    entregadas = entregadas.dropna(subset=["monto"])

    # 5. Recorte a la ventana de análisis
    en_ventana = entregadas["order_purchase_timestamp"].between(FECHA_INICIO, FECHA_FIN)
    entregadas = entregadas[en_ventana]

    # 6. Nos quedamos con las columnas que usa el análisis
    ordenes = entregadas[
        [
            "order_id",
            "customer_unique_id",
            "customer_state",
            "order_purchase_timestamp",
            "monto",
        ]
    ].rename(columns={"order_purchase_timestamp": "fecha_compra"})

    # Mes calendario de la compra (primer día del mes, como timestamp)
    ordenes["mes_compra"] = ordenes["fecha_compra"].dt.to_period("M").dt.to_timestamp()

    return ordenes.reset_index(drop=True)


def construir_items(tablas: dict[str, pd.DataFrame], ordenes: pd.DataFrame) -> pd.DataFrame:
    """Construye la tabla de ítems con categoría de producto, solo para
    las órdenes limpias.

    Se usa para caracterizar qué categorías compra cada segmento RFM.
    Los productos sin categoría informada quedan como 'sin_categoria'.
    """
    items = tablas["items"]
    products = tablas["products"]

    items_cat = items.merge(
        products[["product_id", "product_category_name"]], on="product_id", how="left"
    )
    items_cat["product_category_name"] = items_cat["product_category_name"].fillna(
        "sin_categoria"
    )

    # Filtramos a las órdenes válidas y traemos el cliente
    items_cat = items_cat.merge(
        ordenes[["order_id", "customer_unique_id"]], on="order_id", how="inner"
    )

    return items_cat[
        ["order_id", "customer_unique_id", "product_id", "product_category_name", "price"]
    ]


def preparar_datos(guardar: bool = False) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Pipeline completo: carga las tablas crudas y devuelve (ordenes, items).

    Si `guardar=True`, escribe ambas tablas en data/processed/.
    """
    tablas = cargar_tablas()
    ordenes = construir_ordenes(tablas)
    items = construir_items(tablas, ordenes)

    if guardar:
        RUTA_PROCESSED.mkdir(parents=True, exist_ok=True)
        ordenes.to_csv(RUTA_PROCESSED / "ordenes_limpias.csv", index=False)
        items.to_csv(RUTA_PROCESSED / "items_limpios.csv", index=False)

    return ordenes, items
