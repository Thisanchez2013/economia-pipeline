"""Página: Simulador histórico."""

from datetime import date

import plotly.graph_objects as go
import streamlit as st

import dados
from formatos import mes_ano, pct, reais
from graficos import CORES, estilizar
from simulacao import INVESTIMENTOS, meses_simulaveis, simular

st.title("🧮 Simulador histórico")
st.caption(
    "Quanto um valor aplicado no passado teria virado no CDI e na poupança, "
    "e quanto seria preciso só para acompanhar a inflação."
)

try:
    mensais = dados.mensais()
except dados.SemDadosError:
    st.warning(dados.AVISO_SEM_DADOS, icon="⏳")
    st.stop()

disponiveis = list(meses_simulaveis(mensais)["mes"])
if not disponiveis:
    st.warning("Ainda não há meses completos para simular.", icon="⏳")
    st.stop()


# ---------- Entradas ----------

c1, c2, c3 = st.columns(3)
valor = c1.number_input(
    "Valor aplicado (R$)", min_value=1.0, value=1000.0, step=100.0, format="%.2f"
)
padrao_inicio = date(disponiveis[-1].year - 10, 1, 1)
mes_inicio = c2.selectbox(
    "Aplicado no início de",
    disponiveis,
    index=disponiveis.index(padrao_inicio) if padrao_inicio in disponiveis else 0,
    format_func=mes_ano,
)
finais_possiveis = [m for m in disponiveis if m >= mes_inicio]
mes_fim = c3.selectbox(
    "Resgatado no fim de",
    finais_possiveis,
    index=len(finais_possiveis) - 1,
    format_func=mes_ano,
)

resultado = simular(mensais, valor, mes_inicio, mes_fim)


# ---------- Resultado ----------

st.divider()
st.markdown(
    f"**{reais(valor)}** aplicados em **{mes_ano(resultado.mes_inicio)}** e resgatados no fim de "
    f"**{mes_ano(resultado.mes_fim)}** ({resultado.meses} meses):"
)

r1, r2, r3 = st.columns(3)
r1.metric(
    "No CDI",
    reais(resultado.finais["CDI"]),
    f"{pct(resultado.rendimento_pct('CDI'))} no período",
)
r2.metric(
    "Na poupança",
    reais(resultado.finais["Poupança"]),
    f"{pct(resultado.rendimento_pct('Poupança'))} no período",
)
r3.metric(
    "Para empatar com a inflação",
    reais(resultado.finais["Inflação (IPCA)"]),
    f"{pct(resultado.rendimento_pct('Inflação (IPCA)'))} de IPCA",
    delta_color="off",
    help="Valor necessário no fim do período para comprar o mesmo que no início.",
)

ganho_cdi = resultado.ganho_real_pct("CDI")
ganho_poupanca = resultado.ganho_real_pct("Poupança")


def frase_ganho_real(sujeito: str, ganho: float) -> str:
    """`sujeito` já com o artigo, ex.: "O CDI", "A poupança"."""
    if ganho >= 0:
        return f"**{sujeito}** rendeu **{pct(ganho)} acima da inflação**."
    return f"**{sujeito}** perdeu para a inflação: **{pct(ganho)}** de poder de compra."


st.info(
    frase_ganho_real("O CDI", ganho_cdi) + "  \n" + frase_ganho_real("A poupança", ganho_poupanca)
)


# ---------- Evolução ----------

st.subheader("Evolução do saldo")
fig = go.Figure()
for nome in INVESTIMENTOS:
    tracejado = "dash" if nome == "Inflação (IPCA)" else "solid"
    fig.add_scatter(
        x=resultado.evolucao["mes"],
        y=resultado.evolucao[nome],
        name=nome,
        line={"color": CORES[nome], "width": 2.5, "dash": tracejado},
        hovertemplate="R$ %{y:,.2f}",
    )
st.plotly_chart(estilizar(fig, "R$", altura=420), width="stretch")

st.caption(
    "Rendimento bruto, mês a mês: sem imposto de renda, taxas ou IOF. "
    "Na prática, aplicações atreladas ao CDI pagam IR (de 15% a 22,5% sobre o lucro), "
    "e a poupança é isenta. A poupança considera o aniversário no dia 1. "
    "Fonte: Banco Central do Brasil (SGS)."
)
