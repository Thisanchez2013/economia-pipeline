{#
    Por padrão o dbt junta o schema do profile com o da camada ("analytics_staging").
    Aqui usamos só o nome da camada ("staging"), que fica mais legível no banco.
#}
{% macro generate_schema_name(custom_schema_name, node) -%}
    {%- if custom_schema_name is none -%}
        {{ target.schema }}
    {%- else -%}
        {{ custom_schema_name | trim }}
    {%- endif -%}
{%- endmacro %}
