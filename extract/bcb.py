"""Cliente da API SGS do Banco Central.

Documentação: https://dadosabertos.bcb.gov.br/
Comportamentos da API que este módulo trata:
- Séries diárias aceitam no máximo 10 anos por consulta -> buscamos em janelas.
- Período sem dados responde HTTP 404 ("Value(s) not found") -> lista vazia.
- Algumas séries (poupança) trazem o campo extra "dataFim".
"""

from collections.abc import Iterator
from dataclasses import dataclass
from datetime import date, datetime, timedelta

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

URL_SGS = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados"
FORMATO_DATA = "%d/%m/%Y"
ANOS_POR_JANELA = 5  # abaixo do limite de 10 anos da API, com folga
TIMEOUT_SEGUNDOS = 60


@dataclass(frozen=True)
class Observacao:
    serie_codigo: int
    data: date
    valor: str  # mantido como texto na camada raw; o dbt converte no staging
    data_fim: date | None = None


def criar_sessao() -> requests.Session:
    """Sessão HTTP com retentativas para falhas temporárias da API."""
    retry = Retry(
        total=5,
        backoff_factor=2,  # espera 2s, 4s, 8s...
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=("GET",),
    )
    sessao = requests.Session()
    sessao.mount("https://", HTTPAdapter(max_retries=retry))
    return sessao


def janelas(inicio: date, fim: date, anos: int = ANOS_POR_JANELA) -> Iterator[tuple[date, date]]:
    """Divide [inicio, fim] em janelas contíguas de até `anos` anos, sem sobreposição."""
    if inicio > fim:
        return
    atual = inicio
    while atual <= fim:
        try:
            proximo = atual.replace(year=atual.year + anos)
        except ValueError:  # 29/02 em ano não bissexto
            proximo = atual.replace(year=atual.year + anos, day=28)
        fim_janela = min(proximo - timedelta(days=1), fim)
        yield atual, fim_janela
        atual = fim_janela + timedelta(days=1)


def _parse_data(texto: str) -> date:
    return datetime.strptime(texto, FORMATO_DATA).date()


def _parse_item(codigo: int, item: dict) -> Observacao:
    data_fim = item.get("dataFim")
    return Observacao(
        serie_codigo=codigo,
        data=_parse_data(item["data"]),
        valor=str(item["valor"]),
        data_fim=_parse_data(data_fim) if data_fim else None,
    )


def _buscar_janela(
    sessao: requests.Session, codigo: int, inicio: date, fim: date
) -> list[Observacao]:
    resposta = sessao.get(
        URL_SGS.format(codigo=codigo),
        params={
            "formato": "json",
            "dataInicial": inicio.strftime(FORMATO_DATA),
            "dataFinal": fim.strftime(FORMATO_DATA),
        },
        timeout=TIMEOUT_SEGUNDOS,
    )
    if resposta.status_code == 404 and "not found" in resposta.text.lower():
        return []  # período sem dados (ex.: fim de semana)
    resposta.raise_for_status()
    return [_parse_item(codigo, item) for item in resposta.json()]


def buscar_serie(
    codigo: int,
    inicio: date,
    fim: date,
    sessao: requests.Session | None = None,
) -> list[Observacao]:
    """Busca todas as observações de uma série entre `inicio` e `fim` (inclusive)."""
    sessao = sessao or criar_sessao()
    observacoes: list[Observacao] = []
    for inicio_janela, fim_janela in janelas(inicio, fim):
        observacoes.extend(_buscar_janela(sessao, codigo, inicio_janela, fim_janela))
    return observacoes
