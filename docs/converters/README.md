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
| `CriteriaToPostgresqlConverter` | `%(parameter_0)s` | `dict[str, object]` | quotes table and column identifiers with double quotes |
| `CriteriaToMysqlConverter` | `%s` | `list[object]` | quotes table and column identifiers with backticks |
| `CriteriaToMariadbConverter` | `%s` | `list[object]` | inherits MySQL behavior |
| `CriteriaToSqliteConverter` | `:parameter_0` | `dict[str, object]` | quotes table and column identifiers |

`OVERLAPS` and `NOT_OVERLAPS` render with `JSON_OVERLAPS` on MySQL and MariaDB, and the case-insensitive variant also uses `JSON_TABLE`. They require MySQL 8.0.17 or later and MariaDB 10.9 or later. PostgreSQL uses native arrays and SQLite needs the JSON1 functions, which are built in since SQLite 3.38.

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
# >>> SELECT * FROM "users" WHERE "name" LIKE '%%' || %(parameter_0)s || '%%' ESCAPE '\';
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
| `valid_columns` | Allowed SQL column names for selected columns, filters and orders, after `columns_mapping` |
| `valid_operators` | Allowed filter operators |
| `valid_directions` | Allowed order directions |
| `max_page_size` | Upper bound for page size when pagination bounds validation is enabled |
| `max_page_number` | Upper bound for page number when pagination bounds validation is enabled |
| `max_criteria_depth` | Maximum nesting of composed criteria, defaults to 32 |
| `max_in_values` | Maximum values in each membership or overlap list, defaults to 100 |
| `max_operator_allowlist` | Maximum length of `valid_operators`, defaults to `len(Operator)` |
| `field_rules` | Operators allowed for each field, see [per-field filter rules](#per-field-filter-rules) |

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

Body operator aliases are intentionally forgiving. `UrlToCriteriaConverter` accepts the same aliases in `filters[n][operator]`. Examples include:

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
| `OVERLAPS`, `NOT_OVERLAPS` | Array overlap operators |
| `IS_NULL`, `IS_NOT_NULL` | Null operators |

You can add or override aliases. `UrlToCriteriaConverter.convert` takes the same `operator_mapping` argument:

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
- `where[...]` for nested expressions

Unknown keys in a `filters[index]` or `orders[index]` entry, and malformed `filters[...]` or `orders[...]` parameter names, raise `IntegrityError` instead of being ignored. Parameters with other names are still ignored.

Values are converted to Python primitives where possible: booleans, `null` / `none`, integers and floats.

For nested `and`, `or`, and `not` conditions, use bracketed `where` parameters instead of `filters`. The tree has the same shape as the body converter's `where`: each `[...]` goes one level deeper, `and` and `or` hold at least two numbered expressions, and `not` holds one. Each group acts as a pair of parentheses, so no operator precedence rules apply. This URL means `role = ADMIN OR NOT (status = disabled)`:

```text
?where[or][0][field]=role&where[or][0][operator]=EQUAL&where[or][0][value]=ADMIN
&where[or][1][not][field]=status&where[or][1][not][operator]=EQUAL&where[or][1][not][value]=disabled
```

Each leaf accepts the same keys as a `filters[index]` entry (`field`, `operator`, `value`, `value_field`, `ignore_case`), and the same mappings, allowlists, and field rules apply. Numbers can have gaps; children are read in index order and errors report the index written in the URL, such as `where[or][5]`. `filters` and `where` cannot be combined; orders and pagination apply to the whole expression. Malformed `where` parameters and unknown leaf keys raise `IntegrityError` instead of being ignored. `max_filters` counts every leaf and `max_criteria_depth` (default 32) limits nesting. Deep trees make long URLs, and many servers cap URLs at around 8 KB, so prefer `BodyToCriteriaConverter` for large expressions.

For bracketed URL filters, set `allow_ignore_case=True` and send `filters[0][ignore_case]=true`. Use `ignore_case_fields` to limit the flag to mapped text fields. Values remain literal text when the flag is true, including numeric-looking strings.

## SimpleUrlToCriteriaConverter

Use `SimpleUrlToCriteriaConverter` for compact public query formats where each parameter other than the reserved `page_size`, `page_number`, `ignore_case`, and `order_by` becomes one filter. It accepts a full URL or a bare query string.

```python
from criteria_pattern import Operator
from criteria_pattern.converters import SimpleUrlToCriteriaConverter


criteria = SimpleUrlToCriteriaConverter.convert(
    url='name=Doe&age_gte=18&page_size=20&page_number=1',
    valid_fields=['name', 'age'],
    valid_operators=[Operator.EQUAL, Operator.GREATER_OR_EQUAL],
)
```

Suffixes:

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
| `_overlaps`, `_not_overlaps` | Array overlap operators |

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

Examples of parsed parameters:

| URL parameter | Parsed filter |
| --- | --- |
| `name=Doe` | `Filter(field='name', operator=Operator.EQUAL, value='Doe')` |
| `name_eq=Doe` | `Filter(field='name', operator=Operator.EQUAL, value='Doe')` |
| `status_ne=DELETED` | `Filter(field='status', operator=Operator.NOT_EQUAL, value='DELETED')` |
| `price_gt=10` | `Filter(field='price', operator=Operator.GREATER, value=10)` |
| `price_gte=10` | `Filter(field='price', operator=Operator.GREATER_OR_EQUAL, value=10)` |
| `price_lt=100` | `Filter(field='price', operator=Operator.LESS, value=100)` |
| `price_lte=100` | `Filter(field='price', operator=Operator.LESS_OR_EQUAL, value=100)` |
| `email_contains=gmail.com` | `Filter(field='email', operator=Operator.CONTAINS, value='gmail.com')` |
| `name_starts_with=Ad` | `Filter(field='name', operator=Operator.STARTS_WITH, value='Ad')` |
| `email_ends_with=.com` | `Filter(field='email', operator=Operator.ENDS_WITH, value='.com')` |
| `price_between=10,100` | `Filter(field='price', operator=Operator.BETWEEN, value=[10, 100])` |
| `age_not_between=18&age_not_between=30` | `Filter(field='age', operator=Operator.NOT_BETWEEN, value=[18, 30])` |
| `status_in=ACTIVE&status_in=PENDING` | `Filter(field='status', operator=Operator.IN, value=['ACTIVE', 'PENDING'])` |
| `status_not_in=DELETED` | `Filter(field='status', operator=Operator.NOT_IN, value=['DELETED'])` |
| `regions_overlaps=spain,andorra` | `Filter(field='regions', operator=Operator.OVERLAPS, value=['spain', 'andorra'])` |
| `regions_not_overlaps=spain,andorra` | `Filter(field='regions', operator=Operator.NOT_OVERLAPS, value=['spain', 'andorra'])` |
| `deleted_datetime_is_null=true` | `Filter(field='deleted_datetime', operator=Operator.IS_NULL, value=None)` |
| `deleted_datetime_is_not_null=true` | `Filter(field='deleted_datetime', operator=Operator.IS_NOT_NULL, value=None)` |

You can map public field names to internal field names:

```python
criteria = SimpleUrlToCriteriaConverter.convert(
    url='https://api.example.com/users?full_name_contains=Doe',
    fields_mapping={'full_name': 'name'},
    valid_fields=['name'],
    valid_operators=[Operator.CONTAINS],
)

print(criteria.filters[0].field, criteria.filters[0].operator, criteria.filters[0].value)
# >>> name CONTAINS Doe
```

You can also extend or override URL suffixes:

```python
criteria = SimpleUrlToCriteriaConverter.convert(
    url='https://api.example.com/users?created_datetime_after=2026-05-18',
    suffix_operator_mapping={'after': Operator.GREATER},
    valid_fields=['created_datetime'],
    valid_operators=[Operator.GREATER],
)

print(criteria.filters[0].field, criteria.filters[0].operator, criteria.filters[0].value)
# >>> created_datetime GREATER 2026-05-18
```

With `allow_ignore_case=True`, the reserved `ignore_case` parameter lists fields whose filters compare text without regard to case, for example `name_contains=macbook&ignore_case=name`. Use a comma-separated list or repeat the parameter. Values of those filters stay literal text. `ignore_case_fields` limits which mapped fields may be listed, and every listed field must have a filter in the URL. Because `ignore_case` is reserved, it cannot be used as a field name.

With `allow_field_references=True`, a parameter ending in `_field` compares with another field on the same row: `updated_at_gt_field=created_at` means `updated_at > created_at`. Range and list operators take comma-separated field names, such as `price_between_field=min_price,max_price`. To mix literals and references, number each operand position: `price_between[0]=5&price_between_field[1]=max_price` means `price BETWEEN 5 AND max_price`. Each position is set once and positions run from 0 without gaps; numbered positions cannot be combined with the comma-separated form of the same filter. Field mappings and `valid_fields` apply to every referenced field. While the option is enabled, the `_field` suffix is reserved; without it, `name_field` stays an ordinary field name.

The reserved `order_by` parameter chooses sorting: list fields in priority order and prefix a field with `-` for descending order, for example `order_by=-created_at,name`. Use a comma-separated list or repeat the parameter. Fields are mapped with `fields_mapping` and checked against `valid_fields`; directions are checked against `valid_directions` when `check_direction_injection` is enabled, and `max_orders` limits the number of sort fields. Because `order_by` is reserved, it cannot be used as a field name.

## Field Mapping

Request converters use `fields_mapping` to translate public field names into internal names before criteria validation:

```python
criteria = BodyToCriteriaConverter.convert(
    body={'filters': [{'field': 'full_name', 'operator': 'contains', 'value': 'Doe'}]},
    fields_mapping={'full_name': 'name'},
    valid_fields=['name'],
    valid_operators=[Operator.CONTAINS],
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

## Per-field filter rules

`valid_fields` and `valid_operators` are checked separately, so allowing `identifier`, `hostname`, and `CONTAINS` also allows `identifier CONTAINS 'abc'`. Pass `field_rules` to `BodyToCriteriaConverter`, `UrlToCriteriaConverter`, or `SimpleUrlToCriteriaConverter` to define, for each field, which operators it accepts and how its values are parsed. Rules are opt-in; without `field_rules` the converters behave as before.

A `FilterFieldRule` has:

- `operators`: the operators accepted for the field.
- `parse_value` (optional): a callable that converts one raw value, such as `UUID`, `int`, or `str`. It should raise `ValueError` or `TypeError` for invalid input. A `value_object_pattern` value object class also works here: it is called with `value=` and the filter receives the value object's `.value`, so SQL drivers still bind plain values.

```python
from uuid import UUID

from value_object_pattern import process, validation
from value_object_pattern.usables import StringValueObject

from criteria_pattern import Operator
from criteria_pattern.converters import FilterFieldRule, SimpleUrlToCriteriaConverter


class CountryCode(StringValueObject):
    @process(order=0)
    def _uppercase(self, value: str) -> str:
        return value.upper()

    @validation(order=0)
    def _two_letters(self, value: str) -> None:
        if len(value) != 2 or not value.isalpha():
            raise ValueError(f'CountryCode value <<<{value}>>> must be two letters.')


field_rules = {
    'identifier': FilterFieldRule(operators={Operator.EQUAL, Operator.IN}, parse_value=UUID),
    'postal_code': FilterFieldRule(operators={Operator.EQUAL}, parse_value=str),
    'country': FilterFieldRule(operators={Operator.EQUAL, Operator.IN}, parse_value=CountryCode),
}

criteria = SimpleUrlToCriteriaConverter.convert(
    url='postal_code=00123&country_in=es,fr',
    valid_fields=['identifier', 'postal_code', 'country'],
    valid_operators=[Operator.EQUAL, Operator.IN],
    field_rules=field_rules,
)
for filter in criteria.filters:
    print(filter.field, filter.operator, repr(filter.value))
# >>> postal_code EQUAL '00123'
# >>> country IN ['ES', 'FR']
```

How rules are applied:

- Rules are keyed by the mapped field name, so `fields_mapping` is applied before the lookup.
- When `field_rules` is set, every filter field needs a rule. The endpoint-wide `valid_*` allowlists still apply as well.
- URL converters pass the raw query string to a rule that has `parse_value` instead of inferring a type, so `00123` stays `'00123'`. A rule with only `operators` keeps the normal type inference.
- `IN`, `NOT_IN`, `BETWEEN`, `NOT_BETWEEN`, `OVERLAPS`, and `NOT_OVERLAPS` values are parsed element by element after their usual shape checks.
- `IS_NULL` and `IS_NOT_NULL` never call the parser. Field references in `BodyToCriteriaConverter` and `UrlToCriteriaConverter` are left unchanged.
- A missing rule, an operator the rule does not list, or a value that `parse_value` rejects raises `IntegrityError` with the field name.
- A value object in `parse_value` is built with the converter name as `title` and the field as `parameter`, so its messages read `BodyToCriteriaConverter country <<<34>>> must be a string. ...` instead of exposing the value object class name. `value_object_pattern` rewrites the class name and the word `value` in any validation message, including your own, so `CountryCode value <<<e1>>> must be two letters.` becomes `UrlToCriteriaConverter country <<<e1>>> must be two letters.`

### Field rules in SQL converters

`CriteriaToPostgresqlConverter`, `CriteriaToMysqlConverter`, `CriteriaToMariadbConverter`, and `CriteriaToSqliteConverter` also accept `field_rules`. This is useful when criteria are built in code instead of by a request converter, or as a second check. SQL converters only enforce `operators`: a criteria already holds typed values, so `parse_value` is ignored. Rules are keyed by criteria field name, before `columns_mapping`, so the same mapping can be passed to both layers:

```python
from uuid import UUID

from criteria_pattern import Operator
from criteria_pattern.converters import CriteriaToPostgresqlConverter, FilterFieldRule, SimpleUrlToCriteriaConverter

field_rules = {
    'identifier': FilterFieldRule(operators={Operator.EQUAL, Operator.IN}, parse_value=UUID),
    'postal_code': FilterFieldRule(operators={Operator.EQUAL}, parse_value=str),
}
criteria = SimpleUrlToCriteriaConverter.convert(
    url='postal_code=00123',
    valid_fields=['identifier', 'postal_code'],
    valid_operators=[Operator.EQUAL, Operator.IN],
    field_rules=field_rules,
)
query, parameters = CriteriaToPostgresqlConverter.convert(
    criteria=criteria,
    table='address',
    columns_mapping={'postal_code': 'zip'},
    valid_columns=['identifier', 'zip'],
    valid_operators=[Operator.EQUAL, Operator.IN],
    field_rules=field_rules,
)
print(query)
print(parameters)
# >>> SELECT * FROM "address" WHERE "zip" = %(parameter_0)s;
# >>> {'parameter_0': '00123'}
```

The SQL converters check every filter in the criteria tree, including composed `AND`, `OR`, and `NOT` criteria. A missing rule or an operator the rule does not list raises `IntegrityError` with the field name. `valid_columns` and `valid_operators` still apply.

## Case-insensitive text matching

Set `ignore_case=True` on a `Filter` to compare literal text without regard to case. For decoded JSON requests, pass `allow_ignore_case=True` to `BodyToCriteriaConverter.convert` and set `"ignore_case": true` in the filter object. The option works on both flat `filters` and nested `where` leaves. Pass `ignore_case_fields` to limit `"ignore_case": true` to specific mapped text fields; other fields are rejected with `IntegrityError`. Endpoints retain their field and operator allowlists.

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

For bracketed URLs, set `allow_field_references=True` in `UrlToCriteriaConverter.convert` and send `filters[n][value_field]` instead of `filters[n][value]`, for example `filters[0][field]=completed&filters[0][operator]=GREATER&filters[0][value_field]=deadline`. Range and membership operators take comma-separated field names, such as `value_field=minimum,maximum`. To mix literals and references in a range or list, number each operand position instead: `filters[0][value][0]=5&filters[0][value_field][1]=maximum` means `BETWEEN 5 AND maximum`, the same as `[5, {"field": "maximum"}]` in a body. Each position is set once, in either `value[i]` or `value_field[i]`, and positions run from 0 without gaps. Numbered positions also work in `where` leaves and with literals only; they cannot be combined with the comma-separated `value` or `value_field` form in the same filter. The URL field mapping and `valid_fields` apply to each referenced field.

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
