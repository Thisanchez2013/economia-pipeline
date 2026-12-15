-- Séries do Banco Central com tipos corretos e o nome de cada série.
-- Grão: uma linha por série e data.

with origem as (
    select * from {{ source('raw', 'bcb_sgs') }}
),

series as (
    select * from {{ ref('bcb_series') }}
)

select
    origem.serie_codigo,
    series.nome as serie_nome,
    series.frequencia,
    series.unidade,
    origem.data,
    origem.data_fim,
    origem.valor::numeric as valor,
    origem._carregado_em as carregado_em
from origem
-- inner join: descarta códigos fora do catálogo (ex.: linhas de teste)
inner join series on series.codigo = origem.serie_codigo
-- A Selic meta pode vir com datas futuras (até a próxima reunião do Copom).
where origem.data <= current_date
