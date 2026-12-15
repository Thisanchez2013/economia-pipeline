{#
    Falha se algum valor (não nulo) estiver fora da faixa [min, max].
    Serve para pegar erros grosseiros: unidade trocada, vírgula no lugar errado etc.
#}
{% test valor_entre(model, column_name, min, max) %}

select {{ column_name }}
from {{ model }}
where {{ column_name }} is not null
  and ({{ column_name }} < {{ min }} or {{ column_name }} > {{ max }})

{% endtest %}
