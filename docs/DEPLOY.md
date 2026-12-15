# Deploy público

Como o dashboard fica no ar de graça, atualizado todo dia útil, sem o Airflow (decisão D9 do [planejamento](PLANEJAMENTO.md)).

```mermaid
flowchart LR
    GA["GitHub Actions<br/>dias úteis, 20h"] -->|extract/ + dbt build| NEON[("Neon<br/>Postgres na nuvem")]
    NEON -->|"só leitura<br/>(leitor_dashboard)"| ST["Streamlit<br/>Community Cloud"]
```

| Peça | Papel | Por quê |
|---|---|---|
| **Neon** | Postgres na nuvem, plano grátis | Mesmo banco do ambiente local, então o código não muda |
| **GitHub Actions** (`atualizar-dados.yml`) | Roda `extract.load` e `dbt build --target prod` | O Airflow não tem hospedagem grátis. O workflow chama o mesmo código que as DAGs |
| **Streamlit Community Cloud** | Hospeda o `dashboard/app.py` | Grátis e feito para apps Streamlit |

O dashboard se conecta com o usuário `leitor_dashboard`, que só consegue **ler os marts**. Mesmo que a senha dele vaze, ninguém apaga ou altera dados, nem lê a camada `raw`. A cada `dbt build --target prod` o dbt dá de novo essa permissão (`grants` em `dbt_project.yml`), porque as tabelas são recriadas.

## 1. Neon

1. Crie uma conta em [neon.com](https://neon.com) e um projeto com **Postgres 16** na região **AWS US East (N. Virginia)**. O Streamlit Cloud e o GitHub Actions rodam nos EUA, então um banco por perto deixa as consultas mais rápidas.
2. Em **Connect**, desligue **Connection pooling** e anote host, usuário (`neondb_owner`), senha e banco (`neondb`).
3. No **SQL Editor**, crie o usuário de leitura com uma senha forte (o Neon recusa senhas fracas):

   ```sql
   create role leitor_dashboard with login password 'UMA-SENHA-FORTE-AQUI';
   ```

   > Crie pelo SQL, não pela tela **Roles**: usuários criados pela tela ganham o papel `neon_superuser`, que pode ler e escrever em todas as tabelas.

## 2. GitHub Actions

1. No repositório: **Settings → Secrets and variables → Actions → New repository secret**. Crie quatro secrets com os dados do dono do banco:

   | Secret | Exemplo |
   |---|---|
   | `NEON_HOST` | `ep-xxxx-123456.us-east-1.aws.neon.tech` |
   | `NEON_USER` | `neondb_owner` |
   | `NEON_PASSWORD` | senha do `neondb_owner` |
   | `NEON_DB` | `neondb` |

2. Em **Actions → Atualizar dados (produção) → Run workflow**, marque **Recarregar todo o histórico** e rode. A primeira carga leva alguns minutos.
3. Depois disso, o workflow roda sozinho de segunda a sexta às 20h (horário de Brasília), carregando só os dias novos.

## 3. Streamlit Community Cloud

1. Entre em [share.streamlit.io](https://share.streamlit.io) com a conta do GitHub e clique em **Create app**.
2. Repositório `economia-pipeline`, branch `main`, arquivo `dashboard/app.py`.
3. Em **Advanced settings**, escolha **Python 3.12** e cole o secret com o usuário de leitura:

   ```toml
   DATABASE_URL = "postgresql://leitor_dashboard:UMA-SENHA-FORTE-AQUI@ep-xxxx-123456.us-east-1.aws.neon.tech/neondb?sslmode=require"
   ```

   O Streamlit Cloud expõe esse secret como variável de ambiente, que é como o `dashboard/dados.py` já lê a conexão.

4. As dependências vêm do `dashboard/requirements.txt`. Ele precisa ter as mesmas versões do `uv.lock`, e o `tests/test_requirements.py` falha no CI se elas divergirem.

## Limitações do plano grátis

- **Workflows agendados param depois de 60 dias sem commits no repositório.** O GitHub avisa por e-mail. Para religar, é só rodar o workflow manualmente ou fazer um commit.
- **O app do Streamlit dorme quando ninguém acessa por um tempo.** O primeiro acesso depois disso leva alguns segundos para acordar.
- **O banco do Neon também suspende quando fica parado.** A primeira consulta depois disso demora um pouco mais.
- O banco inteiro (`raw` + marts) tem poucos MB, muito abaixo do limite do plano grátis.

## Testar o ambiente `prod` sem a nuvem

Dá para simular o Neon com um Postgres local na porta 5434:

```bash
docker run -d --rm --name prod-simulado -e POSTGRES_USER=dono -e POSTGRES_PASSWORD=dono \
  -e POSTGRES_DB=neondb -p 5434:5432 postgres:16
docker exec prod-simulado psql -U dono -d neondb -c "create role leitor_dashboard login password 'leitor'"

export NEON_HOST=localhost NEON_PORT=5434 NEON_USER=dono NEON_PASSWORD=dono NEON_DB=neondb \
  DBT_SSLMODE=disable DATABASE_URL=postgresql://dono:dono@localhost:5434/neondb
uv run python -m scripts.carregar_amostra
cd dbt && uv run dbt build --target prod --profiles-dir .

docker rm -f prod-simulado
```
