-- Rendimento mensal da poupança.
-- O BCB publica uma rentabilidade para cada data de aniversário (dia 1 a 28).
-- Usamos o aniversário no dia 1, que cobre exatamente o mês-calendário.
-- Grão: uma linha por mês.

select
    date_trunc('month', data)::date as mes,
    valor as poupanca_mes_pct
from {{ ref('stg_bcb__sgs') }}
where serie_nome = 'poupanca'
  and extract(day from data) = 1
