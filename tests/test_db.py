"""Testes de integração: precisam do Postgres rodando (docker compose up -d)."""

from datetime import date

import psycopg
import pytest

from extract import db
from extract.bcb import Observacao

pytestmark = pytest.mark.integracao

SERIE_TESTE = -1  # código que não existe no SGS, para não misturar com dados reais


@pytest.fixture
def conn():
    try:
        conexao = db.conectar()
    except psycopg.OperationalError:
        pytest.skip("Postgres indisponível: rode `docker compose up -d`")
    db.criar_tabelas(conexao)
    yield conexao
    conexao.execute("DELETE FROM raw.bcb_sgs WHERE serie_codigo = %s", (SERIE_TESTE,))
    conexao.commit()
    conexao.close()


def contar(conn) -> int:
    return conn.execute(
        "SELECT count(*) FROM raw.bcb_sgs WHERE serie_codigo = %s", (SERIE_TESTE,)
    ).fetchone()[0]


def test_carregar_duas_vezes_nao_duplica(conn):
    obs = [Observacao(SERIE_TESTE, date(2026, 12, 10), "1.0")]

    db.salvar_observacoes(conn, obs)
    db.salvar_observacoes(conn, obs)

    assert contar(conn) == 1


def test_valor_revisado_substitui_o_antigo(conn):
    db.salvar_observacoes(conn, [Observacao(SERIE_TESTE, date(2026, 12, 10), "1.0")])
    db.salvar_observacoes(conn, [Observacao(SERIE_TESTE, date(2026, 12, 10), "1.5")])

    valor = conn.execute(
        "SELECT valor FROM raw.bcb_sgs WHERE serie_codigo = %s", (SERIE_TESTE,)
    ).fetchone()[0]
    assert valor == "1.5"


def test_ultima_data(conn):
    assert db.ultima_data(conn, SERIE_TESTE) is None

    db.salvar_observacoes(
        conn,
        [
            Observacao(SERIE_TESTE, date(2026, 12, 10), "1.0"),
            Observacao(SERIE_TESTE, date(2026, 12, 11), "1.0"),
        ],
    )

    assert db.ultima_data(conn, SERIE_TESTE) == date(2026, 12, 11)
