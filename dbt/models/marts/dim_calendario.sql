-- Calendário de 2000 até hoje.
-- Dia útil = dia em que o BCB publicou o CDI (já considera feriados bancários).
-- Grão: uma linha por dia.

with dias as (
    select generate_series('2000-01-01'::date, current_date, interval '1 day')::date as data
),

uteis as (
    select data from {{ ref('fct_indicadores_diarios') }}
)

select
    dias.data,
    extract(year from dias.data)::int as ano,
    extract(quarter from dias.data)::int as trimestre,
    extract(month from dias.data)::int as mes,
    date_trunc('month', dias.data)::date as mes_ref,
    extract(day from dias.data)::int as dia,
    extract(isodow from dias.data)::int as dia_semana,
    case extract(isodow from dias.data)::int
        when 1 then 'segunda'
        when 2 then 'terça'
        when 3 then 'quarta'
        when 4 then 'quinta'
        when 5 then 'sexta'
        when 6 then 'sábado'
        else 'domingo'
    end as nome_dia_semana,
    extract(isodow from dias.data) in (6, 7) as eh_fim_de_semana,
    uteis.data is not null as eh_dia_util
from dias
left join uteis using (data)
