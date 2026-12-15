# 💰 Economia Pipeline

> 🚧 Em desenvolvimento. Acompanhe o planejamento em [docs/PLANEJAMENTO.md](docs/PLANEJAMENTO.md).

Pipeline de dados que coleta diariamente indicadores econômicos (Selic, CDI, IPCA, dólar) e dados de fundos de investimento de fontes oficiais brasileiras, modela tudo com dbt e publica um dashboard interativo.

> ⚠️ Projeto educacional. Não é recomendação de investimento.

## 🏗️ Arquitetura

<!-- Substituir pelo diagrama em docs/arquitetura.png -->

```
Banco Central / CVM / Tesouro → Python → Airflow → PostgreSQL → dbt → Streamlit
```

## 🛠️ Tecnologias

`Python` `Apache Airflow` `PostgreSQL` `dbt` `Streamlit` `Docker` `Pytest`

## 📊 Dashboard

<!-- Prints e link do dashboard público -->

## ▶️ Como rodar

Pré-requisitos: [Docker](https://www.docker.com/) (com ~2 GB de memória livre) e [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/Thisanchez2013/economia-pipeline.git
cd economia-pipeline
cp .env.example .env

# Sobe o Postgres e o Airflow
docker compose up -d
```

Depois:

1. Abra o Airflow em **http://localhost:8080** (usuário `airflow`, senha `airflow`).
2. Ative e dispare a DAG **`bcb_carga_historica`** para carregar todo o histórico (~35 mil linhas).
3. Ative a DAG **`bcb_sgs_diario`**: ela roda sozinha nos dias úteis às 20h e busca só os dados novos.

### DAGs

| DAG | Agenda | O que faz |
|---|---|---|
| `bcb_sgs_diario` | Dias úteis, 20h (Brasília) | Carga incremental das 6 séries do Banco Central |
| `bcb_carga_historica` | Manual | Recarrega o histórico completo, desde 2000 |

As duas criam as tabelas e depois carregam uma série por tarefa, com até 2 tarefas em paralelo e 3 retentativas em caso de falha da API.

### Sem o Airflow

A extração também roda direto pelo terminal. É o mesmo código que as DAGs chamam:

```bash
docker compose up -d postgres              # só o banco
uv sync
uv run python -m extract.load --historico  # histórico completo
uv run python -m extract.load              # só os dados novos
```

## 🧪 Testes

```bash
uv run pytest                       # unitários + integração (precisa do Postgres rodando)
uv run pytest -m "not integracao"   # só unitários
uv run ruff check .                 # lint
```

Os testes das DAGs precisam do Airflow, então rodam dentro do contêiner:

```bash
docker compose run --rm --no-deps -v "$(pwd):/opt/airflow/project" -w /opt/airflow/project \
  airflow-scheduler bash -c "pip install -q pytest responses && python -m pytest -p no:cacheprovider tests/"
```

## 🧠 Decisões técnicas

- **A lógica fica fora das DAGs.** O código de extração em `extract/` é Python puro, testado com Pytest e executável pelo terminal. As DAGs só definem agenda, retentativas e ordem das tarefas.
- **Cargas idempotentes.** A gravação usa upsert por `(série, data)`: rodar a mesma carga duas vezes não duplica dados, e valores revisados pelo Banco Central substituem os antigos.
- **Carga incremental com reprocessamento.** A carga diária volta 10 dias a partir do último dado salvo, para capturar revisões.
- **Consultas em janelas de 5 anos.** A API do Banco Central recusa mais de 10 anos por consulta em séries diárias.
- **LocalExecutor no Airflow.** Para um pipeline deste tamanho, ele é suficiente e evita o Celery e o Redis, deixando o ambiente com cerca de 1 GB de memória.
- **Bancos separados.** Os metadados do Airflow ficam em um Postgres próprio, separados dos dados do projeto.

Mais detalhes em [docs/PLANEJAMENTO.md](docs/PLANEJAMENTO.md).

## 📚 Fontes de dados

- [Banco Central — SGS](https://www3.bcb.gov.br/sgspub/)
- [CVM — Dados Abertos](https://dados.cvm.gov.br/)
- [Tesouro Transparente](https://www.tesourotransparente.gov.br/)
