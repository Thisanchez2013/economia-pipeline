# Imagem do Airflow com o dbt instalado.
# O dbt fica num ambiente Python separado (/opt/dbt-venv) para que as dependências
# dele não entrem em conflito com as do Airflow.
FROM apache/airflow:3.4.1-python3.12

USER root
RUN python -m venv /opt/dbt-venv \
    && /opt/dbt-venv/bin/pip install --no-cache-dir "dbt-core==1.12.8" "dbt-postgres==1.11.0" \
    && chown -R airflow:0 /opt/dbt-venv

USER airflow
