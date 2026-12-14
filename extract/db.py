"""Conexão e carga no Postgres (schema raw)."""

import os
from collections.abc import Iterable
from datetime import date

import psycopg

from extract.bcb import Observacao

DATABASE_URL_PADRAO = "postgresql://economia:economia@localhost:5433/economia"

DDL = """
CREATE SCHEMA IF NOT EXISTS raw;

CREATE TABLE IF NOT EXISTS raw.bcb_sgs (
    serie_codigo  INTEGER     NOT NULL,
    data          DATE        NOT NULL,
    data_fim      DATE,
    valor         TEXT        NOT NULL,
    _carregado_em TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (serie_codigo, data)
);
"""

# Upsert: carregar o mesmo período duas vezes não duplica linhas,
# e se o BCB revisar um valor, a versão nova substitui a antiga.
UPSERT = """
INSERT INTO raw.bcb_sgs (serie_codigo, data, data_fim, valor)
VALUES (%s, %s, %s, %s)
ON CONFLICT (serie_codigo, data) DO UPDATE
SET data_fim      = EXCLUDED.data_fim,
    valor         = EXCLUDED.valor,
    _carregado_em = now()
"""


def conectar(url: str | None = None) -> psycopg.Connection:
    return psycopg.connect(url or os.environ.get("DATABASE_URL", DATABASE_URL_PADRAO))


def criar_tabelas(conn: psycopg.Connection) -> None:
    with conn.cursor() as cur:
        cur.execute(DDL)
    conn.commit()


def salvar_observacoes(conn: psycopg.Connection, observacoes: Iterable[Observacao]) -> int:
    linhas = [(o.serie_codigo, o.data, o.data_fim, o.valor) for o in observacoes]
    if not linhas:
        return 0
    with conn.cursor() as cur:
        cur.executemany(UPSERT, linhas)
    conn.commit()
    return len(linhas)


def ultima_data(conn: psycopg.Connection, serie_codigo: int) -> date | None:
    with conn.cursor() as cur:
        cur.execute("SELECT max(data) FROM raw.bcb_sgs WHERE serie_codigo = %s", (serie_codigo,))
        return cur.fetchone()[0]
