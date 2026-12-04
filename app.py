import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(
    page_title="Visualizador rápido de datos",
    page_icon="📊",
    layout="wide",
)

st.title("📊 Visualizador rápido de datos")
st.caption("Carga un archivo CSV o Excel para explorar y visualizar tus datos.")

archivo = st.sidebar.file_uploader(
    "Cargar archivo",
    type=["csv", "xlsx"],
    help="Formatos admitidos: CSV y Excel (.xlsx).",
)

if archivo is None:
    st.info("Carga un archivo desde el panel izquierdo para comenzar.")
    st.subheader("¿Qué puedes hacer?")
    st.write(
        "- Consultar una vista previa de los datos.\n"
        "- Revisar dimensiones y tipos de columnas.\n"
        "- Generar gráficos de barras, histogramas, dispersión y líneas."
    )
    st.stop()

try:
    if archivo.name.lower().endswith(".csv"):
        try:
            df = pd.read_csv(archivo)
        except UnicodeDecodeError:
            archivo.seek(0)
            df = pd.read_csv(archivo, encoding="latin-1")
    else:
        df = pd.read_excel(archivo)
except Exception as error:
    st.error(f"No fue posible leer el archivo: {error}")
    st.stop()

if df.empty:
    st.warning("El archivo no contiene filas.")
    st.stop()

# Limpieza básica de nombres de columnas
df.columns = [str(col).strip() for col in df.columns]

st.success(f"Archivo cargado: {archivo.name}")

total_filas, total_columnas = df.shape
columnas_numericas = df.select_dtypes(include="number").columns.tolist()
columnas_categoricas = df.select_dtypes(
    include=["object", "category", "bool"]
).columns.tolist()

k1, k2, k3 = st.columns(3)
k1.metric("Filas", f"{total_filas:,}")
k2.metric("Columnas", f"{total_columnas:,}")
k3.metric("Columnas numéricas", f"{len(columnas_numericas):,}")

tab_datos, tab_graficos, tab_resumen = st.tabs(
    ["Datos", "Visualizaciones", "Resumen estadístico"]
)

with tab_datos:
    st.subheader("Vista previa")
    cantidad = st.slider(
        "Filas que deseas mostrar",
        min_value=5,
        max_value=max(5, min(100, total_filas)),
        value=min(10, total_filas),
    )
    st.dataframe(df.head(cantidad), use_container_width=True)

    st.subheader("Información de las columnas")
    info = pd.DataFrame(
        {
            "Columna": df.columns,
            "Tipo de dato": [str(tipo) for tipo in df.dtypes],
            "Valores nulos": df.isna().sum().values,
            "Valores únicos": df.nunique(dropna=True).values,
        }
    )
    st.dataframe(info, use_container_width=True)

with tab_graficos:
    st.subheader("Crear una visualización")

    tipo_grafico = st.selectbox(
        "Tipo de gráfico",
        ["Histograma", "Barras", "Dispersión", "Líneas"],
    )

    if tipo_grafico == "Histograma":
        if not columnas_numericas:
            st.warning("No se encontraron columnas numéricas.")
        else:
            columna = st.selectbox("Variable numérica", columnas_numericas)
            fig = px.histogram(
                df,
                x=columna,
                title=f"Distribución de {columna}",
                nbins=30,
            )
            st.plotly_chart(fig, use_container_width=True)

    elif tipo_grafico == "Barras":
        opciones = columnas_categoricas or df.columns.tolist()
        eje_x = st.selectbox("Categoría", opciones)
        conteo = (
            df[eje_x]
            .fillna("Sin dato")
            .astype(str)
            .value_counts()
            .head(20)
            .rename_axis(eje_x)
            .reset_index(name="Cantidad")
        )
        fig = px.bar(
            conteo,
            x=eje_x,
            y="Cantidad",
            title=f"Frecuencia de {eje_x}",
        )
        st.plotly_chart(fig, use_container_width=True)

    elif tipo_grafico == "Dispersión":
        if len(columnas_numericas) < 2:
            st.warning("Se necesitan al menos dos columnas numéricas.")
        else:
            x = st.selectbox("Variable para eje X", columnas_numericas)
            opciones_y = [col for col in columnas_numericas if col != x]
            y = st.selectbox("Variable para eje Y", opciones_y)
            color = st.selectbox(
                "Agrupar por color (opcional)",
                ["Ninguna"] + columnas_categoricas,
            )
            fig = px.scatter(
                df,
                x=x,
                y=y,
                color=None if color == "Ninguna" else color,
                title=f"{y} frente a {x}",
            )
            st.plotly_chart(fig, use_container_width=True)

    else:  # Líneas
        if not columnas_numericas:
            st.warning("No se encontraron columnas numéricas.")
        else:
            eje_x = st.selectbox("Eje X", df.columns.tolist())
            eje_y = st.selectbox("Variable numérica (eje Y)", columnas_numericas)
            datos_linea = df[[eje_x, eje_y]].dropna()
            fig = px.line(
                datos_linea,
                x=eje_x,
                y=eje_y,
                markers=True,
                title=f"Evolución de {eje_y}",
            )
            st.plotly_chart(fig, use_container_width=True)

with tab_resumen:
    st.subheader("Estadísticas descriptivas")
    if columnas_numericas:
        st.dataframe(
            df[columnas_numericas].describe().T,
            use_container_width=True,
        )
        st.subheader("Matriz de correlación")
        if len(columnas_numericas) >= 2:
            correlacion = df[columnas_numericas].corr(numeric_only=True)
            fig = px.imshow(
                correlacion,
                text_auto=".2f",
                aspect="auto",
                title="Correlación entre variables numéricas",
                color_continuous_scale="RdBu",
                zmin=-1,
                zmax=1,
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Se necesitan dos o más columnas numéricas para calcular correlaciones.")
    else:
        st.info("El archivo no contiene columnas numéricas para calcular estadísticas.")

st.sidebar.divider()
st.sidebar.caption("Compatible con Python 3.12")
