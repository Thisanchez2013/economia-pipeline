-- Indicadores de cada mês: rendimentos, inflação, acumulados de 12 meses,
-- juro real e índices acumulados (base para o simulador de investimentos).
-- Grão: uma linha por mês.

with diarios as (
    select * from {{ ref('fct_indicadores_diarios') }}
),

-- Último dia útil de cada mês: Selic meta e dólar "de fechamento".
fim_do_mes as (
    select distinct on (date_trunc('month', data))
        date_trunc('month', data)::date as mes,
        selic_meta_aa_pct as selic_meta_fim_mes_aa_pct,
        dolar_venda as dolar_fim_mes
    from diarios
    order by date_trunc('month', data), data desc
),

base as (
    select
        fim_do_mes.mes,
        fim_do_mes.mes < date_trunc('month', current_date)::date as mes_fechado,
        fim_do_mes.selic_meta_fim_mes_aa_pct,
        fim_do_mes.dolar_fim_mes,
        cdi.dias_uteis,
        cdi.cdi_mes_pct,
        poupanca.poupanca_mes_pct,
        ipca.ipca_mes_pct
    from fim_do_mes
    left join {{ ref('int_bcb__cdi_mensal') }} as cdi using (mes)
    left join {{ ref('int_bcb__poupanca_mensal') }} as poupanca using (mes)
    left join {{ ref('int_bcb__ipca_mensal') }} as ipca using (mes)
),

acumulados as (
    select
        *,
        -- Acumulado de 12 meses: só quando existem os 12 meses.
        -- O CDI do mês corrente é parcial, então o acumulado só vale para mês fechado.
        -- (A poupança do aniversário no dia 1 já é conhecida no início do mês.)
        case when count(cdi_mes_pct) over ultimos_12 = 12 and mes_fechado
            then round((exp(sum(ln(1 + cdi_mes_pct / 100)) over ultimos_12) - 1) * 100, 4)
        end as cdi_12m_pct,
        case when count(ipca_mes_pct) over ultimos_12 = 12
            then round((exp(sum(ln(1 + ipca_mes_pct / 100)) over ultimos_12) - 1) * 100, 4)
        end as ipca_12m_pct,
        case when count(poupanca_mes_pct) over ultimos_12 = 12
            then round((exp(sum(ln(1 + poupanca_mes_pct / 100)) over ultimos_12) - 1) * 100, 4)
        end as poupanca_12m_pct,
        -- Índices acumulados desde o início de cada série (base 1).
        -- Rendimento entre os meses A e B = indice[B] / indice[mês anterior a A] - 1.
        round(exp(sum(ln(1 + cdi_mes_pct / 100)) over desde_o_inicio), 8) as indice_cdi,
        round(exp(sum(ln(1 + poupanca_mes_pct / 100)) over desde_o_inicio), 8) as indice_poupanca,
        round(exp(sum(ln(1 + ipca_mes_pct / 100)) over desde_o_inicio), 8) as indice_ipca
    from base
    window
        ultimos_12 as (order by mes rows between 11 preceding and current row),
        desde_o_inicio as (order by mes rows between unbounded preceding and current row)
)

select
    *,
    -- Juro real: quanto o CDI rendeu acima da inflação (fórmula de Fisher, não subtração).
    round(((1 + cdi_12m_pct / 100) / (1 + ipca_12m_pct / 100) - 1) * 100, 4) as juro_real_12m_pct
from acumulados
