{#
    Falha se houver mais de uma linha com a mesma combinação de colunas.
    Uso:
      data_tests:
        - combinacao_unica:
            arguments:
              colunas: [serie_codigo, data]
#}
{% test combinacao_unica(model, colunas) %}

select
    {{ colunas | join(', ') }},
    count(*) as repeticoes
from {{ model }}
group by {{ colunas | join(', ') }}
having count(*) > 1

{% endtest %}
