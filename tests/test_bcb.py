from datetime import date, timedelta

import pytest
import requests
import responses
from responses import matchers

from extract import bcb

URL_CDI = bcb.URL_SGS.format(codigo=12)


class TestJanelas:
    def test_periodo_curto_gera_uma_janela(self):
        assert list(bcb.janelas(date(2024, 1, 1), date(2024, 3, 31))) == [
            (date(2024, 1, 1), date(2024, 3, 31))
        ]

    def test_periodo_longo_e_dividido_sem_buracos_nem_sobreposicao(self):
        inicio, fim = date(2000, 1, 1), date(2026, 12, 14)
        resultado = list(bcb.janelas(inicio, fim))

        assert resultado[0][0] == inicio
        assert resultado[-1][1] == fim
        for (_, fim_anterior), (inicio_seguinte, _) in zip(resultado, resultado[1:], strict=False):
            assert inicio_seguinte == fim_anterior + timedelta(days=1)

    def test_nenhuma_janela_passa_de_10_anos(self):
        for inicio, fim in bcb.janelas(date(1990, 1, 1), date(2026, 12, 31)):
            assert fim < inicio.replace(year=inicio.year + 10)

    def test_inicio_em_29_de_fevereiro(self):
        resultado = list(bcb.janelas(date(2004, 2, 29), date(2012, 1, 1)))
        assert resultado[0] == (date(2004, 2, 29), date(2009, 2, 27))
        assert resultado[1][0] == date(2009, 2, 28)

    def test_inicio_depois_do_fim_nao_gera_janela(self):
        assert list(bcb.janelas(date(2024, 2, 1), date(2024, 1, 1))) == []


class TestBuscarSerie:
    @responses.activate
    def test_envia_datas_no_formato_da_api_e_converte_resposta(self):
        responses.get(
            URL_CDI,
            match=[
                matchers.query_param_matcher(
                    {"formato": "json", "dataInicial": "10/12/2026", "dataFinal": "11/12/2026"}
                )
            ],
            json=[
                {"data": "10/12/2026", "valor": "0.050788"},
                {"data": "11/12/2026", "valor": "0.050788"},
            ],
        )

        resultado = bcb.buscar_serie(12, date(2026, 12, 10), date(2026, 12, 11))

        assert resultado == [
            bcb.Observacao(12, date(2026, 12, 10), "0.050788"),
            bcb.Observacao(12, date(2026, 12, 11), "0.050788"),
        ]

    @responses.activate
    def test_le_data_fim_da_poupanca(self):
        responses.get(
            bcb.URL_SGS.format(codigo=195),
            json=[{"data": "11/12/2026", "dataFim": "11/01/2027", "valor": "0.6109"}],
        )

        [obs] = bcb.buscar_serie(195, date(2026, 12, 11), date(2026, 12, 11))

        assert obs.data_fim == date(2027, 1, 11)

    @responses.activate
    def test_periodo_sem_dados_retorna_lista_vazia(self):
        responses.get(
            URL_CDI,
            status=404,
            json={"erro": {"statusCode": 404, "detail": "SGSNegocioException: Value(s) not found"}},
        )

        assert bcb.buscar_serie(12, date(2026, 12, 13), date(2026, 12, 13)) == []

    @responses.activate
    def test_periodo_longo_faz_uma_chamada_por_janela(self):
        responses.get(URL_CDI, json=[{"data": "02/01/2012", "valor": "0.041028"}])

        bcb.buscar_serie(12, date(2000, 1, 1), date(2026, 12, 14))

        assert len(responses.calls) == len(list(bcb.janelas(date(2000, 1, 1), date(2026, 12, 14))))

    @responses.activate
    def test_resposta_sem_json_e_tentada_de_novo(self):
        responses.get(URL_CDI, body="")  # 200 com corpo vazio
        responses.get(URL_CDI, json=[{"data": "10/12/2026", "valor": "0.050788"}])
        esperas = []

        resultado = bcb._buscar_janela(
            requests.Session(), 12, date(2026, 12, 10), date(2026, 12, 10), esperar=esperas.append
        )

        assert resultado == [bcb.Observacao(12, date(2026, 12, 10), "0.050788")]
        assert esperas == [2]

    @responses.activate
    def test_resposta_sem_json_persistente_gera_erro_claro(self):
        responses.get(URL_CDI, body="<html>Serviço indisponível</html>")

        with pytest.raises(bcb.RespostaInvalidaError, match="Série 12"):
            bcb._buscar_janela(
                requests.Session(),
                12,
                date(2026, 12, 10),
                date(2026, 12, 10),
                esperar=lambda _: None,
            )
        assert len(responses.calls) == bcb.TENTATIVAS_JSON_INVALIDO

    @responses.activate
    def test_erro_do_servidor_e_propagado(self):
        responses.get(URL_CDI, status=500)

        # sessão sem retentativas para o teste não esperar o backoff
        with pytest.raises(requests.HTTPError):
            bcb.buscar_serie(12, date(2026, 1, 1), date(2026, 1, 31), sessao=requests.Session())
