-- CDI do mês: as taxas diárias são compostas, não somadas.
-- (1 + r1) * (1 + r2) * ... - 1, calculado como exp(soma dos logaritmos).
-- Grão: uma linha por mês.

select
    date_trunc('month', data)::date as mes,
    count(*) as dias_uteis,
    round((exp(sum(ln(1 + valor / 100))) - 1) * 100, 6) as cdi_mes_pct
from {{ ref('stg_bcb__sgs') }}
where serie_nome = 'cdi'
group by 1
