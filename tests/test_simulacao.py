from datetime import date

import pandas as pd
import pytest

from formatos import mes_ano, pct, reais
from simulacao import meses_simulaveis, simular


def mensais(linhas: list[tuple]) -> pd.DataFrame:
    return pd.DataFrame(
        linhas,
        columns=["mes", "mes_fechado", "cdi_mes_pct", "poupanca_mes_pct", "ipca_mes_pct"],
    )


DADOS = mensais(
    [
        (date(2025, 1, 1), True, 1.0, 0.5, 0.2),
        (date(2025, 2, 1), True, 2.0, 0.5, 0.3),
        (date(2025, 3, 1), True, 1.0, 0.5, None),  # IPCA ainda não divulgado
        (date(2025, 4, 1), False, 0.4, 0.5, None),  # mês em andamento
    ]
)


class TestMesesSimulaveis:
    def test_exclui_mes_aberto_e_mes_sem_ipca(self):
        assert list(meses_simulaveis(DADOS)["mes"]) == [date(2025, 1, 1), date(2025, 2, 1)]

    def test_exclui_poupanca_antes_de_existir(self):
        dados = mensais(
            [
                (date(2012, 5, 1), True, 0.7, None, 0.4),
                (date(2012, 6, 1), True, 0.6, 0.5, 0.1),
            ]
        )
        assert list(meses_simulaveis(dados)["mes"]) == [date(2012, 6, 1)]


class TestSimular:
    def test_compoe_os_rendimentos_mes_a_mes(self):
        resultado = simular(DADOS, 1000, date(2025, 1, 1), date(2025, 2, 1))

        # CDI: 1000 × 1,01 × 1,02 = 1030,20 (e não 1030, que seria somar as taxas)
        assert resultado.finais["CDI"] == pytest.approx(1030.20)
        assert resultado.finais["Poupança"] == pytest.approx(1000 * 1.005 * 1.005)
        assert resultado.finais["Inflação (IPCA)"] == pytest.approx(1000 * 1.002 * 1.003)
        assert resultado.meses == 2

    def test_rendimento_e_ganho_real(self):
        resultado = simular(DADOS, 1000, date(2025, 1, 1), date(2025, 2, 1))

        assert resultado.rendimento_pct("CDI") == pytest.approx(3.02)
        # Fisher: 1,0302 / (1,002 × 1,003) − 1
        assert resultado.ganho_real_pct("CDI") == pytest.approx(
            (1.0302 / (1.002 * 1.003) - 1) * 100
        )

    def test_periodo_alem_dos_dados_e_cortado(self):
        resultado = simular(DADOS, 1000, date(2024, 1, 1), date(2025, 12, 1))

        assert resultado.mes_inicio == date(2025, 1, 1)
        assert resultado.mes_fim == date(2025, 2, 1)

    def test_primeira_linha_ja_inclui_o_rendimento_do_mes(self):
        resultado = simular(DADOS, 1000, date(2025, 1, 1), date(2025, 1, 1))
        assert resultado.evolucao["CDI"].iloc[0] == pytest.approx(1010)

    @pytest.mark.parametrize(
        ("valor", "inicio", "fim", "mensagem"),
        [
            (0, date(2025, 1, 1), date(2025, 2, 1), "positivo"),
            (1000, date(2025, 2, 1), date(2025, 1, 1), "anterior"),
            (1000, date(2030, 1, 1), date(2030, 2, 1), "Não há dados"),
        ],
    )
    def test_entradas_invalidas(self, valor, inicio, fim, mensagem):
        with pytest.raises(ValueError, match=mensagem):
            simular(DADOS, valor, inicio, fim)


class TestFormatos:
    def test_padrao_brasileiro(self):
        assert pct(13.75) == "13,75%"
        assert pct(-0.5, 1) == "-0,5%"
        assert reais(1234567.891) == "R$ 1.234.567,89"
        assert mes_ano(date(2024, 12, 1)) == "dez/2024"

    def test_valor_ausente(self):
        assert pct(None) == "—"
        assert reais(None) == "—"
