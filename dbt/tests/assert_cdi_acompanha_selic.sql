-- O CDI anda colado na meta Selic (normalmente 0,10 ponto abaixo).
-- Uma diferença grande indica série trocada ou erro de unidade.
-- Tolerância de 1,5 ponto: no dia em que o Copom muda a meta, o CDI ainda reflete a taxa anterior.

select
    data,
    selic_meta_aa_pct,
    cdi_aa_pct,
    abs(cdi_aa_pct - selic_meta_aa_pct) as diferenca
from {{ ref('fct_indicadores_diarios') }}
where data >= '2010-01-01'
  and abs(cdi_aa_pct - selic_meta_aa_pct) > 1.5
