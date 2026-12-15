"""Formatação de números no padrão brasileiro (vírgula decimal, ponto de milhar)."""

from datetime import date

MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]


def _br(numero: float, casas: int) -> str:
    texto = f"{numero:,.{casas}f}"
    return texto.replace(",", "_").replace(".", ",").replace("_", ".")


def pct(numero: float | None, casas: int = 2) -> str:
    return "—" if numero is None else f"{_br(numero, casas)}%"


def reais(numero: float | None, casas: int = 2) -> str:
    return "—" if numero is None else f"R$ {_br(numero, casas)}"


def mes_ano(dia: date) -> str:
    return f"{MESES[dia.month - 1]}/{dia.year}"
