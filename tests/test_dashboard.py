"""Roda as páginas do dashboard sem navegador, com os dados reais do banco.

Precisa do Postgres rodando e dos marts do dbt construídos.
"""

from pathlib import Path

import psycopg
import pytest

pytest.importorskip("streamlit")

from streamlit.testing.v1 import AppTest  # noqa: E402

import dados  # noqa: E402

pytestmark = pytest.mark.integracao

APP = str(Path(__file__).parent.parent / "dashboard" / "app.py")


@pytest.fixture(autouse=True)
def exige_banco_com_marts():
    try:
        dados.diarios.clear()
        dados.diarios()
    except dados.SemDadosError:
        pytest.skip("Marts vazios ou inexistentes: rode a carga e o dbt build")
    except psycopg.OperationalError:
        pytest.skip("Postgres indisponível: rode `docker compose up -d`")


def test_panorama_abre_sem_erros_e_mostra_os_indicadores():
    app = AppTest.from_file(APP, default_timeout=30).run()

    assert not app.exception
    rotulos = [m.label for m in app.metric]
    assert rotulos == ["Meta Selic", "IPCA em 12 meses", "Juro real em 12 meses", "Dólar"]
    assert all(m.value.endswith("%") or m.value.startswith("R$") for m in app.metric)


def test_panorama_aceita_todos_os_periodos():
    app = AppTest.from_file(APP, default_timeout=30).run()
    for periodo in ["1 ano", "5 anos", "Desde 2000"]:
        app.button_group[0].set_value(periodo).run()
        assert not app.exception, periodo


def test_simulador_calcula_com_os_valores_padrao():
    app = AppTest.from_file(APP, default_timeout=30).run()
    app.switch_page("paginas/simulador.py").run()

    assert not app.exception
    assert [m.label for m in app.metric] == [
        "No CDI",
        "Na poupança",
        "Para empatar com a inflação",
    ]
    assert all(m.value.startswith("R$") for m in app.metric)


def test_simulador_recalcula_ao_mudar_o_valor():
    app = AppTest.from_file(APP, default_timeout=30).run()
    app.switch_page("paginas/simulador.py").run()
    cdi_com_mil = app.metric[0].value

    app.number_input[0].set_value(2000.0).run()

    assert not app.exception
    assert app.metric[0].value != cdi_com_mil
