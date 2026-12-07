# 🔄 Converter Guide

Converters move between `Criteria` objects and external representations: SQL, decoded request bodies and URL query strings.

## Choosing A Converter

| Need | Converter |
| --- | --- |
| PostgreSQL `SELECT` query | `CriteriaToPostgresqlConverter` |
| MySQL `SELECT` query | `CriteriaToMysqlConverter` |
| MariaDB `SELECT` query | `CriteriaToMariadbConverter` |
| SQLite `SELECT` query | `CriteriaToSqliteConverter` |
| JSON-like decoded body to criteria | `BodyToCriteriaConverter` |
| Explicit bracketed URL query to criteria | `UrlToCriteriaConverter` |
| Compact suffix-based URL query to criteria | `SimpleUrlToCriteriaConverter` |

## SQL Converters

SQL converters return a `(query, parameters)` tuple.

| Converter | Placeholder style | Parameters type | Identifier style |
| --- | --- | --- | --- |
| `CriteriaToPostgresqlConverter` | `%(parameter_0)s` | `dict[str, object]` | quotes table and column identifiers |
| `CriteriaToMysqlConverter` | `%s` | `list[object]` | renders identifiers as provided |
| `CriteriaToMariadbConverter` | `%s` | `list[object]` | inherits MySQL behavior |
| `CriteriaToSqliteConverter` | `:parameter_0` | `dict[str, object]` | quotes table and column identifiers |

```python
from criteria_pattern import Criteria, Filter, Operator
from criteria_pattern.converters import CriteriaToPostgresqlConverter


criteria = Criteria(filters=[Filter(field='name', operator=Operator.CONTAINS, value='Doe')])
query, parameters = CriteriaToPostgresqlConverter.convert(
    criteria=criteria,
    table='users',
    valid_columns=['name'],
    valid_operators=[Operator.CONTAINS],
)

print(query)
print(parameters)
# >>> SELECT * FROM "users" WHERE "name" LIKE '%%' || %(parameter_0)s || '%%';
# >>> {'parameter_0': 'Doe'}
```

Common SQL converter arguments:

| Argument | Purpose |
| --- | --- |
| `criteria` | Criteria to render |
| `table` | Table name to select from |
| `columns` | Columns to select, defaults to `['*']` |
| `columns_mapping` | Maps criteria field names to SQL column names or JSON targets |
| `valid_tables` | Allowed table names when table validation is enabled |
| `valid_columns` | Allowed column and criteria field names when column/criteria validation is enabled |
| `valid_operators` | Allowed filter operators |
| `valid_directions` | Allowed order directions |
| `max_page_size` | Upper bound for page size when pagination bounds validation is enabled |
| `max_page_number` | Upper bound for page number when pagination bounds validation is enabled |

Validation flags are enabled by default. Pass explicit `valid_*` allowlists for user-facing inputs:

```python
query, parameters = CriteriaToPostgresqlConverter.convert(
    criteria=criteria,
    table='users',
    check_table_injection=True,
    check_column_injection=True,
    check_criteria_injection=True,
    check_operator_injection=True,
    check_direction_injection=True,
    check_pagination_bounds=True,
    valid_tables=['users'],
    valid_columns=['id', 'name', 'created_datetime'],
    valid_operators=[Operator.CONTAINS],
    max_page_size=100,
    max_page_number=1000,
)
```

See the [Security Guide](../security/README.md) for the recommended production flow.

## BodyToCriteriaConverter

Use `BodyToCriteriaConverter` for decoded dictionaries, usually from JSON request bodies.

Accepted top-level keys:

- `filters`
- `where`
- `orders`
- `page_size`
- `page_number`

```python
from criteria_pattern import Direction, Operator
from criteria_pattern.converters import BodyToCriteriaConverter


criteria = BodyToCriteriaConverter.convert(
    body={
        'filters': [
            {'field': 'full_name', 'operator': 'contains', 'value': 'Doe'},
            {'field': 'status', 'operator': 'IN', 'value': ['ACTIVE', 'PENDING']},
        ],
        'orders': [{'field': 'created_datetime', 'direction': 'DESC'}],
        'page_size': 20,
        'page_number': 1,
    },
    fields_mapping={'full_name': 'name'},
    valid_fields=['name', 'status', 'created_datetime'],
    valid_operators=[Operator.CONTAINS, Operator.IN],
    valid_directions=[Direction.DESC],
)
```

For nested conditions, use `where` instead of `filters`:

```python
criteria = BodyToCriteriaConverter.convert(
    body={
        'where': {
            'and': [
                {'field': 'status', 'operator': 'EQUAL', 'value': 'ACTIVE'},
                {'or': [
                    {'field': 'role', 'operator': 'EQUAL', 'value': 'ADMIN'},
                    {'field': 'role', 'operator': 'EQUAL', 'value': 'OWNER'},
                ]},
            ],
        },
        'page_size': 20,
    },
    valid_fields=['status', 'role'],
    valid_operators=[Operator.EQUAL],
)
```

Each `where` expression is a filter, an `and` or `or` group containing at least two expressions, or a `not` group containing one expression (for example, `{'not': {'field': 'status', 'operator': 'EQUAL', 'value': 'DELETED'}}`). Groups can be nested. `filters` and `where` cannot be supplied together. Orders and pagination still apply to the whole expression. Field and operator mappings and allowlists apply to every nested filter, and `max_filters` counts all filters. `max_in_values` limits each `IN`, `NOT_IN`, `OVERLAPS`, and `NOT_OVERLAPS` list; `BETWEEN` and `NOT_BETWEEN` require exactly two values. `max_criteria_depth` limits request nesting and the resulting criteria tree; it defaults to 32. The SQL converters also enforce their own criteria depth limit, which defaults to 32.

Body operator aliases are intentionally forgiving. Examples include:

| Body operator | Parsed operator |
| --- | --- |
| `EQUAL`, `EQ` | `Operator.EQUAL` |
| `NOT_EQUAL`, `NE` | `Operator.NOT_EQUAL` |
| `GREATER`, `GREATER_THAN`, `GT` | `Operator.GREATER` |
| `GREATER_OR_EQUAL`, `GTE`, `GE` | `Operator.GREATER_OR_EQUAL` |
| `LESS`, `LESS_THAN`, `LT` | `Operator.LESS` |
| `LESS_OR_EQUAL`, `LTE`, `LE` | `Operator.LESS_OR_EQUAL` |
| `CONTAINS`, `STARTS_WITH`, `ENDS_WITH` | Matching string operators |
| `BETWEEN`, `NOT_BETWEEN` | Range operators |
| `IN`, `NOT_IN` | List operators |
| `IS_NULL`, `IS_NOT_NULL` | Null operators |

You can add or override aliases:

```python
from criteria_pattern import Operator
from criteria_pattern.converters import BodyToCriteriaConverter


criteria = BodyToCriteriaConverter.convert(
    body={'filters': [{'field': 'created_datetime', 'operator': 'after', 'value': '2026-05-18'}]},
    operator_mapping={'after': Operator.GREATER},
    valid_fields=['created_datetime'],
    valid_operators=[Operator.GREATER],
)
```

## UrlToCriteriaConverter

Use `UrlToCriteriaConverter` for explicit bracketed query parameters.

```python
from criteria_pattern import Direction, Operator
from criteria_pattern.converters import UrlToCriteriaConverter


url = (
    'https://api.example.com/users?'
    'filters[0][field]=name&filters[0][operator]=CONTAINS&filters[0][value]=Doe&'
    'orders[0][field]=created_datetime&orders[0][direction]=DESC&'
    'page_size=20&page_number=1'
)

criteria = UrlToCriteriaConverter.convert(
    url=url,
    valid_fields=['name', 'created_datetime'],
    valid_operators=[Operator.CONTAINS],
    valid_directions=[Direction.DESC],
)
```

Supported parameter groups:

- `filters[index][field]`
- `filters[index][operator]`
- `filters[index][value]`
- `orders[index][field]`
- `orders[index][direction]`
- `page_size`
- `page_number`

Values are converted to Python primitives where possible: booleans, `null` / `none`, integers and floats.

For bracketed URL filters, set `allow_ignore_case=True` and send `filters[0][ignore_case]=true`. Use `ignore_case_fields` to limit the flag to mapped text fields. Values remain literal text when the flag is true, including numeric-looking strings.

## SimpleUrlToCriteriaConverter

Use `SimpleUrlToCriteriaConverter` for compact public query formats where each non-pagination parameter becomes one filter. It accepts a full URL or a bare query string.

```python
from criteria_pattern import Operator
from criteria_pattern.converters import SimpleUrlToCriteriaConverter


criteria = SimpleUrlToCriteriaConverter.convert(
    url='name=Doe&age_gte=18&page_size=20&page_number=1',
    valid_fields=['name', 'age'],
    valid_operators=[Operator.EQUAL, Operator.GREATER_OR_EQUAL],
)
```

Common suffixes:

| Suffix | Operator |
| --- | --- |
| no suffix, `_eq` | `Operator.EQUAL` |
| `_ne` | `Operator.NOT_EQUAL` |
| `_gt`, `_ge`, `_gte`, `_lt`, `_le`, `_lte` | Comparison operators |
| `_like`, `_not_like` | Pattern operators |
| `_contains`, `_not_contains` | Contains operators |
| `_starts_with`, `_not_starts_with` | Prefix operators |
| `_ends_with`, `_not_ends_with` | Suffix operators |
| `_between`, `_not_between` | Range operators |
| `_in`, `_not_in` | List operators |
| `_is_null`, `_is_not_null` | Null operators |

List and range operators can use comma-separated values or repeated query parameters:

```python
from criteria_pattern import Operator
from criteria_pattern.converters import SimpleUrlToCriteriaConverter

criteria = SimpleUrlToCriteriaConverter.convert(
    url='status_in=ACTIVE,PENDING&price_between=10,100',
    valid_fields=['status', 'price'],
    valid_operators=[Operator.IN, Operator.BETWEEN],
)
```

`SimpleUrlToCriteriaConverter` does not parse orders. Use `UrlToCriteriaConverter` or `BodyToCriteriaConverter` when the client needs to choose ordering.

## Field Mapping

Request converters use `fields_mapping` to translate public field names into internal names before criteria validation:

```python
criteria = BodyToCriteriaConverter.convert(
    body={'filters': [{'field': 'full_name', 'operator': 'contains', 'value': 'Doe'}]},
    fields_mapping={'full_name': 'name'},
    check_field_injection=True,
    valid_fields=['name'],
)
```

SQL converters use `columns_mapping` to resolve criteria fields to SQL column names or JSON targets.

```python
from criteria_pattern import Direction, Operator
from criteria_pattern.converters import CriteriaToPostgresqlConverter

query, parameters = CriteriaToPostgresqlConverter.convert(
    criteria=criteria,
    table='users',
    columns_mapping={'name': 'user_name'},
    valid_columns=['user_name'],
    valid_operators=[Operator.CONTAINS],
    valid_directions=[Direction.DESC],
)
```

For user-facing APIs, prefer mapping in the request converter so the final criteria contains internal field names before SQL conversion.

## Case-insensitive text matching

Set `ignore_case=True` on a `Filter` to compare literal text without regard to case. For decoded JSON requests, pass `allow_ignore_case=True` to `BodyToCriteriaConverter.convert` and set `"ignore_case": true` in the filter object. The option works on both flat `filters` and nested `where` leaves. Endpoints retain their field and operator allowlists.

```python
from criteria_pattern import Operator
from criteria_pattern.converters import BodyToCriteriaConverter

criteria = BodyToCriteriaConverter.convert(
    body={'where': {'field': 'hostname', 'operator': 'CONTAINS', 'value': 'macbook', 'ignore_case': True}},
    allow_ignore_case=True,
    valid_fields=['hostname'],
    valid_operators=[Operator.CONTAINS],
)
```

All four SQL converters bind the search term as a parameter. Substring, prefix, and suffix searches treat `%`, `_`, and backslash as literal characters. Use ordinary text columns or `JsonField` mappings to JSON strings for scalar comparisons. A missing key, JSON null, and a non-string value produce SQL `NULL` for mapped JSON strings, including in negated filters.

| SQL dialect | Case and accents |
| --- | --- |
| PostgreSQL | Lowercases text with the `C` collation for ASCII matching and literal accent comparison. |
| SQLite | Uses built-in `LOWER()` for ASCII matching and compares the resulting text literally. |
| MySQL and MariaDB | Lowercase UTF-8 text with `utf8mb4_bin` and use binary comparison. Additional Unicode case pairs follow the engine's lowercase mapping. |

ASCII case matching is portable. For example, `CAFE` matches `cafe`, and `café` is distinct from `cafe`. Case-insensitive overlap compares string elements of PostgreSQL text arrays or MySQL, MariaDB, and SQLite JSON arrays. Use an ordinary SQL column for the array. SQL `NULL` produces an unknown result for both overlap operators.

## Comparing columns on the same row

Use `FieldReference(field=...)` to read another column on the same row. Fields used in these comparisons must resolve to SQL columns. This example finds tasks whose completion time is later than their own deadline.

```python
from criteria_pattern import Criteria, FieldReference, Filter, Operator
from criteria_pattern.converters import CriteriaToPostgresqlConverter

criteria = Criteria(filters=[
    Filter(field='completed', operator=Operator.GREATER, value=FieldReference(field='deadline')),
])
query, parameters = CriteriaToPostgresqlConverter.convert(
    criteria=criteria,
    table='tasks',
    columns_mapping={'completed': 'completed_datetime', 'deadline': 'due_datetime'},
    valid_columns=['completed_datetime', 'due_datetime'],
    valid_operators=[Operator.GREATER],
)
# SELECT * FROM "tasks" WHERE "completed_datetime" > "due_datetime";
# parameters == {}
```

For decoded JSON bodies, set `allow_field_references=True` in `BodyToCriteriaConverter.convert` to accept an exact single-key object such as `{"field": "deadlineDatetime"}` as an operand in `filters` or a `where` leaf. For example, a range can have `"value": [{"field": "minimum"}, 100]`. The option defaults to `False`. The request mapping and allowlist apply to each referenced field. Literal values are bound as parameters.

If the referenced field name is invalid, the error gives the request path and field-name rules. For a reference in a list or range, the path includes its operand index.

## Filtering and sorting JSON text

Add `JsonField` entries to `columns_mapping` to expose JSON keys as filter fields. Use the same mapping with the
PostgreSQL, SQLite, MySQL, and MariaDB converters.

```python
from criteria_pattern import Criteria, Direction, Filter, JsonField, Operator, Order
from criteria_pattern.converters import CriteriaToPostgresqlConverter

event_columns = {
    'provider': JsonField(column='metadata', key='provider'),
    'browser': JsonField(column='metadata', key='browser'),
    'source': 'channel',
}

query, parameters = CriteriaToPostgresqlConverter.convert(
    criteria=Criteria(
        filters=[Filter(field='provider', operator=Operator.EQUAL, value='openai')],
        orders=[Order(field='provider', direction=Direction.ASC)],
    ),
    table='events',
    columns_mapping=event_columns,
    valid_columns=['metadata', 'channel'],
    valid_operators=[Operator.EQUAL],
    valid_directions=[Direction.ASC],
)
```

Include the backing database column in `valid_columns`. For a request converter that checks fields, include the exposed field name in its `valid_fields`. All four SQL converters support ordering by `JsonField` entries, as shown above.

Each key names one top-level member. For example, `provider.name` refers to a key containing a dot. The converter binds the key or its encoded path and the comparison values as driver parameters. PostgreSQL supports columns of type `json` and `jsonb`. Use strings with `EQUAL` and `NOT_EQUAL`, or non-empty lists or tuples of strings with `IN` and `NOT_IN`. A missing key, JSON null, or a non-string value yields SQL `NULL` for the comparison or sort expression. The database applies its usual collation and null ordering to the extracted text.
