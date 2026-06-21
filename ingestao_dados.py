import pandas as pd
import snowflake.connector
from snowflake.connector.pandas_tools import write_pandas

print("1. Baixando dados oficiais do Our World in Data (OWID)...")
url = "https://raw.githubusercontent.com/owid/covid-19-data/master/public/data/owid-covid-data.csv"
df = pd.read_csv(url)

print("2. Selecionando colunas obrigatórias...")
colunas_obrigatorias = ['location', 'date', 'new_cases', 'total_deaths', 'people_vaccinated', 'population']
df_filtrado = df[colunas_obrigatorias].copy()

print("3. Filtrando dados (Páíses selecionados e recorte temporal)...")
# Filtro para reduzir as 400 mil linhas e evitar lentidão
paises_alvo = ['Brazil', 'United States', 'Argentina', 'France', 'Germany']
df_filtrado = df_filtrado[df_filtrado['location'].isin(paises_alvo)]

df_filtrado['date'] = pd.to_datetime(df_filtrado['date'])
df_filtrado = df_filtrado[(df_filtrado['date'] >= '2021-01-01') & (df_filtrado['date'] <= '2023-12-31')]

# Limpeza de dados nulos para não quebrar os gráficos do Plotly
df_filtrado = df_filtrado.dropna(subset=['location', 'date'])
df_filtrado = df_filtrado.fillna(0)

# O Snowflake trabalha melhor com colunas em maiúsculo
df_filtrado.columns = [col.upper() for col in df_filtrado.columns]

# Converte o formato interno do Pandas para uma string de data (YYYY-MM-DD)
df_filtrado['DATE'] = df_filtrado['DATE'].dt.strftime('%Y-%m-%d')

print(f"-> Filtragem concluída! Total de linhas prontas: {len(df_filtrado)}")
print("4. Conectando ao Snowflake para realizar a carga...")

# CREDENCIAIS:
ctx = snowflake.connector.connect(
    user='crisinharedes',
    password='$Feyman290600@!',
    account='mqa62859.east-us-2.azure', 
    warehouse='COMPUTE_WH',
    database='COVID_DB',
    schema='COVID_SCHEMA',
    role='ACCOUNTADMIN'
)

# Envia o DataFrame do Pandas direto para a tabela do Snowflake
success, nchunks, nrows, _ = write_pandas(ctx, df_filtrado, 'COVID_DATA')

print(f"🎉 SUCESSO! {nrows} linhas foram inseridas na tabela COVID_DATA do seu Snowflake.")
ctx.close()