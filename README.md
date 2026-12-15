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

Fluxo das duas DAGs:

```
criar_tabelas → carregar_<série> (6 tarefas, até 2 em paralelo) → dbt_build
```

As cargas têm 3 retentativas em caso de falha da API. O `dbt_build` transforma os dados e roda todos os testes de qualidade: se algum falhar, a tarefa falha e o problema aparece no Airflow.

### Sem o Airflow

Extração e transformação também rodam direto pelo terminal. É o mesmo código que as DAGs chamam:

```bash
docker compose up -d postgres              # só o banco
uv sync
uv run python -m extract.load --historico  # histórico completo
uv run python -m extract.load              # só os dados novos

cd dbt
uv run dbt build --profiles-dir .          # modelos + testes de qualidade
uv run dbt docs generate --profiles-dir . && uv run dbt docs serve --profiles-dir .  # documentação
```

## 🧱 Modelagem (dbt)

Os dados passam por três camadas, cada uma em um schema do Postgres:

| Camada | Schema | Modelos | O que faz |
|---|---|---|---|
| Staging | `staging` | `stg_bcb__sgs` | Tipos corretos, nome de cada série, descarta datas futuras |
| Intermediate | `intermediate` | `int_bcb__indicadores_diarios`, `int_bcb__cdi_mensal`, `int_bcb__poupanca_mensal`, `int_bcb__ipca_mensal` | Pivota as séries diárias e calcula os rendimentos mensais |
| Marts | `marts` | `fct_indicadores_diarios`, `fct_indicadores_mensais`, `dim_calendario` | Tabelas finais, prontas para o dashboard |

**Principais tabelas:**
- **`fct_indicadores_diarios`**: Selic meta, CDI diário e anualizado, dólar e o fator acumulado do CDI em cada dia útil
- **`fct_indicadores_mensais`**: rendimento de CDI, poupança e IPCA no mês e em 12 meses, juro real e índices acumulados para simular investimentos
- **`dim_calendario`**: todos os dias desde 2000, com a marcação de dias úteis bancários

**Qualidade dos dados (51 verificações a cada execução):**
- Chaves únicas e sem nulos em todas as tabelas
- Valores dentro de faixas plausíveis (ex.: dólar entre R$ 1 e R$ 10, Selic entre 1% e 30%)
- Nenhum buraco maior que 5 dias corridos entre dias úteis
- CDI sempre próximo da meta Selic
- Mês em andamento sem acumulado de 12 meses (o valor seria parcial)
- Atualização dos dados brutos: alerta após 3 dias sem carga, erro após 7
- **Testes unitários** das contas: composição das taxas diárias do CDI e regra do aniversário da poupança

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

> No Git Bash do Windows, rode antes `export MSYS_NO_PATHCONV=1`. Sem isso, o Git Bash converte `/opt/airflow/project` em um caminho do Windows.

## 🧠 Decisões técnicas

- **A lógica fica fora das DAGs.** O código de extração em `extract/` é Python puro, testado com Pytest e executável pelo terminal. As DAGs só definem agenda, retentativas e ordem das tarefas.
- **Cargas idempotentes.** A gravação usa upsert por `(série, data)`: rodar a mesma carga duas vezes não duplica dados, e valores revisados pelo Banco Central substituem os antigos.
- **Carga incremental com reprocessamento.** A carga diária volta 10 dias a partir do último dado salvo, para capturar revisões.
- **Consultas em janelas de 5 anos.** A API do Banco Central recusa mais de 10 anos por consulta em séries diárias.
- **LocalExecutor no Airflow.** Para um pipeline deste tamanho, ele é suficiente e evita o Celery e o Redis, deixando o ambiente com cerca de 1 GB de memória.
- **Bancos separados.** Os metadados do Airflow ficam em um Postgres próprio, separados dos dados do projeto.
- **dbt Core 1.12, e não o dbt 2.** O dbt 2 ainda não tem suporte a PostgreSQL. A versão 1 segue com suporte completo.
- **dbt num ambiente Python separado** dentro da imagem do Airflow, para as dependências dos dois não entrarem em conflito.
- **Taxas compostas, não somadas.** Rendimentos mensais e de 12 meses multiplicam os fatores, `(1 + r₁) × (1 + r₂) − 1`, e o juro real usa a fórmula de Fisher em vez de "CDI − IPCA".
- **Dia útil = dia com CDI publicado.** Assim o calendário já considera os feriados bancários, sem precisar manter uma lista de feriados.

Mais detalhes em [docs/PLANEJAMENTO.md](docs/PLANEJAMENTO.md).

## 📚 Fontes de dados

- [Banco Central — SGS](https://www3.bcb.gov.br/sgspub/)
- [CVM — Dados Abertos](https://dados.cvm.gov.br/)
- [Tesouro Transparente](https://www.tesourotransparente.gov.br/)
