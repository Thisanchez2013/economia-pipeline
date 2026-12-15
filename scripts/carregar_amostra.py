"""Carrega a amostra fixa de dados do BCB (tests/fixtures) no banco.

Usado no CI: os testes rodam sempre sobre os mesmos dados, sem depender
da API do Banco Central estar no ar.

Uso:
    uv run python -m scripts.carregar_amostra

Para atualizar a amostra a partir do seu banco local:
    docker compose exec -T postgres psql -U economia -d economia -c "\\copy (
      select serie_codigo, data, data_fim, valor from raw.bcb_sgs
      where serie_codigo > 0 and data >= '2023-01-01' and data <= current_date
      order by serie_codigo, data) to stdout with csv header" > tests/fixtures/bcb_sgs_amostra.csv
"""

import csv
from datetime import date
from pathlib import Path

from extract import db
from extract.bcb import Observacao

AMOSTRA = Path(__file__).parent.parent / "tests" / "fixtures" / "bcb_sgs_amostra.csv"


def ler_amostra(caminho: Path = AMOSTRA) -> list[Observacao]:
    with caminho.open(encoding="utf-8", newline="") as arquivo:
        return [
            Observacao(
                serie_codigo=int(linha["serie_codigo"]),
                data=date.fromisoformat(linha["data"]),
                valor=linha["valor"],
                data_fim=date.fromisoformat(linha["data_fim"]) if linha["data_fim"] else None,
            )
            for linha in csv.DictReader(arquivo)
        ]


def main() -> None:
    observacoes = ler_amostra()
    with db.conectar() as conn:
        db.criar_tabelas(conn)
        total = db.salvar_observacoes(conn, observacoes)
    print(f"{total} linhas da amostra carregadas em raw.bcb_sgs")


if __name__ == "__main__":
    main()
