"""Testes de integridade das DAGs.

Precisam do Airflow instalado, então rodam dentro do contêiner (ver README).
Fora dele, são ignorados.
"""

from pathlib import Path

import pytest

pytest.importorskip("airflow")

from airflow.models import DagBag  # noqa: E402

from extract.series import SERIES  # noqa: E402

PASTA_DAGS = Path(__file__).parent.parent / "dags"


@pytest.fixture(scope="module")
def dagbag():
    # Os exemplos do Airflow já estão desligados (AIRFLOW__CORE__LOAD_EXAMPLES=false).
    return DagBag(dag_folder=str(PASTA_DAGS))


def test_dags_carregam_sem_erros(dagbag):
    assert dagbag.import_errors == {}


@pytest.mark.parametrize("dag_id", ["bcb_sgs_diario", "bcb_carga_historica"])
def test_dag_tem_uma_tarefa_por_serie(dagbag, dag_id):
    dag = dagbag.get_dag(dag_id)
    tarefas_de_carga = {t for t in dag.task_ids if t.startswith("carregar_")}
    assert tarefas_de_carga == {f"carregar_{s.nome}" for s in SERIES}


@pytest.mark.parametrize("dag_id", ["bcb_sgs_diario", "bcb_carga_historica"])
def test_tabelas_sao_criadas_antes_das_cargas(dagbag, dag_id):
    dag = dagbag.get_dag(dag_id)
    criar = dag.get_task("criar_tabelas")
    assert criar.downstream_task_ids == {t for t in dag.task_ids if t.startswith("carregar_")}


@pytest.mark.parametrize("dag_id", ["bcb_sgs_diario", "bcb_carga_historica"])
def test_dbt_roda_depois_de_todas_as_cargas(dagbag, dag_id):
    dag = dagbag.get_dag(dag_id)
    dbt = dag.get_task("dbt_build")
    assert dbt.upstream_task_ids == {t for t in dag.task_ids if t.startswith("carregar_")}
    assert dbt.downstream_task_ids == set()


def test_dag_diaria_roda_em_dias_uteis_com_retentativas(dagbag):
    dag = dagbag.get_dag("bcb_sgs_diario")
    assert dag.schedule == "0 20 * * 1-5"
    assert dag.catchup is False
    # As cargas falam com a API do BCB e têm 3 retentativas;
    # o dbt tem só 1, porque um teste de qualidade falhando não se resolve tentando de novo.
    for tarefa in dag.tasks:
        assert tarefa.retries == (1 if tarefa.task_id == "dbt_build" else 3)


def test_carga_historica_so_roda_manualmente(dagbag):
    assert dagbag.get_dag("bcb_carga_historica").schedule is None
