# Planejamento — Pipeline de Economia e Investimentos

> Nome provisório do repositório: `economia-pipeline` (ver decisão D1).
> Status: **MVP 1.0 concluído** 🎉 (Fases 1 a 4) · próxima: Fase 5 (v2.0)

---

## 1. Visão

Uma plataforma de dados que coleta todos os dias indicadores econômicos e dados de fundos de investimento de fontes oficiais brasileiras, organiza tudo em um banco analítico e publica um dashboard que responde perguntas como:

- Quanto o dinheiro rende de verdade (juro real) ao longo do tempo?
- Quantos fundos de cada categoria batem o CDI?
- O mercado acerta suas previsões de inflação?
- Quanto R$ 1.000 aplicados em uma data teriam rendido em cada investimento?

**Objetivo de portfólio:** demonstrar habilidades de Engenharia de Dados — extração de APIs, orquestração, modelagem dimensional, qualidade de dados, testes, CI e deploy.

> Projeto educacional. Não é recomendação de investimento.

---

## 2. Escopo

### MVP (versão 1.0)
- [ ] Extração diária das séries do Banco Central (Selic, CDI, IPCA, dólar)
- [ ] Orquestração com Airflow rodando em Docker
- [ ] Modelagem com dbt (staging → intermediate → marts) e testes de qualidade
- [ ] Dashboard Streamlit com **Panorama econômico** e **Simulador histórico**
- [ ] README com diagrama, prints e instruções para rodar

### Versão 2.0
- [ ] Fundos de investimento (CVM): cadastro e informe diário
- [ ] Página **Ranking de fundos** no dashboard
- [ ] Tesouro Direto (preços e taxas)
- [x] CI com GitHub Actions
- [x] Dashboard público com atualização automática

### Versão 3.0 (opcional)
- [ ] Expectativas do mercado (Focus) e página **O mercado acerta?**
- [ ] Alertas (ex.: aviso no Telegram quando a Selic mudar)

### Fora de escopo
- Ações da bolsa (B3): não há fonte oficial gratuita e estável
- Recomendações de investimento
- Dados em tempo real (intraday)

---

## 3. Fontes de dados

> ⚠️ Tudo nesta seção deve ser **validado na Fase 0** (endpoints, formatos e limites podem ter mudado).

### 3.1 Banco Central — SGS (séries temporais)
- Endpoint: `https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados?formato=json&dataInicial=dd/MM/aaaa&dataFinal=dd/MM/aaaa`
- Atenção: séries diárias têm **limite de período por consulta** (por volta de 10 anos). A carga histórica precisa ser feita em janelas.

| Série | Código SGS | Frequência | Unidade |
|---|---|---|---|
| Meta Selic | 432 | Diária (muda nas reuniões do Copom) | % a.a. |
| Selic diária | 11 | Diária | % a.d. |
| CDI | 12 | Diária | % a.d. |
| IPCA | 433 | Mensal | % no mês |
| Dólar comercial (venda) | 1 | Diária | R$ |
| Poupança | 195 *(confirmar)* | Mensal | % no período |

### 3.2 Banco Central — Expectativas (Focus) · v3.0
- API OData "Olinda": `https://olinda.bcb.gov.br/olinda/servico/Expectativas/versao/v1/odata/`
- Recurso principal: `ExpectativasMercadoAnuais`

### 3.3 CVM — Fundos de investimento · v2.0
- Cadastro: `https://dados.cvm.gov.br/dados/FI/CAD/DADOS/cad_fi.csv`
- Informe diário (cotas e patrimônio): `https://dados.cvm.gov.br/dados/FI/DOC/INF_DIARIO/DADOS/inf_diario_fi_AAAAMM.zip`
- Atenção: depois da **Resolução CVM 175**, o layout mudou (fundo → classe → subclasse). Conferir as colunas atuais.
- Volume alto: carregar inicialmente **só os últimos 24 meses**.

### 3.4 Tesouro Direto · v2.0
- Portal Tesouro Transparente: conjunto "Taxas dos Títulos Ofertados pelo Tesouro Direto" (CSV com histórico de preços e taxas).

---

## 4. Arquitetura

```
 ┌───────────────┐  ┌──────────┐  ┌──────────────┐
 │ Banco Central │  │   CVM    │  │   Tesouro    │
 └───────┬───────┘  └────┬─────┘  └──────┬───────┘
         └───────────────┼───────────────┘
                         ▼
             ┌───────────────────────┐
             │ extract/ (Python)     │  lógica de extração, testável,
             │                       │  independente do Airflow
             └───────────┬───────────┘
                         ▼
             ┌───────────────────────┐
             │ Airflow (DAGs)        │  agenda, retentativas, logs
             └───────────┬───────────┘
                         ▼
             ┌───────────────────────┐
             │ PostgreSQL            │  schema raw
             └───────────┬───────────┘
                         ▼
             ┌───────────────────────┐
             │ dbt                   │  staging → intermediate → marts
             │                       │  + testes de qualidade
             └───────────┬───────────┘
                         ▼
             ┌───────────────────────┐
             │ Streamlit             │  dashboard
             └───────────────────────┘
```

**Princípio central:** o código de extração fica em `extract/` como Python puro. As DAGs só **chamam** essas funções. Assim dá para testar com Pytest, rodar pelo terminal e reaproveitar fora do Airflow (ver D5).

---

## 5. Stack e decisões

| # | Decisão | Escolha | Por quê | Alternativa |
|---|---|---|---|---|
| D1 | Nome do repo | `economia-pipeline` *(provisório)* | Descritivo | `radar-economico`, `br-finance-data` |
| D2 | Linguagem | Python 3.12 | Ecossistema de dados | — |
| D3 | Gerenciador de pacotes | `uv` | Rápido, lockfile, padrão atual | Poetry, pip + requirements |
| D4 | Banco | PostgreSQL | Você já conhece; o Airflow também usa | DuckDB (mais simples, só arquivo) |
| D5 | Orquestração | Airflow 3.x em Docker | Mais pedido em vagas | Prefect, Dagster |
| D6 | Transformação | dbt-core 1.12 + dbt-postgres 1.11 | Padrão do mercado. O dbt 2 ainda não suporta Postgres *(15/12/2026)* | SQL puro |
| D7 | Dashboard | Streamlit + Plotly | Python, deploy grátis | Metabase |
| D8 | Qualidade de código | Ruff + Pytest | Lint e testes rápidos | — |
| D9 | Deploy público *(v2.0)* | Banco no Neon (Postgres grátis) + GitHub Actions agendado chamando `extract/` + dbt + Streamlit Cloud | Airflow não tem hospedagem grátis; o Airflow continua sendo o orquestrador local | Rodar o dashboard só localmente |

| D10 | Modelos mensais *(15/12/2026)* | Uma tabela só, `fct_indicadores_mensais`, no lugar de `fct_juro_real_mensal` e `fct_simulacao_base` | Mesmo grão (mês); o simulador usa os índices acumulados (`indice_cdi`, `indice_poupanca`, `indice_ipca`) | Duas tabelas |
| D11 | Staging do BCB *(15/12/2026)* | Um modelo só (`stg_bcb__sgs`) + seed com o catálogo de séries | As 6 séries têm a mesma estrutura | Um modelo por série |
| D12 | Unidades *(15/12/2026)* | Taxas em %, com sufixo `_pct` (`_aa` ao ano, `_ad` ao dia) | Lê direto no dashboard, sem conversão | Frações (0,1375) |

Registre aqui qualquer decisão nova, com a data e o motivo.

---

## 6. Modelo de dados

### 6.1 Camada `raw` (schema `raw`)
Dado como chegou, mais metadados de carga.

| Tabela | Colunas principais |
|---|---|
| `raw.bcb_sgs` | `serie_codigo`, `data`, `valor` (texto), `_carregado_em` |
| `raw.cvm_cad_fi` | colunas originais do CSV, `_carregado_em` |
| `raw.cvm_inf_diario` | colunas originais do CSV, `_arquivo_origem`, `_carregado_em` |
| `raw.tesouro_precos_taxas` | colunas originais do CSV, `_carregado_em` |

### 6.2 Camada `staging` (dbt, materializada como view)
Limpeza, tipos corretos e nomes padronizados.
- ✅ `stg_bcb__sgs`: todas as séries do BCB, com o nome vindo do seed `bcb_series` (ver D11)
- `stg_cvm__fundos`, `stg_cvm__cotas_diarias` *(v2.0)*
- `stg_tesouro__titulos` *(v2.0)*

### 6.3 Camada `intermediate` (dbt)
- ✅ `int_bcb__indicadores_diarios`: séries diárias pivotadas
- ✅ `int_bcb__cdi_mensal`: CDI do mês, compondo as taxas diárias
- ✅ `int_bcb__poupanca_mensal`: rendimento do aniversário no dia 1
- ✅ `int_bcb__ipca_mensal`
- `int_fundos_retornos`: retorno diário de cada fundo a partir da cota *(v2.0)*

### 6.4 Camada `marts` (dbt, materializada como tabela)

| Tabela | Grão (uma linha por...) | Uso no dashboard |
|---|---|---|
| ✅ `dim_calendario` | dia | eixo de tempo, dias úteis |
| ✅ `fct_indicadores_diarios` | dia útil | Panorama econômico |
| ✅ `fct_indicadores_mensais` | mês | Panorama (juro real) e Simulador histórico (ver D10) |
| `dim_fundo` | fundo | Ranking de fundos |
| `fct_rentabilidade_fundos_mensal` | fundo × mês | Ranking de fundos |
| `fct_expectativas_vs_realizado` | ano de referência × data da pesquisa | O mercado acerta? |

### 6.5 Testes de qualidade (dbt)
- `unique` e `not_null` nas chaves de todas as tabelas
- Sem dias úteis faltando nas séries diárias
- Valores dentro de faixas plausíveis (ex.: dólar entre 1 e 10, Selic entre 1 e 30)
- CDI próximo da meta Selic (até 1,5 ponto de diferença)
- Mês em andamento sem acumulado de 12 meses do CDI
- Testes unitários das contas (composição do CDI, aniversário da poupança)
- Cota de fundo sempre positiva *(v2.0)*
- Freshness: alerta após 3 dias sem carga, erro após 7

---

## 7. DAGs (Airflow)

| DAG | Agenda | Tarefas | Fase |
|---|---|---|---|
| `bcb_sgs_diario` | Dias úteis, 20h | extrair cada série (incremental) → carregar raw → `dbt build` | MVP |
| `bcb_carga_historica` | Manual | carregar todo o histórico em janelas de até 10 anos | MVP |
| `cvm_fundos` | Diária | baixar o ZIP do mês atual → carregar raw → `dbt build` | v2.0 |
| `tesouro_direto` | Diária | baixar o CSV → carregar raw → `dbt build` | v2.0 |
| `bcb_focus_semanal` | Segunda-feira | extrair expectativas → `dbt build` | v3.0 |

**Regras para todas as DAGs:**
- **Idempotência:** rodar duas vezes não duplica dados (upsert ou delete + insert por período)
- **Carga incremental:** buscar só a partir do último dado salvo
- **Retentativas:** 3 tentativas com espera, porque as APIs do governo às vezes falham

---

## 8. Estrutura do repositório

```
economia-pipeline/
├── dags/                    # DAGs do Airflow (finas: só chamam extract/)
├── extract/
│   ├── bcb.py               # cliente da API SGS
│   ├── cvm.py
│   ├── tesouro.py
│   └── db.py                # conexão e carga no Postgres
├── dbt/
│   ├── models/
│   │   ├── staging/
│   │   ├── intermediate/
│   │   └── marts/
│   ├── tests/
│   └── dbt_project.yml
├── dashboard/
│   ├── app.py
│   └── pages/
├── tests/                   # Pytest para extract/
├── docs/
│   ├── PLANEJAMENTO.md      # este arquivo
│   └── arquitetura.png
├── .github/workflows/       # CI (v2.0)
├── docker-compose.yml
├── pyproject.toml
├── .env.example
└── README.md
```

---

## 9. Roteiro

### Fase 0 — Planejamento e validação (≈ 3 dias)
- [ ] Criar o repositório no GitHub com este documento
- [x] Testar os endpoints do Banco Central (seção 3.1)
- [ ] Testar os endpoints da CVM, do Tesouro e do Focus (antes da v2.0)
- [x] Confirmar os códigos SGS e o limite de período
- [x] Fechar as decisões da seção 5

**O que a validação do BCB mostrou (14/12/2026):**
- Os 6 códigos SGS estão corretos, inclusive o 195 (poupança)
- Séries diárias aceitam no máximo 10 anos por consulta; acima disso a API retorna erro
- Período sem dados retorna HTTP 404 ("Value(s) not found"), e não uma lista vazia
- A poupança (195) traz o campo extra `dataFim` e uma linha por data de aniversário
- A Selic meta (432) tem datas futuras no endpoint `/ultimos/N`; o staging deve filtrar `data <= hoje`
- A porta 5432 já estava ocupada na máquina de desenvolvimento → Postgres do projeto na 5433

### Fase 1 — Extração do Banco Central (semana 1) ✅
- [x] Configurar o projeto com `uv`, Ruff e Pytest
- [x] `docker-compose.yml` com Postgres
- [x] `extract/bcb.py`: buscar uma série por período, com janelas para períodos longos
- [x] `extract/db.py`: gravar no `raw.bcb_sgs` de forma idempotente
- [x] Testes com respostas da API simuladas (18 testes, 3 de integração)
- [x] Rodar a carga histórica pelo terminal (~35 mil linhas, 6 séries)
- **Pronto quando:** o histórico das 6 séries está no Postgres e os testes passam

### Fase 2 — Orquestração (semana 2) ✅
- [x] Airflow 3.4.1 no Docker Compose (LocalExecutor, ~1 GB de memória)
- [x] DAGs `bcb_carga_historica` e `bcb_sgs_diario`
- [x] Carga incremental e retentativas
- [x] Testes de integridade das DAGs (rodam dentro do contêiner do Airflow)
- **Pronto quando:** a DAG diária roda sozinha e não duplica dados

**O que apareceu na primeira execução real (14/12/2026):**
- A API do BCB respondeu uma vez HTTP 200 **sem JSON válido** na série do dólar. A retentativa do Airflow resolveu, e o cliente (`extract/bcb.py`) passou a tentar de novo esse caso por conta própria, com um erro claro se continuar.
- Ao ser ativada, a DAG diária executou sozinha o último dia útil agendado (11/12). É o comportamento esperado com `catchup=False`.
- No Airflow 3, `DagBag` não aceita mais `include_examples` e o horário fica em `dag.schedule`.

### Fase 3 — Modelagem com dbt (semana 3) ✅
- [x] Projeto dbt com os modelos de staging, intermediate e marts das seções 6.2 a 6.4 (só BCB)
- [x] Testes de qualidade da seção 6.5 (51 verificações, incluindo 2 testes unitários)
- [x] `dbt build` como última tarefa da DAG (imagem própria do Airflow com dbt)
- [x] Gerar a documentação do dbt (`dbt docs`)
- **Pronto quando:** `dbt build` passa sem erros e os marts estão populados

**O que apareceu na Fase 3 (15/12/2026):**
- Os números conferem com os oficiais: IPCA 2024 = 4,83%, CDI 2024 = 10,88%, dólar em 31/12/2024 = R$ 6,1923; 2025 teve 252 dias úteis.
- O mês corrente mostrava um "CDI de 12 meses" calculado com o mês pela metade. Agora o acumulado só aparece em mês fechado, protegido por um teste (`assert_mes_aberto_sem_acumulado_cdi`).
- Nos testes unitários, valores decimais esperados vão entre aspas no YAML (`"3.020000"`). Sem aspas, o YAML descarta os zeros e a comparação falha.
- A janela de freshness usa a data da carga (`_carregado_em`), e não a data do dado.

### Fase 4 — Dashboard e README (semana 4) → **MVP 1.0** 🎉
- [x] Streamlit: página Panorama econômico
- [x] Streamlit: página Simulador histórico
- [x] Dashboard no `docker compose` (http://localhost:8501)
- [x] Diagrama da arquitetura (Mermaid, desenhado pelo próprio GitHub)
- [x] README com como rodar e decisões técnicas
- [x] Prints do dashboard no README (`docs/img/panorama.png` e `docs/img/simulador.png`)
- [ ] Fixar o repositório no perfil do GitHub

**O que apareceu na Fase 4 (15/12/2026):**
- O teste de instalação do zero (cópia do projeto com volumes vazios) achou um bug: o dashboard aberto antes da primeira carga mostrava um erro do Postgres. Agora mostra um aviso com o que fazer, e o erro não entra no cache (senão o aviso ficaria por até 1 hora depois da carga).
- Do zero: tudo saudável em ~50 s, e a carga histórica completa termina em poucos minutos.
- O simulador só usa meses fechados e com IPCA divulgado.
- O `container_name` fixo do Postgres foi removido: ele impedia subir uma segunda cópia do projeto para testes.

### Fase 5 — v2.0
- [ ] Fundos da CVM (cadastro + informe diário), Tesouro Direto
- [ ] Página Ranking de fundos
- [x] CI com GitHub Actions (Ruff, Pytest, `dbt build` em banco de teste, imagens Docker e DAGs) *(15/12/2026)*
- [x] Deploy público (decisão D9): workflow agendado + Neon + Streamlit Cloud, usuário só de leitura para o dashboard, guia em `docs/DEPLOY.md` *(15/12/2026)*

---

## 10. Riscos

| Risco | Impacto | Como lidar |
|---|---|---|
| API do governo fora do ar ou lenta | DAG falha | Retentativas, carga incremental, alerta no log |
| Mudança no layout dos arquivos da CVM | Pipeline quebra | Testes no dbt, validar colunas na extração |
| Docker do Airflow pesado (exige ~4 GB de RAM) | Máquina lenta | Subir o Airflow só quando necessário; alternativa: Astro CLI |
| Volume da CVM | Banco cresce rápido | Começar com 24 meses; agregar antes de publicar |
| Limite do plano grátis do Neon | Deploy falha | Publicar só os marts agregados |
| Escopo crescer demais | Projeto não termina | Seguir o MVP; ideias novas vão para a v2.0 ou v3.0 |

---

## 11. Definição de pronto (MVP)

- [x] `docker compose up` sobe tudo do zero seguindo o README *(testado em 15/12/2026 com volumes vazios)*
- [x] Dados atualizados automaticamente todo dia útil
- [x] `dbt build` passa com todos os testes
- [x] `pytest` passa
- [x] Dashboard com duas páginas funcionando
- [x] README com diagrama, prints e decisões técnicas
