# {{ report.title|md }}

{% for line in report.meta %}
- {{ line|md_line }}
{% endfor %}
{% for table in report.tables %}

{{ "#" * table.level }} {{ table.heading|md }}
{% if table.intro %}

{{ table.intro|md_line }}
{% endif %}
{% if table.rows %}

|{% for h in table.header %} {{ h|md }} |{% endfor %}

|{% for h in table.header %}---|{% endfor %}

{% for row in table.rows %}
|{% for cell in row %} {{ cell.text|md }} |{% endfor %}

{% endfor %}
{% endif %}
{% for label, text in table.quotes %}

{{ label|md_line }}:

{{ text|md_quote }}
{% endfor %}
{% if table.notes %}

{% for note in table.notes %}
- {{ note|md_line }}
{% endfor %}
{% endif %}
{% endfor %}
