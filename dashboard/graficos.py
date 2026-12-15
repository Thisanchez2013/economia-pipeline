"""Estilo comum dos gráficos Plotly."""

import plotly.graph_objects as go

CORES = {
    "selic": "#2563eb",
    "ipca": "#dc2626",
    "juro_real": "#16a34a",
    "dolar": "#7c3aed",
    "CDI": "#2563eb",
    "Poupança": "#d97706",
    "Inflação (IPCA)": "#dc2626",
}


def estilizar(fig: go.Figure, titulo_y: str, altura: int = 380) -> go.Figure:
    fig.update_layout(
        height=altura,
        margin={"l": 10, "r": 10, "t": 30, "b": 10},
        separators=",.",  # vírgula decimal, ponto de milhar
        hovermode="x unified",
        legend={"orientation": "h", "yanchor": "bottom", "y": 1.02, "x": 0},
        yaxis_title=titulo_y,
        xaxis_title=None,
    )
    return fig
