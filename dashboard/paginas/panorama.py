"""Página: Panorama econômico."""

from datetime import date

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import dados
from formatos import mes_ano, pct, reais
from graficos import CORES, estilizar

st.title("📈 Panorama econômico")
st.caption("Juros, inflação e dólar no Brasil, com dados oficiais do Banco Central.")

try:
    diarios = dados.diarios()
    mensais = dados.mensais()
except dados.SemDadosError:
    st.warning(dados.AVISO_SEM_DADOS, icon="⏳")
    st.stop()


# ---------- Indicadores do momento ----------


def ultimo_valido(df: pd.DataFrame, coluna: str) -> pd.Series:
    return df.loc[df[coluna].notna()].iloc[-1]


def variacao_pp(atual: float, anterior: float) -> str:
    """Diferença em pontos percentuais, no padrão brasileiro."""
    diferenca = atual - anterior
    return f"{'+' if diferenca >= 0 else ''}{pct(diferenca)} p.p.".replace("%", "")


hoje_selic = ultimo_valido(diarios, "selic_meta_aa_pct")
selic_ha_um_ano = diarios.loc[
    diarios["data"] <= date(hoje_selic["data"].year - 1, hoje_selic["data"].month, 1)
].iloc[-1]
ipca = ultimo_valido(mensais, "ipca_12m_pct")
ipca_anterior = mensais.loc[mensais["mes"] < ipca["mes"]].dropna(subset=["ipca_12m_pct"]).iloc[-1]
juro_real = ultimo_valido(mensais, "juro_real_12m_pct")
dolar = ultimo_valido(diarios, "dolar_venda")
dolar_anterior = (
    diarios.loc[diarios["data"] < dolar["data"]].dropna(subset=["dolar_venda"]).iloc[-1]
)

c1, c2, c3, c4 = st.columns(4)
c1.metric(
    "Meta Selic",
    pct(hoje_selic["selic_meta_aa_pct"]),
    variacao_pp(hoje_selic["selic_meta_aa_pct"], selic_ha_um_ano["selic_meta_aa_pct"]),
    delta_color="off",
    help=f"Ao ano, em {hoje_selic['data']:%d/%m/%Y}. Variação: em relação a 12 meses antes.",
)
c2.metric(
    "IPCA em 12 meses",
    pct(ipca["ipca_12m_pct"]),
    variacao_pp(ipca["ipca_12m_pct"], ipca_anterior["ipca_12m_pct"]),
    delta_color="inverse",  # inflação subindo é ruim
    help=f"Acumulado até {mes_ano(ipca['mes'])}. Variação: em relação ao mês anterior.",
)
c3.metric(
    "Juro real em 12 meses",
    pct(juro_real["juro_real_12m_pct"]),
    help=(
        f"Quanto o CDI rendeu acima da inflação nos 12 meses até {mes_ano(juro_real['mes'])} "
        "(fórmula de Fisher)."
    ),
)
variacao_dolar = (dolar["dolar_venda"] / dolar_anterior["dolar_venda"] - 1) * 100
c4.metric(
    "Dólar",
    reais(dolar["dolar_venda"], 4),
    f"{'+' if variacao_dolar >= 0 else ''}{pct(variacao_dolar)}",
    delta_color="off",
    help=(
        f"Comercial (venda), em {dolar['data']:%d/%m/%Y}. "
        "Variação: em relação ao dia útil anterior."
    ),
)

st.divider()


# ---------- Filtro de período ----------

PERIODOS = {"1 ano": 1, "5 anos": 5, "10 anos": 10, "Desde 2000": None}
escolha = st.segmented_control("Período", list(PERIODOS), default="10 anos")
anos = PERIODOS[escolha or "10 anos"]
ultimo_dia = diarios["data"].iloc[-1]
inicio = date(2000, 1, 1) if anos is None else date(ultimo_dia.year - anos, ultimo_dia.month, 1)

diarios_periodo = diarios[diarios["data"] >= inicio]
mensais_periodo = mensais[mensais["mes"] >= inicio]


# ---------- Juros x inflação ----------

st.subheader("Juros x inflação")
st.caption(
    "Quando a inflação sobe, o Banco Central aumenta a Selic para segurar os preços. "
    "A distância entre as linhas é, aproximadamente, o ganho real de quem aplica no CDI."
)
fig = go.Figure()
fig.add_scatter(
    x=mensais_periodo["mes"],
    y=mensais_periodo["selic_meta_fim_mes_aa_pct"],
    name="Meta Selic (% a.a.)",
    line={"color": CORES["selic"], "shape": "hv", "width": 2.5},
    hovertemplate="%{y:.2f}%",
)
fig.add_scatter(
    x=mensais_periodo["mes"],
    y=mensais_periodo["ipca_12m_pct"],
    name="IPCA em 12 meses (%)",
    line={"color": CORES["ipca"], "width": 2.5},
    hovertemplate="%{y:.2f}%",
)
st.plotly_chart(estilizar(fig, "% ao ano"), width="stretch")


# ---------- Juro real ----------

col_esq, col_dir = st.columns(2)

with col_esq:
    st.subheader("Juro real em 12 meses")
    st.caption("CDI acumulado acima da inflação. Abaixo de zero, a aplicação perdeu para o IPCA.")
    juro = mensais_periodo.dropna(subset=["juro_real_12m_pct"])
    fig = go.Figure()
    fig.add_bar(
        x=juro["mes"],
        y=juro["juro_real_12m_pct"],
        marker_color=[
            CORES["juro_real"] if v >= 0 else CORES["ipca"] for v in juro["juro_real_12m_pct"]
        ],
        hovertemplate="%{y:.2f}%<extra></extra>",
        name="Juro real",
    )
    fig.update_layout(showlegend=False)
    st.plotly_chart(estilizar(fig, "%"), width="stretch")

with col_dir:
    st.subheader("Dólar comercial")
    st.caption("Cotação de venda em cada dia útil.")
    fig = go.Figure()
    fig.add_scatter(
        x=diarios_periodo["data"],
        y=diarios_periodo["dolar_venda"],
        name="Dólar",
        line={"color": CORES["dolar"], "width": 1.8},
        hovertemplate="R$ %{y:.4f}<extra></extra>",
    )
    fig.update_layout(showlegend=False)
    st.plotly_chart(estilizar(fig, "R$"), width="stretch")

st.caption(
    f"Fonte: Banco Central do Brasil (SGS). Último dado: {ultimo_dia:%d/%m/%Y}. "
    "Dia útil = dia com CDI publicado."
)
