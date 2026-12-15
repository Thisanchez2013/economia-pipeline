-- Entre dois dias úteis seguidos há no máximo 5 dias corridos
-- (o maior intervalo normal é o Carnaval: de sexta a quarta-feira).
-- Um buraco maior indica dias que a extração não trouxe.

with sequencia as (
    select
        data,
        lag(data) over (order by data) as dia_util_anterior
    from {{ ref('fct_indicadores_diarios') }}
)

select
    dia_util_anterior,
    data,
    data - dia_util_anterior as dias_corridos
from sequencia
where data - dia_util_anterior > 5
