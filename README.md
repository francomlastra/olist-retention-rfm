# ¿Por qué los clientes de Olist no vuelven?

**Análisis de retención por cohortes y segmentación RFM sobre ~96.000 órdenes del
marketplace brasileño Olist (2017–2018).**

Olist conecta pequeños comercios con los grandes canales de venta online de
Brasil. Este proyecto usa su dataset público para responder tres preguntas que se
haría un equipo de growth: ¿los clientes vuelven a comprar?, ¿qué tipos de
clientes hay en la base?, y ¿qué hacer con cada uno?

📓 **El análisis completo, con las decisiones documentadas paso a paso, está en
[`notebooks/01_analisis_retencion_rfm.ipynb`](notebooks/01_analisis_retencion_rfm.ipynb).**

## Hallazgos principales

**1. La retención es estructuralmente nula: ninguna cohorte supera el 1% mensual.**
Solo el 3% de los clientes volvió a comprar alguna vez (con un techo de ~5% en las
cohortes con más de un año de historia). No es un problema de una época o una
camada de clientes: el patrón es plano en las 20 cohortes analizadas.

![Heatmap de retención por cohorte](reports/figures/02_heatmap_retencion.png)

**2. La ventana para lograr la segunda compra dura ~30 días.**
Entre quienes sí recompran, la mediana entre la primera y la segunda compra es de
**28 días**. Pasado el primer mes, la probabilidad de retorno se desploma. (Y un
30% de las "recompras" ocurre el mismo día — probablemente checkouts partidos,
no lealtad.)

![Curvas de retención](reports/figures/03_curvas_retencion.png)

**3. La base está dominada por clientes de una sola compra.**
La segmentación RFM muestra un 39% de *Prometedores* (compraron hace poco, una
vez), un 58% de *Dormidos* y *Perdidos*, y menos del 2% de clientes leales. Los
pocos recompradores valen entre 2 y 3,4 veces más que un cliente de una compra.

![Distribución de segmentos RFM](reports/figures/04_distribucion_segmentos.png)

**4. Cada hallazgo tiene una recomendación accionable** (detalle en el notebook):
flujo post-compra de 30 días para Prometedores apalancado en categorías de
reposición (`beleza_saude`, `cama_mesa_banho`), win-back quirúrgico para los 981
clientes *En riesgo*, usar a Campeones/Leales como panel de insight y referidos,
y no invertir presupuesto de performance en los 54.000 Dormidos/Perdidos.

## Dataset

[Brazilian E-Commerce Public Dataset by Olist (Kaggle)](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce):
~100.000 órdenes entre 2016 y 2018, repartidas en 9 tablas relacionales (órdenes,
clientes, ítems, pagos, reviews, productos, sellers, geolocalización y traducción
de categorías).

Dos detalles del dataset que condicionan todo el análisis:

- `customer_id` identifica **órdenes**, no personas. El identificador real de la
  persona es `customer_unique_id` — usarlo mal haría que la recompra dé 0%.
- Se analizan solo órdenes `delivered` dentro de la ventana **enero 2017 – agosto
  2018** (los bordes del dataset tienen meses truncados). Todas las decisiones de
  limpieza están justificadas en el notebook.

## Cómo reproducir el análisis

```bash
git clone https://github.com/francomlastra/olist-retention-rfm.git
cd olist-retention-rfm

# Entorno (Python 3.11+)
python -m venv .venv
.venv\Scripts\activate        # Windows  ·  source .venv/bin/activate en Linux/Mac
pip install -r requirements.txt
```

Descargar el dataset desde
[Kaggle](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) y
descomprimir los 9 CSV en `data/raw/` (no se versionan por tamaño). Luego:

```bash
jupyter notebook notebooks/01_analisis_retencion_rfm.ipynb
```

El notebook corre de punta a punta (Kernel → Restart & Run All) en ~2 minutos y
regenera las figuras de `reports/figures/`.

## Estructura del repo

```
olist-retention-rfm/
├── data/
│   ├── raw/               # CSV de Olist (no versionados, ver arriba)
│   └── processed/         # tablas limpias que genera el pipeline
├── notebooks/
│   └── 01_analisis_retencion_rfm.ipynb   # el análisis narrado
├── src/
│   ├── carga_datos.py     # joins y decisiones de limpieza
│   ├── cohortes.py        # matriz de retención, recompra, tiempos entre compras
│   ├── rfm.py             # scores RFM, segmentos y su caracterización
│   └── viz.py             # paleta y gráficos del proyecto
├── reports/figures/       # PNGs exportados por el notebook
├── requirements.txt
└── README.md
```

La lógica vive en `src/` como módulos reutilizables; el notebook los importa y se
concentra en la narrativa y la interpretación.

## Próximos pasos

1. Cruzar retención con la experiencia de entrega (demoras vs. fecha prometida) y
   `review_score`: ¿el problema es logístico antes que comercial?
2. Identificar categorías "puerta de entrada": probabilidad de segunda compra
   según la categoría de la primera.
3. Estimar CLV por segmento (BG/NBD + Gamma-Gamma) para dimensionar la inversión
   máxima en retención.
4. Repetir el análisis por seller y por categoría: si algún subconjunto retiene
   mucho mejor, ahí hay un playbook para replicar.

---

**Franco Lastra** · Analista de Datos ·
[francomlastra.github.io](https://francomlastra.github.io) ·
[LinkedIn](https://www.linkedin.com/in/franco-lastra-875410246/)
