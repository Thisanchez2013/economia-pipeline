-- Indicadores em cada dia útil.
-- Dia útil = dia em que o BCB publicou o CDI.
-- Grão: uma linha por dia útil.

with dias_uteis as (
    select *
    from {{ ref('int_bcb__indicadores_diarios') }}
    where cdi_ad_pct is not null
)

select
    data,
    selic_meta_aa_pct,
    cdi_ad_pct,
    -- Taxa anualizada na convenção do mercado brasileiro: 252 dias úteis no ano.
    round((power(1 + cdi_ad_pct / 100, 252) - 1) * 100, 4) as cdi_aa_pct,
    dolar_venda,
    -- Quanto R$ 1 aplicado no CDI no início da série vale neste dia.
    round(exp(sum(ln(1 + cdi_ad_pct / 100)) over (order by data)), 10) as cdi_fator_acumulado
from dias_uteis
