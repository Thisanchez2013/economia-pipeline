-- Séries diárias lado a lado: uma coluna por indicador.
-- Grão: uma linha por data (inclui fins de semana, por causa da Selic meta).

select
    data,
    max(case when serie_nome = 'selic_meta' then valor end) as selic_meta_aa_pct,
    max(case when serie_nome = 'selic_diaria' then valor end) as selic_ad_pct,
    max(case when serie_nome = 'cdi' then valor end) as cdi_ad_pct,
    max(case when serie_nome = 'dolar_venda' then valor end) as dolar_venda
from {{ ref('stg_bcb__sgs') }}
where serie_nome in ('selic_meta', 'selic_diaria', 'cdi', 'dolar_venda')
group by data
