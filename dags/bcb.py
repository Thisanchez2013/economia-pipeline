"""DAGs das séries do Banco Central (SGS).

Fluxo: criar_tabelas -> carregar_<série> (uma tarefa por série) -> dbt_build

As DAGs são finas: a extração fica em extract/ (Python puro, testado com Pytest)
e as transformações em dbt/ (SQL, testado pelo dbt). Aqui só definimos agenda,
retentativas e a ordem das tarefas.
"""

from datetime import timedelta

import pendulum
from airflow.sdk import dag, task

from extract.series import SERIES

FUSO = "America/Sao_Paulo"

ARGS_PADRAO = {
    "owner": "economia-pipeline",
    # As APIs do governo às vezes ficam fora do ar por alguns minutos.
    "retries": 3,
    "retry_delay": timedelta(minutes=5),
    "retry_exponential_backoff": True,
}


@task
def criar_tabelas() -> None:
    from extract import db

    with db.conectar() as conn:
        db.criar_tabelas(conn)


@task
def carregar(codigo: int, historico: bool) -> int:
    # Import dentro da tarefa: o Airflow lê este arquivo com frequência,
    # então ele deve carregar rápido e sem tocar em rede ou banco.
    from extract.load import carregar_series

    return carregar_series([codigo], historico=historico)[codigo]


@task.bash(retries=1)
def dbt_build() -> str:
    # Roda os modelos e todos os testes de qualidade do dbt.
    # Se um teste falhar, a tarefa falha e o problema aparece no Airflow.
    # Caminhos e conexão vêm das variáveis DBT_* do docker-compose.yml.
    return '"$DBT_BIN" build'


def _montar_dag(historico: bool) -> None:
    tabelas = criar_tabelas()
    cargas = [
        carregar.override(task_id=f"carregar_{serie.nome}")(serie.codigo, historico)
        for serie in SERIES
    ]
    tabelas >> cargas
    # Só transforma depois que todas as séries foram carregadas.
    cargas >> dbt_build()


@dag(
    dag_id="bcb_sgs_diario",
    description="Carga incremental diária das séries do Banco Central",
    # Dias úteis às 20h (horário de Brasília): o BCB já publicou os dados do dia.
    schedule="0 20 * * 1-5",
    start_date=pendulum.datetime(2026, 12, 1, tz=FUSO),
    catchup=False,  # a carga é incremental pelo banco, não precisa recuperar execuções antigas
    max_active_runs=1,
    max_active_tasks=2,  # no máximo 2 chamadas simultâneas à API do BCB
    default_args=ARGS_PADRAO,
    tags=["bcb", "extracao"],
    doc_md=__doc__,
)
def bcb_sgs_diario() -> None:
    _montar_dag(historico=False)


@dag(
    dag_id="bcb_carga_historica",
    description="Recarrega todo o histórico das séries do Banco Central (execução manual)",
    schedule=None,
    start_date=pendulum.datetime(2026, 12, 1, tz=FUSO),
    catchup=False,
    max_active_runs=1,
    max_active_tasks=2,
    default_args=ARGS_PADRAO,
    tags=["bcb", "extracao", "manual"],
    doc_md=__doc__,
)
def bcb_carga_historica() -> None:
    _montar_dag(historico=True)


bcb_sgs_diario()
bcb_carga_historica()
