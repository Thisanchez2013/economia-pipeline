"""Lógica do simulador histórico, separada da interface para ser testada com Pytest."""

from dataclasses import dataclass
from datetime import date

import pandas as pd

# Coluna de rendimento mensal (em %) de cada investimento em fct_indicadores_mensais.
INVESTIMENTOS = {
    "CDI": "cdi_mes_pct",
    "Poupança": "poupanca_mes_pct",
    "Inflação (IPCA)": "ipca_mes_pct",
}


@dataclass(frozen=True)
class Resultado:
    valor_inicial: float
    mes_inicio: date
    mes_fim: date
    evolucao: pd.DataFrame  # uma linha por mês, uma coluna por investimento (em R$)
    finais: dict[str, float]  # valor no último mês de cada investimento

    @property
    def meses(self) -> int:
        return len(self.evolucao)

    def rendimento_pct(self, investimento: str) -> float:
        return (self.finais[investimento] / self.valor_inicial - 1) * 100

    def ganho_real_pct(self, investimento: str) -> float:
        """Quanto o investimento rendeu acima da inflação (fórmula de Fisher)."""
        return (self.finais[investimento] / self.finais["Inflação (IPCA)"] - 1) * 100


def meses_simulaveis(mensais: pd.DataFrame) -> pd.DataFrame:
    """Meses fechados com CDI, poupança e IPCA publicados.

    O mês corrente fica de fora (CDI parcial), e o último mês fechado também
    pode ficar, enquanto o IBGE não divulga o IPCA dele.
    """
    colunas = list(INVESTIMENTOS.values())
    filtro = mensais["mes_fechado"] & mensais[colunas].notna().all(axis=1)
    return mensais.loc[filtro].sort_values("mes").reset_index(drop=True)


def simular(mensais: pd.DataFrame, valor: float, mes_inicio: date, mes_fim: date) -> Resultado:
    """Evolução de `valor` aplicado no início de `mes_inicio` até o fim de `mes_fim`.

    Cada mês multiplica o saldo por (1 + rendimento do mês). A linha da inflação
    mostra quanto seria preciso ter para manter o mesmo poder de compra.
    """
    if valor <= 0:
        raise ValueError("O valor aplicado precisa ser positivo")
    if mes_inicio > mes_fim:
        raise ValueError("O mês inicial precisa ser anterior ao final")

    base = meses_simulaveis(mensais)
    periodo = base[(base["mes"] >= mes_inicio) & (base["mes"] <= mes_fim)]
    if periodo.empty:
        raise ValueError("Não há dados para o período escolhido")

    evolucao = pd.DataFrame({"mes": periodo["mes"].to_numpy()})
    for nome, coluna in INVESTIMENTOS.items():
        fatores = 1 + periodo[coluna].astype(float).to_numpy() / 100
        evolucao[nome] = valor * fatores.cumprod()

    return Resultado(
        valor_inicial=valor,
        mes_inicio=periodo["mes"].iloc[0],
        mes_fim=periodo["mes"].iloc[-1],
        evolucao=evolucao,
        finais={nome: float(evolucao[nome].iloc[-1]) for nome in INVESTIMENTOS},
    )
