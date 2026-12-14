"""Catálogo das séries do SGS (Banco Central) que o pipeline coleta."""

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class Serie:
    codigo: int
    nome: str
    frequencia: str  # "diaria" ou "mensal"
    unidade: str
    inicio_historico: date


SERIES: tuple[Serie, ...] = (
    Serie(432, "selic_meta", "diaria", "% a.a.", date(2000, 1, 1)),
    Serie(11, "selic_diaria", "diaria", "% a.d.", date(2000, 1, 1)),
    Serie(12, "cdi", "diaria", "% a.d.", date(2000, 1, 1)),
    Serie(1, "dolar_venda", "diaria", "R$", date(2000, 1, 1)),
    Serie(433, "ipca", "mensal", "% no mês", date(2000, 1, 1)),
    # Poupança: uma linha por data de aniversário, com dataFim um mês depois.
    Serie(195, "poupanca", "diaria", "% no período", date(2012, 5, 4)),
)


def buscar_serie(codigo: int) -> Serie:
    for serie in SERIES:
        if serie.codigo == codigo:
            return serie
    raise ValueError(f"Série {codigo} não está no catálogo")
