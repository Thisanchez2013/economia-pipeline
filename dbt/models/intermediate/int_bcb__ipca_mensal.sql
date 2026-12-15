-- IPCA do mês. O BCB já publica com a data no primeiro dia do mês de referência.
-- Grão: uma linha por mês.

select
    data as mes,
    valor as ipca_mes_pct
from {{ ref('stg_bcb__sgs') }}
where serie_nome = 'ipca'
