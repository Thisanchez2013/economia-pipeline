"""Dashboard do Economia Pipeline.

Rodar: uv run streamlit run dashboard/app.py
"""

import streamlit as st

st.set_page_config(page_title="Economia Pipeline", page_icon="💰", layout="wide")

pagina = st.navigation(
    [
        st.Page("paginas/panorama.py", title="Panorama econômico", icon="📈", default=True),
        st.Page("paginas/simulador.py", title="Simulador histórico", icon="🧮"),
    ]
)

with st.sidebar:
    st.caption(
        "Dados oficiais do **Banco Central**, atualizados todo dia útil por um pipeline "
        "com Airflow, PostgreSQL e dbt."
    )
    st.caption("⚠️ Projeto educacional. Não é recomendação de investimento.")
    st.caption("[Código no GitHub](https://github.com/Thisanchez2013/economia-pipeline)")

pagina.run()
