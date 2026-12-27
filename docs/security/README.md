# 🔐 Security Guide

This guide explains how to use Criteria Pattern safely when criteria comes from user-facing inputs such as URLs, JSON bodies, forms, dashboards or admin tools.

## Secure Defaults

All converters enable validation by default:

- SQL converters: `check_table_injection`, `check_column_injection`, `check_criteria_injection`, `check_operator_injection`, `check_direction_injection`, and `check_pagination_bounds` default to `True`.
- Request converters: `check_field_injection`, `check_operator_injection`, `check_direction_injection`, and `check_pagination_bounds` default to `True`.

Structural limits also apply by default:

- Request converters cap filters and orders at `100` (`max_filters` / `max_orders`).
- SQL converters cap boolean composition depth at `32` (`max_criteria_depth`) and `IN` list size at `100` (`max_in_values`).
- Explicit `valid_operators` allowlists are capped by `max_operator_allowlist`, which defaults to `len(Operator)` (currently 22).
- Pagination validation defaults to `max_page_size=1000` and `max_page_number=10000` unless you pass tighter limits.
- Text searches, including `LIKE`, keep `%` and `_` literal. LIKE-based predicates escape them in the bound pattern.

SQL converters also quote identifiers in generated SQL:

- PostgreSQL and SQLite use escaped double quotes (`"column""name"` for `column"name`).
- MySQL and MariaDB use escaped backticks (`` `column``name` `` for ``column`name``).

Filter values remain parameterized in all dialects.

Treat each `valid_*` allowlist as a **complete** enumeration of permitted values. When a check is enabled, omitted or empty field, column, operator, and direction allowlists allow no values for that dimension. An omitted `valid_tables` instead defaults to allowing the supplied `table`; an empty `valid_tables` allows no tables. For example, pass `valid_fields=['name', 'email']` to allow only those fields, or `valid_fields=[]` to reject every field.

Set individual `check_*` flags to `False` only for trusted, application-built criteria in tests or internal tooling.

## Main Rule

Criteria Pattern parameterizes **filter values** in SQL converters. That protects predicate values such as `'Doe'`, `18` or `['ACTIVE', 'PENDING']`.

SQL identifiers are different. Database drivers do not parameterize table names, selected column names, filter field names or order field names. Those values must be controlled by application code or validated with allowlists.

## Risk Matrix

| Input kind | Example | Risk | Protection |
| --- | --- | --- | --- |
| Filter value | `value='Doe'` | SQL value injection | Converter parameter binding |
| Table name | `table='users'` | SQL identifier injection | `valid_tables` allowlist (enabled by default) |
| Selected column | `columns=['name']` | SQL identifier injection | `valid_columns` allowlist (enabled by default) |
| Filter field | `field='name'` | SQL identifier injection | request field validation + SQL criteria validation on mapped SQL columns |
| Order field | `field='created_datetime'` | SQL identifier injection | request field validation + SQL criteria validation on mapped SQL columns |
| Operator | `operator='CONTAINS'` | Query behavior abuse | `valid_operators` allowlist (enabled by default) |
| Direction | `direction='DESC'` | Query behavior abuse | `valid_directions` allowlist (enabled by default) |
| Page size / number | `page_size=1000000` | Expensive query or overflow | strict `max_page_size` / `max_page_number` (enabled by default) |

## Recommended Production Flow

1. Keep allowlists in code or configuration controlled by your application.
2. Parse request data with a request converter.
3. Map public field names to internal names with `fields_mapping`.
4. Validate parsed fields, operators, directions and pagination bounds in the request converter.
5. Convert to SQL with table, column, criteria, operator, direction and pagination validation enabled.
6. Pass the returned query and parameters to your database driver without string-formatting values into the query.

```python
from criteria_pattern import Direction, Operator
from criteria_pattern.converters import BodyToCriteriaConverter, CriteriaToPostgresqlConverter


body = {
    'filters': [{'field': 'q', 'operator': 'contains', 'value': 'Doe'}],
    'orders': [{'field': 'created', 'direction': 'DESC'}],
    'page_size': 20,
    'page_number': 1,
}

fields_mapping = {'q': 'name', 'created': 'created_datetime'}
valid_fields = ['name', 'created_datetime']
valid_operators = [Operator.CONTAINS]
valid_directions = [Direction.DESC]

criteria = BodyToCriteriaConverter.convert(
    body=body,
    fields_mapping=fields_mapping,
    check_field_injection=True,
    check_operator_injection=True,
    check_direction_injection=True,
    check_pagination_bounds=True,
    valid_fields=valid_fields,
    valid_operators=valid_operators,
    valid_directions=valid_directions,
    max_page_size=100,
    max_page_number=1000,
)

query, parameters = CriteriaToPostgresqlConverter.convert(
    criteria=criteria,
    table='users',
    columns=['id', 'name', 'created_datetime'],
    check_table_injection=True,
    check_column_injection=True,
    check_criteria_injection=True,
    check_operator_injection=True,
    check_direction_injection=True,
    check_pagination_bounds=True,
    valid_tables=['users'],
    valid_columns=['id', 'name', 'created_datetime'],
    valid_operators=valid_operators,
    valid_directions=valid_directions,
    max_page_size=100,
    max_page_number=1000,
)
```

## Request Converter Validation

Request converter checks are enabled by default. Pass the allowlists and limits for the fields, operators, directions and pagination the client controls.

```python
criteria = BodyToCriteriaConverter.convert(
    body=body,
    fields_mapping={'q': 'name', 'created': 'created_datetime'},
    check_field_injection=True,
    check_operator_injection=True,
    check_direction_injection=True,
    check_pagination_bounds=True,
    valid_fields=['name', 'created_datetime'],
    valid_operators=[Operator.CONTAINS],
    valid_directions=[Direction.DESC],
    max_page_size=100,
    max_page_number=1000,
)
```

Request converters validate after applying `fields_mapping`, so `valid_fields` should contain the mapped internal names.

`valid_fields` and `valid_operators` are independent allowlists. To restrict which operators each field accepts and to parse its values strictly (for example as a `UUID` or through a value object), also pass `field_rules`. SQL converters accept the same `field_rules` and enforce the per-field operators again before rendering SQL. See [per-field filter rules](../converters/README.md#per-field-filter-rules).

## SQL Converter Validation

SQL converter checks are also enabled by default. Keep them on when request data can affect table names, selected columns or criteria fields.

```python
query, parameters = CriteriaToPostgresqlConverter.convert(
    criteria=criteria,
    table='users',
    columns=['id', 'name', 'created_datetime'],
    check_table_injection=True,
    check_column_injection=True,
    check_criteria_injection=True,
    check_operator_injection=True,
    check_direction_injection=True,
    check_pagination_bounds=True,
    valid_tables=['users'],
    valid_columns=['id', 'name', 'created_datetime'],
    valid_operators=[Operator.CONTAINS],
    valid_directions=[Direction.DESC],
    max_page_size=100,
    max_page_number=1000,
)
```

SQL converters validate criteria fields **after** applying `columns_mapping`, using the SQL column name that will appear in the generated query. The safest pattern is to map public field names in the request converter, then pass internal criteria fields to the SQL converter.

`valid_columns` must contain every mapped SQL column name that filters or orders may reference. The public criteria field name alone is not enough when `columns_mapping` redirects it to a different database column.

For field-to-field comparisons, validate every operand. Include all mapped field names in the request converter's `valid_fields` and their SQL column names in the SQL converter's `valid_columns`. This includes columns referenced inside range or membership values. Enable `allow_field_references` on endpoints that accept field comparisons.

Keep `columns_mapping` in repository configuration. For a JSON filter, allowlist its backing column in `valid_columns` and its public field name in the request converter's `valid_fields`. The SQL converter binds the configured top-level key or its encoded path and the comparison values as driver parameters.

Set `allow_ignore_case=True` only on request converters for endpoints that should accept the flag. Keep the existing field and
operator allowlists on the request converter and the SQL converter. The body converter accepts an explicit JSON
boolean on each opted-in filter, `UrlToCriteriaConverter` accepts `filters[n][ignore_case]=true`, and
`SimpleUrlToCriteriaConverter` accepts `ignore_case=name`.

## Operator Allowlisting

Do not expose every operator by default. Operators change query cost and behavior.

Examples:

- Public search boxes often need only `CONTAINS`.
- Numeric filters may need `GREATER_OR_EQUAL` and `LESS_OR_EQUAL`.
- Admin-only filters may allow `IS_NULL`, `IN` or `BETWEEN`.
- Avoid exposing expensive wildcard-heavy patterns unless the database and indexes are prepared for them.

```python
valid_operators = [Operator.CONTAINS]
```

## Pagination Bounds

Always set maximums for user-facing pagination. Defaults are intentionally broad because libraries cannot know your application limits.

```python
check_pagination_bounds=True
max_page_size=100
max_page_number=1000
```

Choose values based on your database size, indexes, latency budget and UI needs.

## Unsafe Pattern To Avoid

Avoid taking user-provided identifiers and passing them directly to SQL conversion without validation:

```python
# Avoid this for user-facing input.
query, parameters = CriteriaToPostgresqlConverter.convert(
    criteria=user_controlled_criteria,
    table=user_controlled_table,
    columns=user_controlled_columns,
)
```

Use explicit allowlists instead.

## Reporting Security Issues

Security vulnerabilities should be reported through the repository security process, not public issues. See the root [`README.md`](../../README.md) and the repository security policy for current reporting links.
