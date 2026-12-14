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

Pré-requisitos: [Docker](https://www.docker.com/) e [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/Thisanchez2013/economia-pipeline.git
cd economia-pipeline
cp .env.example .env

# 1. Sobe o Postgres (porta 5433)
docker compose up -d

# 2. Instala as dependências
uv sync

# 3. Carrega o histórico do Banco Central (~35 mil linhas, cerca de 1 minuto)
uv run python -m extract.load --historico

# 4. Nas próximas vezes, carrega só os dados novos
uv run python -m extract.load
```

## 🧪 Testes

```bash
uv run pytest              # unitários + integração (precisa do Postgres rodando)
uv run pytest -m "not integracao"   # só unitários
uv run ruff check .        # lint
```

## 🧠 Decisões técnicas

<!-- Resumo das decisões da seção 5 do planejamento, com o porquê de cada uma -->

## 📚 Fontes de dados

- [Banco Central — SGS](https://www3.bcb.gov.br/sgspub/)
- [CVM — Dados Abertos](https://dados.cvm.gov.br/)
- [Tesouro Transparente](https://www.tesourotransparente.gov.br/)
