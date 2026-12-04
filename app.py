import streamlit as st
import pandas as pd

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
        "- Revisar dimensiones, tipos de columnas y valores nulos.\n"
        "- Crear histogramas, gráficos de barras, dispersión y líneas.\n"
        "- Consultar estadísticas descriptivas y correlaciones."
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
except ImportError:
    st.error(
        "Falta una dependencia para leer este archivo. "
        "Agrega 'openpyxl' al archivo requirements.txt y vuelve a desplegar."
    )
    st.stop()
except Exception as error:
    st.error(f"No fue posible leer el archivo: {error}")
    st.stop()

if df.empty:
    st.warning("El archivo no contiene filas.")
    st.stop()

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
        min_value=1,
        max_value=min(100, total_filas),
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
            valores = df[columna].dropna()
            if valores.empty:
                st.warning("La columna seleccionada no tiene datos válidos.")
            else:
                frecuencias = pd.cut(valores, bins=30).value_counts().sort_index()
                histograma = frecuencias.rename("Frecuencia").to_frame()
                histograma.index = histograma.index.astype(str)
                st.bar_chart(histograma)
                st.caption(f"Distribución de la variable: {columna}")

    elif tipo_grafico == "Barras":
        opciones = columnas_categoricas or df.columns.tolist()
        eje_x = st.selectbox("Categoría", opciones)
        conteo = (
            df[eje_x]
            .fillna("Sin dato")
            .astype(str)
            .value_counts()
            .head(20)
            .rename("Cantidad")
        )
        st.bar_chart(conteo)
        st.caption(f"Frecuencia de {eje_x} (máximo 20 categorías).")

    elif tipo_grafico == "Dispersión":
        if len(columnas_numericas) < 2:
            st.warning("Se necesitan al menos dos columnas numéricas.")
        else:
            x = st.selectbox("Variable para eje X", columnas_numericas)
            opciones_y = [col for col in columnas_numericas if col != x]
            y = st.selectbox("Variable para eje Y", opciones_y)
            datos = df[[x, y]].dropna()
            if datos.empty:
                st.warning("No hay suficientes datos válidos para graficar.")
            else:
                st.scatter_chart(datos, x=x, y=y)
                st.caption(f"{y} frente a {x}")

    else:
        if not columnas_numericas:
            st.warning("No se encontraron columnas numéricas.")
        else:
            eje_x = st.selectbox("Variable para eje X", df.columns.tolist())
            eje_y = st.selectbox("Variable numérica (eje Y)", columnas_numericas)
            datos_linea = df[[eje_x, eje_y]].dropna()
            if datos_linea.empty:
                st.warning("No hay suficientes datos válidos para graficar.")
            else:
                # Streamlit necesita una columna de índice para el eje X.
                datos_linea = datos_linea.set_index(eje_x)
                st.line_chart(datos_linea)
                st.caption(f"Evolución de {eje_y}")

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
            st.dataframe(correlacion.round(3), use_container_width=True)
        else:
            st.info("Se necesitan dos o más columnas numéricas para calcular correlaciones.")
    else:
        st.info("El archivo no contiene columnas numéricas para calcular estadísticas.")

st.sidebar.divider()
st.sidebar.caption("Compatible con Python 3.12")
