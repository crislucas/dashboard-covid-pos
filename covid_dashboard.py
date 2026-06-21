import streamlit as st
import pandas as pd
import plotly.express as px

# Configuração da página inicial
st.set_page_config(page_title="Dashboard COVID-19", layout="wide")

st.title("📊 Dashboard Analítico COVID-19")
st.markdown("Interface conectada diretamente ao data warehouse Snowflake para monitoramento e análise de indicadores da pandemia.")

# Conexão com o Snowflake usando o secrets.toml
@st.cache_resource
def criar_conexao():
    return st.connection("snowflake", type="snowflake")

conn = criar_conexao()

# Busca os dados da tabela COVID_DATA
@st.cache_data
def carregar_dados():
    query = "SELECT LOCATION, DATE, NEW_CASES, TOTAL_DEATHS, PEOPLE_VACCINATED, POPULATION FROM COVID_DATA ORDER BY DATE ASC;"
    dados = conn.query(query)
    dados.columns = [col.lower() for col in dados.columns]
    dados['date'] = pd.to_datetime(dados['date'])
    return dados

try:
    df_covid = carregar_dados()
except Exception as erro:
    st.error(f"Falha na conexão com o banco de dados Snowflake: {erro}")
    st.stop()

# --- FILTROS INTERATIVOS (Painel Lateral) ---
st.sidebar.header("Filtros Globais")
lista_paises = sorted(df_covid['location'].unique())
paises_selecionados = st.sidebar.multiselect("Selecione os Países para análise:", lista_paises, default=lista_paises[:4])

min_data = df_covid['date'].min().to_pydatetime()
max_data = df_covid['date'].max().to_pydatetime()
intervalo_datas = st.sidebar.slider("Selecione o Intervalo Temporal:", min_value=min_data, max_value=max_data, value=(min_data, max_data))

# Aplicação dos filtros
df_filtrado = df_covid[
    (df_covid['location'].isin(paises_selecionados)) & 
    (df_covid['date'] >= intervalo_datas[0]) & 
    (df_covid['date'] <= intervalo_datas[1])
]

# --- ORGANIZAÇÃO DA INTERFACE EM ABAS ---
aba_dashboard, aba_dados_brutos = st.tabs(["📊 Painel de Gráficos", "📂 Tabela de Dados Brutos"])

with aba_dashboard:
    # --- 3 KPIs OBRIGATÓRIOS ---
    st.subheader("📌 Indicadores Críticos")
    kpi_casos = int(df_filtrado['new_cases'].sum())
    kpi_obitos = int(df_filtrado.groupby('location')['total_deaths'].max().sum())
    kpi_vacinados = int(df_filtrado.groupby('location')['people_vaccinated'].max().sum())
    
    col_kpi1, col_kpi2, col_kpi3 = st.columns(3)
    col_kpi1.metric("Novos Casos (Período)", f"{kpi_casos:,}".replace(",", "."))
    col_kpi2.metric("Total de Óbitos", f"{kpi_obitos:,}".replace(",", "."))
    col_kpi3.metric("Pessoas Vacinadas (1 Dose)", f"{kpi_vacinados:,}".replace(",", "."))
    
    st.markdown("---")
    
    # --- 4 VISUALIZAÇÕES OBRIGATÓRIAS ---
    col_g1, col_g2 = st.columns(2)
    
    with col_g1:
        st.subheader("1. Evolução de Casos Novos")
        fig_linha = px.line(df_filtrado, x='date', y='new_cases', color='location',
                            labels={'date': 'Data', 'new_cases': 'Novos Casos', 'location': 'País'})
        st.plotly_chart(fig_linha, use_container_width=True)
        
    with col_g2:
        st.subheader("2. Total de Óbitos por País")
        df_barra = df_filtrado.groupby('location')['total_deaths'].max().reset_index()
        fig_barra = px.bar(df_barra, x='location', y='total_deaths', color='location',
                           labels={'location': 'País', 'total_deaths': 'Óbitos Totais'})
        st.plotly_chart(fig_barra, use_container_width=True)
        
    col_g3, col_g4 = st.columns(2)
    
    with col_g3:
        st.subheader("3. Proporção de Vacinados")
        df_pizza = df_filtrado.groupby('location')['people_vaccinated'].max().reset_index()
        fig_pizza = px.pie(df_pizza, values='people_vaccinated', names='location', hole=0.2)
        st.plotly_chart(fig_pizza, use_container_width=True)
        
    with col_g4:
        st.subheader("4. Dispersão: População × Casos")
        df_disp = df_filtrado.groupby('location').agg({'population': 'max', 'new_cases': 'sum'}).reset_index()
        fig_dispersao = px.scatter(df_disp, x='population', y='new_cases', text='location', size='new_cases',
                                   labels={'population': 'População Total', 'new_cases': 'Soma de Casos'})
        fig_dispersao.update_traces(textposition='top center')
        st.plotly_chart(fig_dispersao, use_container_width=True)

with aba_dados_brutos:
    st.subheader("📋 Dados Brutos")
    st.dataframe(df_filtrado, use_container_width=True)
    
    # Exportação em CSV
    csv_data = df_filtrado.to_csv(index=False).encode('utf-8')
    st.download_button(
        label="📥 Exportar Dados (CSV)",
        data=csv_data,
        file_name="owid_covid_data.csv",
        mime="text/csv"
    )