# Converters

Converters live under `criteria_pattern.converters`:

```python
from criteria_pattern.converters import (
    BodyToCriteriaConverter,
    CriteriaToMariadbConverter,
    CriteriaToMysqlConverter,
    CriteriaToPostgresqlConverter,
    CriteriaToSqliteConverter,
    FilterFieldRule,
    SimpleUrlToCriteriaConverter,
    UrlToCriteriaConverter,
)
```

## SQL Converters

All SQL converters produce `SELECT` statements and preserve `AND`, `OR`, and `NOT` criteria composition.

| Converter | Placeholder style | Parameters | Identifier quoting |
| --- | --- | --- | --- |
| `CriteriaToPostgresqlConverter` | `%(parameter_0)s` | `dict[str, Any]` | double quotes for table/column identifiers |
| `CriteriaToMysqlConverter` | `%s` | `list[Any]` | backticks for table/column identifiers |
| `CriteriaToMariadbConverter` | `%s` | `list[Any]` | inherits MySQL behavior |
| `CriteriaToSqliteConverter` | `:parameter_0` | `dict[str, Any]` | double quotes for table/column identifiers |

SQL converter signature shape:

```python
query, parameters = CriteriaToPostgresqlConverter.convert(
    criteria=criteria,
    table='users',
    columns=None,
    columns_mapping=None,
    check_table_injection=True,
    check_column_injection=True,
    check_criteria_injection=True,
    check_operator_injection=True,
    check_direction_injection=True,
    check_pagination_bounds=True,
    valid_tables=None,
    valid_columns=None,
    valid_operators=None,
    valid_directions=None,
    max_page_size=1000,
    max_page_number=10000,
    max_criteria_depth=32,
    max_in_values=100,
    max_operator_allowlist=len(Operator),
    field_rules=None,
)
```

`columns` defaults to `['*']`. `'*'` skips selected-column allowlist validation, but criteria fields and order fields still need `valid_columns` when criteria validation is enabled.

`columns_mapping` maps criteria field names to SQL column names or `JsonField` targets. Include the resolved SQL column
names in `valid_columns`, including backing columns for JSON filters.

### SQL Example

```python
from criteria_pattern import Criteria, Direction, Filter, Operator, Order
from criteria_pattern.converters import CriteriaToPostgresqlConverter

criteria = Criteria(
    filters=[Filter(field='name', operator=Operator.CONTAINS, value='Doe')],
    orders=[Order(field='created_datetime', direction=Direction.DESC)],
    page_size=20,
    page_number=1,
)

query, parameters = CriteriaToPostgresqlConverter.convert(
    criteria=criteria,
    table='users',
    columns=['id', 'name', 'created_datetime'],
    valid_tables=['users'],
    valid_columns=['id', 'name', 'created_datetime'],
    valid_operators=[Operator.CONTAINS],
    valid_directions=[Direction.DESC],
    max_page_size=100,
    max_page_number=1000,
)
```

### Comparing two columns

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
```

Both mapped targets must be SQL columns. The condition is `"completed_datetime" > "due_datetime"` and uses zero bind parameters. Use references as entire values for scalar and text comparisons, and as array-column operands for `OVERLAPS` and `NOT_OVERLAPS`. Text operators treat wildcard characters in the column value literally. Both bounds of `BETWEEN` and the items of `IN` may be references or literals. A single `IN` reference behaves as a one-item list. Negative variants take the same operands. The null operators only use the filter's `field`.

Each SQL converter resolves reference operands to quoted columns in its regular filter path. Only literal operands consume bind parameters. In a mixed range or membership list, those literals are bound in operand order.

For a decoded body, opt in with `allow_field_references=True` and use an exact `{'field': 'deadline'}` operand in `filters` or a `where` leaf. A range can use `{'value': [{'field': 'minimum'}, 100]}`. The default treats the reference shape as a literal dictionary. Plain strings are always literals.

For bracketed URLs, set `allow_field_references=True` in `UrlToCriteriaConverter.convert` and send `filters[n][value_field]` instead of `filters[n][value]`, for example `filters[0][field]=completed&filters[0][operator]=GREATER&filters[0][value_field]=deadline`. Range and membership operators take comma-separated field names, such as `value_field=minimum,maximum`. To mix literals and references in a range or list, number each operand position instead: `filters[0][value][0]=5&filters[0][value_field][1]=maximum` means `BETWEEN 5 AND maximum`, the same as `[5, {"field": "maximum"}]` in a body. Each position is set once, in either `value[i]` or `value_field[i]`, and positions run from 0 without gaps. Numbered positions also work in `where` leaves and with literals only; they cannot be combined with the comma-separated `value` or `value_field` form in the same filter.

An invalid reference name raises `IntegrityError` with the request path and field-name rules. For list and range operands, the path includes the operand index.

### Case-insensitive text matching

Set `ignore_case=True` on the Python filter. For JSON leaves, enable `allow_ignore_case=True` on the body converter and send `"ignore_case": true` in a `filters` entry or `where` leaf. Pass `ignore_case_fields` to restrict the flag to mapped text fields on the body, bracketed URL, or simple URL converter. The simple URL converter uses a reserved `ignore_case=name,email` parameter instead of a per-filter flag. Continue allowlisting the field and the operator. Use regular text columns or `JsonField` mappings to JSON strings for scalar comparisons, and ordinary array columns for overlap. ASCII case matching is portable. PostgreSQL uses the `C` collation, SQLite uses its built-in lowercase function, and MySQL and MariaDB lowercase with `utf8mb4_bin` before binary comparison.

### Filtering and sorting JSON text

Use the same filter and repository-owned mapping with PostgreSQL, SQLite, MySQL, and MariaDB.

```python
from criteria_pattern import Criteria, Direction, Filter, JsonField, Operator, Order
from criteria_pattern.converters import CriteriaToPostgresqlConverter

query, parameters = CriteriaToPostgresqlConverter.convert(
    criteria=Criteria(
        filters=[Filter(field='provider', operator=Operator.EQUAL, value='openai')],
        orders=[Order(field='provider', direction=Direction.ASC)],
    ),
    table='events',
    columns_mapping={'provider': JsonField(column='metadata', key='provider')},
    valid_columns=['metadata'],
    valid_operators=[Operator.EQUAL],
    valid_directions=[Direction.ASC],
)
```

Allowlist the backing SQL column. The request converter's field allowlist uses the exposed field name. All four SQL converters support ordering by `JsonField` entries. Each key names a top-level member, so `provider.name` refers to the literal key containing a dot. Use strings with `EQUAL` and `NOT_EQUAL`, or non-empty lists or tuples of strings with `IN` and `NOT_IN`. `OVERLAPS` and `NOT_OVERLAPS` on a `JsonField` raise `IntegrityError`; use an ordinary array column. A missing key, JSON null, or non-string JSON value yields SQL `NULL` in comparisons and sort expressions. Each database uses its usual collation and null ordering. The key or its encoded path and all comparison values stay in driver parameters.

## BodyToCriteriaConverter

Use `BodyToCriteriaConverter` for decoded mappings, usually JSON request bodies.

Accepted top-level keys:

- `filters`
- `where`
- `orders`
- `page_size`
- `page_number`

Signature shape:

```python
criteria = BodyToCriteriaConverter.convert(
    body=body,
    fields_mapping=None,
    operator_mapping=None,
    allow_field_references=False,
    allow_ignore_case=False,
    ignore_case_fields=None,
    field_rules=None,
    check_field_injection=True,
    check_operator_injection=True,
    check_direction_injection=True,
    check_pagination_bounds=True,
    valid_fields=None,
    valid_operators=None,
    valid_directions=None,
    max_page_size=1000,
    max_page_number=10000,
    max_filters=100,
    max_orders=100,
    max_in_values=100,
    max_operator_allowlist=len(Operator),
    max_criteria_depth=32,
)
```

Example body:

```python
body = {
    'filters': [
        {'field': 'full_name', 'operator': 'contains', 'value': 'Doe'},
        {'field': 'status', 'operator': 'IN', 'value': ['ACTIVE', 'PENDING']},
    ],
    'orders': [{'field': 'created_datetime', 'direction': 'DESC'}],
    'page_size': 20,
    'page_number': 1,
}
```

`fields_mapping` is applied before validation, so `valid_fields` should contain mapped internal names, including both operands of an enabled field comparison.

For boolean expressions use `where` instead of `filters`. A leaf uses the same keys as a flat filter. `and` and `or` contain lists of at least two expressions; `not` contains one expression. These can be nested:

```python
body = {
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
}
criteria = BodyToCriteriaConverter.convert(
    body=body,
    valid_fields=['status', 'role'],
    valid_operators=[Operator.EQUAL],
)
```

Supplying `filters` and `where` together is an error. Field/operator mappings and allowlists apply to every leaf; `max_filters` counts all leaves, `max_in_values` limits each `IN`, `NOT_IN`, `OVERLAPS`, and `NOT_OVERLAPS` list, and `max_criteria_depth` bounds both nesting and the generated criteria tree. `BETWEEN` and `NOT_BETWEEN` require exactly two values. Orders and pagination apply to the complete expression. SQL converters enforce their own depth limits separately.

## UrlToCriteriaConverter

Use `UrlToCriteriaConverter` for explicit bracketed URL query parameters:

```text
filters[0][field]=name
filters[0][operator]=CONTAINS
filters[0][value]=Doe
orders[0][field]=created_datetime
orders[0][direction]=DESC
page_size=20
page_number=1
```

Signature shape matches the body converter, with `url` in place of `body`:

```python
criteria = UrlToCriteriaConverter.convert(
    url=url,
    fields_mapping=None,
    operator_mapping=None,
    allow_field_references=False,
    allow_ignore_case=False,
    ignore_case_fields=None,
    field_rules=None,
    check_field_injection=True,
    check_operator_injection=True,
    check_direction_injection=True,
    check_pagination_bounds=True,
    valid_fields=None,
    valid_operators=None,
    valid_directions=None,
    max_page_size=1000,
    max_page_number=10000,
    max_filters=100,
    max_orders=100,
    max_in_values=100,
    max_operator_allowlist=len(Operator),
    max_criteria_depth=32,
)
```

For nested expressions use bracketed `where` parameters instead of `filters`, with the same tree shape as the body `where`: `?where[or][0][field]=role&where[or][0][operator]=EQUAL&where[or][0][value]=ADMIN&where[or][1][not][field]=status&where[or][1][not][operator]=EQUAL&where[or][1][not][value]=disabled` means `role = ADMIN OR NOT (status = disabled)`. `and`/`or` hold at least two numbered children (gaps allowed, read in index order); `not` holds one named child. Groups act as parentheses, so there is no precedence. Leaves take the `filters[n]` keys; unknown leaf keys and malformed `where` parameters raise `IntegrityError`. `filters` and `where` cannot be combined. `max_filters` counts all leaves and `max_criteria_depth` bounds nesting. Prefer the body converter for large trees because of URL length limits.

Set `allow_ignore_case=True` to accept `filters[0][ignore_case]=true`; use `ignore_case_fields` to restrict the flag to mapped text fields. Case-insensitive operands remain strings.

Unknown keys in a `filters[index]` or `orders[index]` entry, and malformed `filters[...]` or `orders[...]` parameter names, raise `IntegrityError` instead of being ignored. Parameters with other names are still ignored.

Values are parsed into Python primitives where possible: booleans, `null`/`none`, integers, and floats. `BETWEEN` and `NOT_BETWEEN` expect exactly two comma-separated values. `IN`, `NOT_IN`, `OVERLAPS` and `NOT_OVERLAPS` expect at least one value.

## SimpleUrlToCriteriaConverter

Use `SimpleUrlToCriteriaConverter` for compact public query formats where each parameter other than the reserved `page_size`, `page_number`, `ignore_case`, and `order_by` becomes a filter. It accepts a full URL or bare query string.

```python
criteria = SimpleUrlToCriteriaConverter.convert(
    url='name=Doe&age_gte=18&page_size=20&page_number=1',
    valid_fields=['name', 'age'],
    valid_operators=[Operator.EQUAL, Operator.GREATER_OR_EQUAL],
)
```

Signature shape:

```python
criteria = SimpleUrlToCriteriaConverter.convert(
    url=url,
    fields_mapping=None,
    suffix_operator_mapping=None,
    allow_field_references=False,
    allow_ignore_case=False,
    ignore_case_fields=None,
    field_rules=None,
    check_field_injection=True,
    check_operator_injection=True,
    check_direction_injection=True,
    check_pagination_bounds=True,
    valid_fields=None,
    valid_operators=None,
    valid_directions=None,
    max_page_size=1000,
    max_page_number=10000,
    max_filters=100,
    max_orders=100,
    max_in_values=100,
    max_operator_allowlist=len(Operator),
)
```

With `allow_ignore_case=True`, the reserved `ignore_case` parameter lists fields whose filters compare text without regard to case, for example `name_contains=macbook&ignore_case=name`. Use a comma-separated list or repeat the parameter. Values of those filters stay literal text. `ignore_case_fields` limits which mapped fields may be listed, and every listed field must have a filter in the URL. Because `ignore_case` is reserved, it cannot be used as a field name.

With `allow_field_references=True`, a parameter ending in `_field` compares with another field on the same row: `updated_at_gt_field=created_at` means `updated_at > created_at`. Range and list operators take comma-separated field names, such as `price_between_field=min_price,max_price`. To mix literals and references, number each operand position: `price_between[0]=5&price_between_field[1]=max_price` means `price BETWEEN 5 AND max_price`. Each position is set once and positions run from 0 without gaps; numbered positions cannot be combined with the comma-separated form of the same filter. Field mappings and `valid_fields` apply to every referenced field. While the option is enabled, the `_field` suffix is reserved; without it, `name_field` stays an ordinary field name.

The reserved `order_by` parameter chooses sorting: list fields in priority order and prefix a field with `-` for descending order, for example `order_by=-created_at,name`. Use a comma-separated list or repeat the parameter. Fields are mapped with `fields_mapping` and checked against `valid_fields`; directions are checked against `valid_directions` when `check_direction_injection` is enabled, and `max_orders` limits the number of sort fields. Because `order_by` is reserved, it cannot be used as a field name.

Repeated parameters and comma-separated values can both produce list/range values:

```text
status_in=ACTIVE,PENDING
category_not_in=deprecated&category_not_in=archived
price_between=10,100
```

## Per-Field Filter Rules

`BodyToCriteriaConverter`, `UrlToCriteriaConverter`, and `SimpleUrlToCriteriaConverter` accept an opt-in `field_rules: Mapping[str, FilterFieldRule]` keyed by mapped field name. Import `FilterFieldRule` from `criteria_pattern.converters`.

```python
from uuid import UUID

from criteria_pattern import Operator
from criteria_pattern.converters import FilterFieldRule, SimpleUrlToCriteriaConverter

criteria = SimpleUrlToCriteriaConverter.convert(
    url='identifier=3fa85f64-5717-4562-b3fc-2c963f66afa6&postal_code=00123',
    valid_fields=['identifier', 'postal_code'],
    valid_operators=[Operator.EQUAL, Operator.IN],
    field_rules={
        'identifier': FilterFieldRule(operators={Operator.EQUAL, Operator.IN}, parse_value=UUID),
        'postal_code': FilterFieldRule(operators={Operator.EQUAL}, parse_value=str),
    },
)
```

- `FilterFieldRule(operators, parse_value=None)`: `operators` is a non-empty iterable of `Operator`; `parse_value` is a callable for one raw value, or a `value_object_pattern` `ValueObject` subclass, which is called with `value=` and the filter receives its `.value`.
- With `field_rules` set, every filter field needs a rule and the `valid_*` allowlists still apply.
- URL converters pass raw strings to rules that have `parse_value` instead of inferring types. Rules with only `operators` keep type inference.
- List and range operators are parsed element by element after shape checks. Null checks skip parsing. Body and URL field references are not parsed.
- Missing rules, disallowed operators, and parse failures (including value object validation) raise `IntegrityError` naming the field.
- Value objects in `parse_value` receive `title=<converter name>` and `parameter=<field>`, so value object validation messages, including custom ones that use the class name, name the converter and field instead of the class (skipped when the value object constructor does not accept them).
- SQL converters also accept `field_rules` as the last `convert()` argument. They enforce only `operators` (values are already typed, so `parse_value` is ignored), key rules by criteria field name before `columns_mapping`, check every filter in composed criteria, and raise `IntegrityError` for a missing rule or disallowed operator. The same mapping can be shared with the request converters.

## Pagination Output

SQL converters render:

- `LIMIT` when `criteria.has_page_size()` is true.
- `OFFSET` when `criteria.has_pagination()` is true.
- `OFFSET` value as `page_size * (page_number - 1)`.

PostgreSQL and SQLite add limit/offset as named parameters. MySQL and MariaDB append them to the positional parameter list.
