"""Leitura das tabelas finais do dbt (schema marts).

O dashboard só lê os marts: nenhuma regra de negócio é recalculada aqui.
"""

import os

import pandas as pd
import psycopg
import streamlit as st

DATABASE_URL_PADRAO = "postgresql://economia:economia@localhost:5433/economia"

# Os dados mudam uma vez por dia útil (DAG das 20h): 1 hora de cache é suficiente.
CACHE_SEGUNDOS = 60 * 60


AVISO_SEM_DADOS = (
    "Ainda não há dados para mostrar. No Airflow (http://localhost:8080), ative e dispare "
    "a DAG `bcb_carga_historica`: ela carrega o histórico e constrói as tabelas do dbt. "
    "Depois, recarregue esta página."
)


class SemDadosError(Exception):
    """As tabelas do dbt ainda não existem ou estão vazias (ex.: antes da primeira carga)."""


def _consultar(sql: str) -> pd.DataFrame:
    try:
        with (
            psycopg.connect(os.environ.get("DATABASE_URL", DATABASE_URL_PADRAO)) as conn,
            conn.cursor() as cur,
        ):
            cur.execute(sql)
            colunas = [c.name for c in cur.description]
            df = pd.DataFrame(cur.fetchall(), columns=colunas)
    except (psycopg.errors.UndefinedTable, psycopg.errors.InvalidSchemaName) as erro:
        raise SemDadosError(str(erro)) from erro
    if df.empty:
        raise SemDadosError("tabela vazia")
    # Exceções não entram no cache do Streamlit: assim que a carga terminar,
    # o próximo acesso já encontra os dados.
    return df


def _numericos(df: pd.DataFrame, exceto: tuple[str, ...]) -> pd.DataFrame:
    # O Postgres devolve numeric como Decimal; o pandas e o Plotly trabalham melhor com float.
    for coluna in df.columns.difference(list(exceto)):
        df[coluna] = pd.to_numeric(df[coluna], errors="coerce")
    return df


@st.cache_data(ttl=CACHE_SEGUNDOS, show_spinner="Carregando indicadores diários...")
def diarios() -> pd.DataFrame:
    df = _consultar(
        """
        select data, selic_meta_aa_pct, cdi_aa_pct, dolar_venda
        from marts.fct_indicadores_diarios
        order by data
        """
    )
    return _numericos(df, exceto=("data",))


@st.cache_data(ttl=CACHE_SEGUNDOS, show_spinner="Carregando indicadores mensais...")
def mensais() -> pd.DataFrame:
    df = _consultar(
        """
        select
            mes, mes_fechado, selic_meta_fim_mes_aa_pct, dolar_fim_mes,
            cdi_mes_pct, poupanca_mes_pct, ipca_mes_pct,
            cdi_12m_pct, ipca_12m_pct, poupanca_12m_pct, juro_real_12m_pct
        from marts.fct_indicadores_mensais
        order by mes
        """
    )
    return _numericos(df, exceto=("mes", "mes_fechado"))
