-- O mês corrente tem CDI parcial: o acumulado de 12 meses não pode aparecer nele,
-- senão o dashboard mostraria um número enganoso.

select mes, cdi_12m_pct
from {{ ref('fct_indicadores_mensais') }}
where not mes_fechado
  and cdi_12m_pct is not null
