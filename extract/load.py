"""Carga das séries do Banco Central no Postgres.

Uso:
    uv run python -m extract.load                # incremental (só dados novos)
    uv run python -m extract.load --historico    # histórico completo
    uv run python -m extract.load --series 12 433

As funções daqui são as mesmas que as DAGs do Airflow vão chamar na Fase 2.
"""

import argparse
import logging
from datetime import date, timedelta

import psycopg
import requests

from extract import bcb, db
from extract.series import SERIES, Serie, buscar_serie

# Na carga incremental, voltamos alguns dias para pegar valores revisados pelo BCB.
DIAS_REPROCESSAMENTO = 10

log = logging.getLogger(__name__)


def periodo_da_carga(
    serie: Serie, ultima: date | None, hoje: date, historico: bool
) -> tuple[date, date]:
    """Decide o período a buscar para uma série."""
    if historico or ultima is None:
        return serie.inicio_historico, hoje
    # min(): a Selic meta tem datas futuras (até a próxima reunião do Copom).
    inicio = min(ultima, hoje) - timedelta(days=DIAS_REPROCESSAMENTO)
    return max(inicio, serie.inicio_historico), hoje


def carregar_serie(
    conn: psycopg.Connection,
    serie: Serie,
    hoje: date,
    historico: bool = False,
    sessao: requests.Session | None = None,
) -> int:
    inicio, fim = periodo_da_carga(serie, db.ultima_data(conn, serie.codigo), hoje, historico)
    log.info("Série %s (%s): buscando de %s a %s", serie.codigo, serie.nome, inicio, fim)
    observacoes = bcb.buscar_serie(serie.codigo, inicio, fim, sessao)
    total = db.salvar_observacoes(conn, observacoes)
    log.info("Série %s (%s): %s linhas gravadas", serie.codigo, serie.nome, total)
    return total


def carregar_series(codigos: list[int] | None = None, historico: bool = False) -> dict[int, int]:
    """Carrega as séries pedidas (padrão: todas). Retorna {codigo: linhas gravadas}.

    É o ponto de entrada usado tanto pelo terminal quanto pelas DAGs do Airflow.
    """
    series = [buscar_serie(c) for c in codigos] if codigos else list(SERIES)
    hoje = date.today()
    sessao = bcb.criar_sessao()
    with db.conectar() as conn:
        db.criar_tabelas(conn)
        return {s.codigo: carregar_serie(conn, s, hoje, historico, sessao) for s in series}


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Carrega séries do Banco Central no Postgres")
    parser.add_argument("--historico", action="store_true", help="recarrega todo o histórico")
    parser.add_argument(
        "--series", type=int, nargs="+", metavar="CODIGO", help="códigos SGS (padrão: todas)"
    )
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    carregar_series(args.series, args.historico)


if __name__ == "__main__":
    main()
