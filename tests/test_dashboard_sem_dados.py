"""O dashboard aberto antes da primeira carga (tabelas do dbt ainda não existem).

Não precisa do banco: a consulta é substituída por uma que falha como o Postgres falharia.
"""

from pathlib import Path

import pytest

pytest.importorskip("streamlit")

from streamlit.testing.v1 import AppTest  # noqa: E402

import dados  # noqa: E402

APP = str(Path(__file__).parent.parent / "dashboard" / "app.py")


@pytest.fixture
def banco_sem_marts(monkeypatch):
    def sem_tabelas(_sql):
        raise dados.SemDadosError('relation "marts.fct_indicadores_diarios" does not exist')

    monkeypatch.setattr(dados, "_consultar", sem_tabelas)
    dados.diarios.clear()
    dados.mensais.clear()
    yield
    dados.diarios.clear()
    dados.mensais.clear()


@pytest.mark.parametrize("pagina", [None, "paginas/simulador.py"])
def test_mostra_aviso_em_vez_de_erro(banco_sem_marts, pagina):
    app = AppTest.from_file(APP, default_timeout=30).run()
    if pagina:
        app.switch_page(pagina).run()

    assert not app.exception
    assert len(app.warning) == 1
    assert "bcb_carga_historica" in app.warning[0].value
