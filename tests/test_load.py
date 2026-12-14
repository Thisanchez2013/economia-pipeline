from datetime import date

from extract.load import DIAS_REPROCESSAMENTO, periodo_da_carga
from extract.series import Serie

SERIE = Serie(12, "cdi", "diaria", "% a.d.", date(2000, 1, 1))
HOJE = date(2026, 12, 14)


def test_sem_dados_no_banco_carrega_historico():
    assert periodo_da_carga(SERIE, None, HOJE, historico=False) == (date(2000, 1, 1), HOJE)


def test_flag_historico_ignora_ultima_data():
    assert periodo_da_carga(SERIE, date(2026, 12, 11), HOJE, historico=True) == (
        date(2000, 1, 1),
        HOJE,
    )


def test_incremental_volta_alguns_dias_para_pegar_revisoes():
    inicio, fim = periodo_da_carga(SERIE, date(2026, 12, 11), HOJE, historico=False)
    assert (date(2026, 12, 11) - inicio).days == DIAS_REPROCESSAMENTO
    assert fim == HOJE


def test_ultima_data_no_futuro_nao_pula_o_presente():
    # Selic meta vem com datas futuras; a próxima carga precisa cobrir os dias até hoje.
    inicio, _ = periodo_da_carga(SERIE, date(2027, 1, 27), HOJE, historico=False)
    assert inicio <= HOJE


def test_incremental_nao_comeca_antes_do_inicio_historico():
    inicio, _ = periodo_da_carga(SERIE, date(2000, 1, 3), HOJE, historico=False)
    assert inicio == date(2000, 1, 1)
