

import os
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
from fpdf import FPDF
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans, DBSCAN
from sklearn.ensemble import IsolationForest
import random
import warnings
from openai import OpenAI
import tkinter as tk
from tkinter import filedialog
from sklearn.neighbors import NearestNeighbors
from sklearn.decomposition import PCA
from sklearn.manifold import TSNE


# -----------------  cliente OpenAI -----------------
client = OpenAI(api_key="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")

# ----------------- Selección de Archivos -----------------
def seleccionar_archivos():
    root = tk.Tk()
    root.withdraw()
    root.attributes('-topmost', True)
    rutas = filedialog.askopenfilenames(
        title="Selecciona archivos CSV o Excel",
        filetypes=[("Archivos Excel", "*.xlsx *.xls"), ("Archivos CSV", "*.csv")]
    )
    root.destroy()
    return list(rutas)

# ----------------- Carga  -----------------
def cargar_archivos(rutas):
    dfs = []
    for ruta in rutas:
        try:
            if ruta.lower().endswith(".csv"):
                df_temp = pd.read_csv(ruta)
                if not df_temp.empty:
                    dfs.append(df_temp)
            elif ruta.lower().endswith((".xls", ".xlsx")):
                xls = pd.ExcelFile(ruta)
                for hoja in xls.sheet_names:
                    df_temp = pd.read_excel(xls, hoja)
                    if not df_temp.empty:
                        dfs.append(df_temp)
        except Exception as e:
            print(f"No se pudo cargar {ruta}: {e}")
    if dfs:
        df = pd.concat(dfs, ignore_index=True) # concatena los df de los excel.
        print(f"Datos cargados: {df.shape[0]} filas, {df.shape[1]} columnas")
        return df
    else:
        print("No se encontraron archivos válidos")
        return pd.DataFrame()

def limpiar_datos(df):     ## el metodo que da formato a los df.
    # Eliminamos duplicados y filas completamente vacías
    df = df.drop_duplicates()
    df = df.dropna(how='all')

    # Hacemos las columnas estandarizadas
    df.columns = [str(col).strip().lower().replace(' ', '_') for col in df.columns] #strip elimina espacios vacios

    # Eliminamos columnas con un solo valor
    nunicos = df.nunique() #calcula valores unicos por columna
    cols_unicos = nunicos[nunicos <= 1].index.tolist()
    if cols_unicos:
        df = df.drop(columns=cols_unicos) ## encuentra columnas que tienen un solo valor unico o ninguno y los borra no son muy utiles



    # Intenta convertir columnas tipo fecha
    for col in df.columns:
        if 'fecha' in col or 'date' in col:
            try:
                df[col] = pd.to_datetime(df[col], errors='ignore') ## identifica si la columna tiene la palabra fecha o date, si lo tiene pasa el contenido a datetime si hay errores lo ignora
            except Exception:
                pass

    # Rellena las columnas con la mediana( solo numericas)
    num_cols = df.select_dtypes(include=np.number).columns  ##selecciona columnas numericas nada mas
    for col in num_cols:
        if df[col].isnull().any():
            df[col] = df[col].fillna(df[col].median()) ## si en la columna numerica hay valores nulos , cambia el nulo por la mediana de la columna, para rellenar, util para calcular outliers

    print("Datos limpiados: duplicados, filas vacías, columnas poco útiles y nulos tratados")
    return df

# ----------------- Detección de Outliers -----------------
def detectar_outliers(df):
    # Seleccionamos solo columnas numéricas
    num_df = df.select_dtypes(include=np.number) ## enfoca en columnas numericas, los df tienen que tener datos numericos con sentido no IDs o tracking numbers como ejemplo
    if num_df.empty:
        print("No hay columnas numéricas para analizar")
        return pd.DataFrame()  ## returna un DF vacio si no hay numericas.

    # Escalamos los datos
    scaler = StandardScaler()  # desviacion standar =1 media = 0 (instancia para calculos)
    num_scaled = scaler.fit_transform(num_df) # se aplica la dessviacion standard al DF de datos numericos

    # Isolation Forest
    iso = IsolationForest(
        contamination=0.01,
        random_state=42,
        n_estimators=100
    )
    yhat = iso.fit_predict(num_scaled) ## se hace un isolation forest, con los datos recomendados, se predice etiquetas 1 = observacion normal  -1 = outliers

    
    outliers_df = df[yhat == -1].copy() ## seleccion de filas del DF numerico clasificado como outlier

    print(f"Outliers detectados: {outliers_df.shape[0]} registros")
    return outliers_df ## retorna la lista de outliers


# ----------------- Graficos  -----------------
def graficos_principales(df, output_dir="graficos", max_graficos_total=7, max_filas=2000, top_categorias=10):

    
    warnings.filterwarnings("ignore")  ## desactiva advertencias en caso de que salgan por errores o recomendaciones etc.
    os.makedirs(output_dir, exist_ok=True) ## crea directorio para la salida de archivos
    archivos = [] ## arreglo vacio con los archivos "rutas"
    
    # ----------- columnas numéricas útiles -----------
    num_df = df.select_dtypes(include=np.number) ## tomamos en cuenta numericas
    # Excluimos columnas con demasiados valores únicos (IDs, códigos únicos, etc.) "en caso de que la columna sea un id o tracking number se excluye no es util analizar eso"
    num_df = num_df.loc[:, (num_df.nunique() < 0.5 * len(df)) & (num_df.nunique() > 1)]
    # Excluimos columnas con nombres típicos de ID
    num_df = num_df[[c for c in num_df.columns if not any(x in c.lower() for x in ["id", "code", "código", "identificador", "track", "number"] )]] ## lo mismo pero por nombres en caso de que la columna sea un id o tracking number se excluye no es util analizar eso"
    # Ordenamos por varianza descendente y agarramos el top 3
    if not num_df.empty:
        num_cols = num_df.var().sort_values(ascending=False).index.tolist()[:3] ## se ordenan los valores del DF ascending y se sacan los 3 mas altos.
    else:
        num_cols = [] ## si esta vacio se envia null.

    # -----------  columnas categóricas útiles -----------
    cat_df = df.select_dtypes(exclude=np.number) ## ignoramos numericas esta vez
    # Excluimos columnas con demasiadas categorías (>20) o muy pocas (<=1)
    cat_df = cat_df.loc[:, (cat_df.nunique() <= 20) & (cat_df.nunique() > 1)]  ## solo se usan columnas categoricas que sean bastante variantes  >20 
    # Excluimos columnas con nombres típicos de ID
    cat_df = cat_df[[c for c in cat_df.columns if not any(x in c.lower() for x in ["id", "code", "código", "identificador", "track", "number"] )]] ## columnnas tipos id se ignoran.
    cat_cols = cat_df.nunique().sort_values().index.tolist()[:2] 

    count = 0  ## para contar los graficos que se van creando, no se deberia pasar de 7 segun el metodo
 
    # ----------- Graficos para columnas numéricas ----------- ## despues del filtrado de col numericas num_cols se usa para el grafico
    for col in num_cols:
        plt.figure(figsize=(7,4))
        sample = df[col].dropna().sample(min(max_filas, len(df)))
        # Histograma para ver la distribución
        plt.hist(sample, bins=20, color='skyblue', edgecolor='black', alpha=0.7)
        plt.xlabel(col)
        plt.ylabel('Frecuencia')
        plt.title(f"Distribución de {col}")
        plt.grid(axis='y', linestyle='--', alpha=0.5)
        plt.tight_layout()
        file_path = os.path.join(output_dir, f"{col}_hist.png")
        plt.savefig(file_path)
        plt.close()
        archivos.append(file_path)
        count += 1
        if count >= max_graficos_total:
            break
        # Boxplot para ver outliers y dispersión
        plt.figure(figsize=(6,3))
        sns.boxplot(x=sample, color='lightcoral')
        plt.xlabel(col)
        plt.title(f"Boxplot de {col}")
        plt.tight_layout()
        file_path = os.path.join(output_dir, f"{col}_box.png")
        plt.savefig(file_path)
        plt.close()
        archivos.append(file_path)
        count += 1
        if count >= max_graficos_total:
            break

    # ----------- Heatmap de correlación -----------
    # Selecciona solo columnas numéricas útiles (sin IDs, sin baja varianza, sin demasiados únicos)
    corr_cols = [c for c in num_df.columns if not any(x in c.lower() for x in ["id", "code", "código", "identificador", "track", "number"])] # recorre las columnas y recorre ese arreglo y filtra en caso de que alaguna incluya esos nombres 
    corr_cols = [c for c in corr_cols if num_df[c].nunique() > 1 and num_df[c].nunique() < 0.5 * len(df)] # recorre las columnas y recorre ese arreglo y filtra en caso de que alaguna inclya valores unicos o que no varian mucho 
    if count < max_graficos_total and len(corr_cols) > 1: ## si la cantidad de graficos es menor a la estipulada que son 7 y el df filtrado corr_cols tiene datos entonces hace las figuras de abajo
        plt.figure(figsize=(7,5))
        corr = df[corr_cols].corr()
        sns.heatmap(corr, annot=True, cmap='coolwarm', fmt=".2f", linewidths=0.5)
        plt.title("Mapa de correlación entre variables numéricas relevantes")
        plt.tight_layout()
        file_path = os.path.join(output_dir, f"correlacion.png")
        plt.savefig(file_path)
        plt.close()
        archivos.append(file_path)
        count += 1

    
    

    # ----------- Graficos para columnas categóricas ----------- ## cuantas veces aparece una categoria en la columna.
    for col in cat_cols:
        if count >= max_graficos_total:
            break
        plt.figure(figsize=(7,4))
        valores = df[col].value_counts().nlargest(top_categorias)
        valores.plot(kind='bar', color='mediumseagreen', alpha=0.8)
        plt.xlabel(col)
        plt.ylabel('Cantidad')
        plt.title(f"Frecuencia de categorías en {col}")
        plt.xticks(rotation=30, ha='right')
        plt.tight_layout()
        file_path = os.path.join(output_dir, f"{col}_bar.png")
        plt.savefig(file_path)
        plt.close()
        archivos.append(file_path)
        count += 1

    

  


    # ----------- Gráfico de Outliers ----------- ## utiliza el df numerico filtrado para calcular los outliers (outliers, practicamente valores que se alejan de la media, los que se alejan de lo "Normal")
    num_df = df.select_dtypes(include=np.number)
    if not num_df.empty and len(num_df.columns) > 0:
        from sklearn.ensemble import IsolationForest
        from sklearn.preprocessing import StandardScaler
        scaler = StandardScaler() ### desviacion standar =1 media = 0 (instancia para calculos)
        num_scaled = scaler.fit_transform(num_df) # se aplica la dessviacion standard al DF de datos numericos
        iso = IsolationForest(contamination=0.01, random_state=42, n_estimators=100) # valores recomendados de isolacion
        yhat = iso.fit_predict(num_scaled) ## se hace un isolation forest, con los datos recomendados, se predice etiquetas 1 = observacion normal  -1 = outliers
        outliers_mask = (yhat == -1)
        if outliers_mask.sum() > 0:
            plt.figure(figsize=(8,4))
            for col in num_df.columns[:3]:
                plt.scatter(
                    df.index[outliers_mask],
                    num_df.loc[outliers_mask, col],
                    label=f"Outliers {col}",
                    alpha=0.7
                )
            plt.title("Distribución de Outliers (Isolation Forest)")
            plt.xlabel("Índice de fila")
            plt.ylabel("Valor")
            plt.legend()
            plt.tight_layout()
            file_path = os.path.join(output_dir, "outliers_isolationforest.png")
            plt.savefig(file_path)
            plt.close()
            archivos.append(file_path)

    return archivos



# ----------------- Clustering ----------------- ## ordena grupos de cosas que tienen datos en comun , patrones etc..
def clustering_automatico(df):
    # Columnas numéricas relevantes
    ## igual a los graficos, filtramos por columnas utiles, no columnas unicas como ids o tracking numbers etc.., que tienen variacion  hasta la linea 269
    num_df = df.select_dtypes(include=np.number).copy()
    num_df = num_df.loc[:, (num_df.nunique() > 1) & (num_df.nunique() < 0.5 * len(df))]
    exclude_keywords = ["id", "code", "código", "identificador", "track", "number"]
    num_df = num_df[[c for c in num_df.columns if not any(k in c.lower() for k in exclude_keywords)]]
    num_df = num_df.fillna(num_df.median()) ## rellena valores nulos con la media de los datos en caso de que existan nulos.

   

    if num_df.shape[0] < 5 or num_df.shape[1] < 2:
        df["DBSCAN_cluster"] = -1
        return df

    # Escalado  si hay muchas dimensiones
    X_scaled = StandardScaler().fit_transform(num_df)
    if X_scaled.shape[1] > 6:
        X_scaled = PCA(n_components=6, random_state=42).fit_transform(X_scaled)

    # Ajuste  de eps
    neigh = NearestNeighbors(n_neighbors=5).fit(X_scaled)
    distances = np.sort(neigh.kneighbors(X_scaled)[0][:, -1])
    eps = max(np.percentile(distances, 85), 0.3)

    # Ajuste automático de min_samples 
    min_samples = max(5, int(len(df) * 0.005)) 

   
    df["DBSCAN_cluster"] = DBSCAN(eps=eps, min_samples=min_samples).fit_predict(X_scaled)
    return df


def graficar_clusters(df, output_dir="graficos", max_puntos=2000):
    if "DBSCAN_cluster" not in df.columns:
        print("No hay clusters calculados.")
        return None

    num_df = df.select_dtypes(include=np.number).fillna(0)
    if num_df.shape[1] < 2:
        print("No hay suficientes columnas numéricas para clustering.")
        return None

    # Muestreo para visualización
    if len(df) > max_puntos:
        df_sample = df.sample(n=max_puntos, random_state=42)
        X = num_df.loc[df_sample.index].values
        clusters = df_sample["DBSCAN_cluster"].values
    else:
        X = num_df.values
        clusters = df["DBSCAN_cluster"].values

     
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    
    tsne = TSNE(n_components=2, random_state=42, perplexity=86)
    X_2d = tsne.fit_transform(X_scaled)

    
    unique_clusters = np.unique(clusters)
    colors = sns.color_palette("tab10", n_colors=len(unique_clusters))

    plt.figure(figsize=(8,6))
    for i, cluster in enumerate(unique_clusters):
        mask = clusters == cluster
        label = f"Cluster {cluster}" if cluster != -1 else "Ruido"
        plt.scatter(X_2d[mask,0], X_2d[mask,1], s=20, alpha=0.4, color=colors[i % 10], label=label)

    plt.title("Clusters detectados (DBSCAN) con t-SNE")
    plt.xlabel("t-SNE 1")
    plt.ylabel("t-SNE 2")
    plt.legend()
    plt.tight_layout()

    os.makedirs(output_dir, exist_ok=True)
    file_path = os.path.join(output_dir, "dbscan_clusters_tsne.png")
    plt.savefig(file_path)
    plt.close()

    print(f"Gráfico de clusters guardado en: {file_path}")
    return file_path

# ----------------- Resumen OpenAI -----------------
def resumen_openAI(df, max_filas=50): ## muestra total 50 rows del documento
    num_df = df.select_dtypes(include=np.number)
    if num_df.empty:
        return "No hay datos numéricos para resumir."

    sample_df = num_df.sample(min(max_filas, len(num_df)), random_state=42) ## muestra aleatoriamente 50 filas si tiene menos toma todo el doc, para reducir consumo de creditos de openAI

    cols_validas = [
    col for col in sample_df.select_dtypes(include='number').columns ## filtro para columnas numericas que tienen valores unicos como el tracking number
    if sample_df[col].nunique() < 0.9 * len(sample_df)
    ]

    desc = sample_df[cols_validas].describe()

    # Estadísticas
    ##desc = sample_df.describe() ## saca del df filtrado media,desviacion standard, minimo,maximo y se guardan en los valores de abajo
    mean = desc.loc['mean'].to_dict()
    std = desc.loc['std'].to_dict()
    _min = desc.loc['min'].to_dict()
    _max = desc.loc['max'].to_dict()
    median = desc.loc['50%'].to_dict()
    moda = sample_df.mode().iloc[0].to_dict() ## calcula la moda de cada columna.
    
    # Correlaciones y outliers
    corr = sample_df.corr().round(2).to_dict()
    outliers = detectar_outliers(sample_df).to_dict()
    
    # Prompt recibe las variables para hacer la pregunta.
    prompt = f"""
        Actúa como un analista de datos profesional que redacta informes claros y naturales para personas sin conocimientos técnicos. 
        No digas frases como "Aquí tienes el resumen". Haz que el texto se lea como un informe humano, fluido y profesional.

        Resume estos datos (muestra {len(sample_df)} filas) incluyendo los siguientes puntos:
        - Media: { {k: round(v,2) for k,v in mean.items()} }
        - Mediana: { {k: round(v,2) for k,v in median.items()} }
        - Moda: { {k: round(v,2) for k,v in moda.items()} }
        - Desviación estándar: { {k: round(v,2) for k,v in std.items()} }
        - Min: { {k: round(v,2) for k,v in _min.items()} }
        - Max: { {k: round(v,2) for k,v in _max.items()} }
        - Correlaciones: {corr}
        - Algunos outliers detectados: {outliers}

        Incluye insights, tendencias y recomendaciones de manera clara y entendible, evitando tecnicismos innecesarios.
    """

    
    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.5,
        max_tokens=600
    )
    
    return response.choices[0].message.content

# ----------------- Preguntas  -----------------
def preguntaOpenAI(df, pregunta):
    texto = df.head(50).to_string(index=False) ## limita el analisis a 50 lineas del DF y lo hace en un texto legible, elimina los index de la fila 
    prompt = f"Basado en el siguiente documento:\n\n{texto}\n\nResponde solo con base en ese texto esta pregunta:\n{pregunta}" ## envia el df como texto y hace el promt para que el usuario haga una pregunta
    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {"role": "system", "content": "Eres un asistente que responde SOLO con base en el texto que le doy."},
            {"role": "user", "content": prompt}
        ],
        max_tokens=300,
        temperature=0,
    )
    respuesta = response.choices[0].message.content
    print("\nRespuesta OpenAI:\n", respuesta)
    return respuesta

# ----------------- Generar PDF -----------------
def generar_pdf(resumen_texto, archivos_graficos, output_pdf="resumen_final.pdf"):
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    # Resumen
    pdf.add_page()
    pdf.set_font("Arial", "B", 16)
    pdf.cell(0, 10, "Resumen Automático de Datos", ln=True, align="C")
    pdf.ln(10)
    pdf.set_font("Arial", "", 12)
    pdf.multi_cell(0, 8, resumen_texto) ## se agrega y se da formato al resumen creado por openAI
    # Gráficos
    for archivo in archivos_graficos: ## el metodo recibe los graficos del metodo anterior
        pdf.add_page() ## pagina por grafico
        pdf.image(archivo, x=15, w=180)
    pdf.output(output_pdf)
    print(f"PDF generado: {output_pdf}")

## elimina la carpeta de graficos para hacer una nueva al ejecutar el programa, en caso de que exista una
def limpiar_carpeta_graficos(output_dir="graficos"):
    """Elimina todos los archivos de la carpeta de gráficos."""
    if os.path.exists(output_dir):
        for archivo in os.listdir(output_dir):
            ruta = os.path.join(output_dir, archivo)
            if os.path.isfile(ruta):
                try:
                    os.remove(ruta)
                except Exception as e:
                    print(f"No se pudo eliminar {ruta}: {e}")
# ----------------- Ejecución -----------------
if __name__ == "__main__":
    # Selección de archivos
    rutas = seleccionar_archivos()
    if not rutas:
        print("No se seleccionó ningún archivo")
        exit()

    df = cargar_archivos(rutas)
    if df.empty:
        print("No hay datos para procesar")
        exit()

    df = limpiar_datos(df) ## se limpian con el metodo , formato de columnas, elimina datos unicos (ids ,tracking number etc..), se borran espacios vacios de las columnas , borra duplicados, borra datos nulos 

    limpiar_carpeta_graficos()
    
    archivos = graficos_principales(df)

    df = clustering_automatico(df)
    cluster_grafico = graficar_clusters(df)
    if cluster_grafico:
        archivos.append(cluster_grafico)  

    resumen_texto = resumen_openAI(df)

    generar_pdf(resumen_texto, archivos)

    

    while True:
        pregunta = input("\nSi deseas hacer una pregunta sobre el dataset, escríbela (o 'salir' para terminar): ")
        if pregunta.lower() in ['salir', 'no']:
            break
        preguntaOpenAI(df, pregunta)

