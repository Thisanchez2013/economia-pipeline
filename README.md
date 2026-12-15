# 💰 Economia Pipeline

[![CI](https://github.com/Thisanchez2013/economia-pipeline/actions/workflows/ci.yml/badge.svg)](https://github.com/Thisanchez2013/economia-pipeline/actions/workflows/ci.yml)

Pipeline de dados que coleta todo dia útil os indicadores econômicos oficiais do Banco Central (Selic, CDI, IPCA, dólar e poupança), modela tudo com dbt, verifica a qualidade dos dados e publica um dashboard com o panorama da economia e um simulador de investimentos.

> 🗺️ Próximos passos: fundos de investimento (CVM) e Tesouro Direto. Veja o [planejamento](docs/PLANEJAMENTO.md).

> ⚠️ Projeto educacional. Não é recomendação de investimento.

## 🏗️ Arquitetura

```mermaid
flowchart LR
    BCB[("🏦 API do<br/>Banco Central")]

    subgraph Airflow["⏰ Airflow · dias úteis às 20h"]
        direction LR
        EXT["🐍 Extração<br/>extract/"]
        DBT["🧱 dbt build<br/>modelos + 51 testes"]
        EXT --> DBT
    end

    subgraph PG["🐘 PostgreSQL"]
        direction TB
        RAW[("raw")] --> STG[("staging")] --> INT[("intermediate")] --> MART[("marts")]
    end

    BCB -->|"JSON"| EXT
    EXT -->|"upsert idempotente"| RAW
    DBT -.->|"transforma"| STG
    MART --> DASH["📊 Dashboard<br/>Streamlit"]
```

Tudo roda em contêineres Docker e sobe com um único `docker compose up`.

## 🛠️ Tecnologias

`Python` `Apache Airflow` `PostgreSQL` `dbt` `Streamlit` `Plotly` `Docker` `Pytest`

## 📊 Dashboard

Disponível em **http://localhost:8501** depois do `docker compose up`.

### 📈 Panorama econômico
- Meta Selic, IPCA de 12 meses, juro real e dólar, com a variação de cada um
- Juros x inflação ao longo do tempo, juro real mês a mês e cotação do dólar
- Filtro de período: 1 ano, 5 anos, 10 anos ou desde 2000

![Página Panorama econômico: Selic, IPCA de 12 meses, juro real e dólar](docs/img/panorama.png)

### 🧮 Simulador histórico
- Quanto um valor aplicado em um mês do passado teria virado no **CDI** e na **poupança**
- Quanto seria preciso no fim do período só para **empatar com a inflação**
- Ganho real de cada investimento e evolução do saldo mês a mês

![Página Simulador histórico: R$ 1.000 de jan/2016 a nov/2026 no CDI e na poupança](docs/img/simulador.png)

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
2. Ative e dispare a DAG **`bcb_carga_historica`** para carregar todo o histórico (~35 mil linhas) e construir as tabelas do dbt.
3. Ative a DAG **`bcb_sgs_diario`**: ela roda sozinha nos dias úteis às 20h e busca só os dados novos.
4. Abra o dashboard em **http://localhost:8501**.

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
cd ..

uv run streamlit run dashboard/app.py      # dashboard em http://localhost:8501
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
uv sync --all-groups                # instala também dbt e dashboard
uv run pytest                       # unitários + integração (precisa do Postgres e dos marts)
uv run pytest -m "not integracao"   # só unitários
uv run ruff check .                 # lint
```

Os testes do dashboard usam o `AppTest` do Streamlit: abrem as duas páginas com os dados reais, sem navegador, e falham se alguma der erro.

### CI (GitHub Actions)

A cada push na `main` e em cada pull request, dois jobs rodam em paralelo:

| Job | O que faz |
|---|---|
| **Lint, testes e dbt** | Ruff, testes unitários, carga de uma amostra fixa de dados reais num Postgres temporário, `dbt build` (51 verificações) e testes de integração do banco e do dashboard |
| **Imagens Docker e DAGs** | Constrói as imagens do Airflow e do dashboard e roda os testes das DAGs dentro da imagem do Airflow |

- **Amostra fixa em vez da API do BCB.** O CI usa dados reais de 2023 em diante, guardados em `tests/fixtures/`. Assim, uma instabilidade da API do governo não deixa um PR vermelho sem motivo.
- **Teste de integração pulado é falha no CI.** Localmente, sem banco, esses testes são pulados. No CI (`EXIGIR_INTEGRACAO=1`), um pulo faz o job falhar, para o ✅ nunca aparecer sem que o banco e o dashboard tenham sido testados de verdade.

Os testes das DAGs precisam do Airflow, então rodam dentro do contêiner:

```bash
docker compose run --rm --no-deps -v "$(pwd):/opt/airflow/project" -w /opt/airflow/project \
  airflow-scheduler bash -c "pip install -q pytest responses && python -m pytest -p no:cacheprovider tests/"
```

> No Git Bash do Windows, rode antes `export MSYS_NO_PATHCONV=1`. Sem isso, o Git Bash converte `/opt/airflow/project` em um caminho do Windows.

### Deploy público

O dashboard público lê de um Postgres no [Neon](https://neon.com), atualizado de segunda a sexta às 20h pelo workflow **Atualizar dados (produção)** do GitHub Actions. O workflow roda o mesmo `extract/` e o mesmo `dbt build` das DAGs, com `--target prod`. O app no Streamlit Community Cloud se conecta com um usuário que só consegue ler os marts. O passo a passo está em [docs/DEPLOY.md](docs/DEPLOY.md).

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
- **Airflow local, GitHub Actions na nuvem.** O Airflow não tem hospedagem gratuita. Como a lógica não está nas DAGs, o workflow de produção chama o mesmo código sem duplicar nada.
- **O dashboard só lê os marts.** Nenhuma regra de negócio é recalculada na interface. A conta do simulador fica em `dashboard/simulacao.py`, separada do Streamlit e testada com Pytest.
- **O simulador só usa meses fechados** e com IPCA divulgado, para não comparar um mês parcial de CDI com a inflação.

Mais detalhes em [docs/PLANEJAMENTO.md](docs/PLANEJAMENTO.md).

## 📚 Fontes de dados

- [Banco Central — SGS](https://www3.bcb.gov.br/sgspub/)
- [CVM — Dados Abertos](https://dados.cvm.gov.br/)
- [Tesouro Transparente](https://www.tesourotransparente.gov.br/)
