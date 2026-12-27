# 🧱 Usage Guide

This guide explains the core Criteria Pattern models and how to compose them before converting to SQL or another query representation.

## Core Models

`Criteria` is the central model. It groups filters, orders and optional pagination:

```python
from criteria_pattern import Criteria, Direction, Filter, Operator, Order


criteria = Criteria(
    filters=[
        Filter(field='status', operator=Operator.EQUAL, value='ACTIVE'),
        Filter(field='age', operator=Operator.GREATER_OR_EQUAL, value=18),
    ],
    orders=[
        Order(field='created_datetime', direction=Direction.DESC),
    ],
    page_size=20,
    page_number=1,
)
```

`Filter` represents one field/operator/value condition. `Order` represents one field/direction sorting rule.

The field names are backend-neutral strings. They can be public API field names, internal domain fields or database column names depending on where you create the criteria. Request converters and SQL converters can map those names before validation or SQL rendering.

## Composition

Criteria can be composed with Python operators:

| Python expression | Criteria node | Meaning |
| --- | --- | --- |
| `left & right` | `AndCriteria` | Match both sides |
| `left | right` | `OrCriteria` | Match either side |
| `~criteria` | `NotCriteria` | Negate the wrapped criteria |

```python
from criteria_pattern import Criteria, Filter, Operator


is_active = Criteria(filters=[Filter(field='status', operator=Operator.EQUAL, value='ACTIVE')])
is_adult = Criteria(filters=[Filter(field='age', operator=Operator.GREATER_OR_EQUAL, value=18)])
has_company_email = Criteria(filters=[Filter(field='email', operator=Operator.ENDS_WITH, value='@acme.com')])

criteria = is_active & (is_adult | has_company_email)
```

Converters preserve the boolean structure when they render nested filters. Orders from composed criteria are exposed in left-to-right order. Pagination prefers the left side when it exists, then falls back to the right side.

Named methods are also available:

```python
criteria = is_active.and_(criteria=is_adult)
criteria = criteria.or_(criteria=has_company_email)
criteria = criteria.not_()
```

To remove ordering rules while retaining filters and pagination, call `criteria.clean_orders()`. It mutates and returns the same instance. On composed criteria it clears orders from the child criteria as well.

## Operators

Criteria Pattern supports these filter operators:

| Operator | Value shape |
| --- | --- |
| `EQUAL`, `NOT_EQUAL` | scalar |
| `GREATER`, `GREATER_OR_EQUAL`, `LESS`, `LESS_OR_EQUAL` | scalar |
| `LIKE`, `NOT_LIKE` | scalar, compared with the whole field value |
| `CONTAINS`, `NOT_CONTAINS` | scalar |
| `STARTS_WITH`, `NOT_STARTS_WITH` | scalar |
| `ENDS_WITH`, `NOT_ENDS_WITH` | scalar |
| `BETWEEN`, `NOT_BETWEEN` | exactly two values |
| `IS_NULL`, `IS_NOT_NULL` | value is ignored and treated as `None` by request converters |
| `IN`, `NOT_IN` | one or more values |
| `OVERLAPS`, `NOT_OVERLAPS` | one or more strings, integers, finite floats or booleans of the same type |

SQL converters escape `%` and `_` for every text operator, including `LIKE`, so a wildcard in the value is matched literally. Use `CONTAINS`, `STARTS_WITH` or `ENDS_WITH` for partial matches.

Use `IS_NULL` and `IS_NOT_NULL` for nulls. `EQUAL` with `None` renders `= NULL`, which matches no rows in SQL.

`Operator` also has methods that describe each group:

| Method | True for |
| --- | --- |
| `is_range()` | `BETWEEN`, `NOT_BETWEEN` |
| `is_membership()` | `IN`, `NOT_IN` |
| `is_overlap()` | `OVERLAPS`, `NOT_OVERLAPS` |
| `is_null_check()` | `IS_NULL`, `IS_NOT_NULL` |
| `accepts_reference_list()` | Range and membership operators, whose operands can mix `FieldReference` and literals |
| `supports_ignore_case()` | Operators that accept `ignore_case=True` |

The base `Filter` object stores the value you provide. Request converters parse incoming raw strings or body values into the expected shapes before constructing filters.

### Case-insensitive text matching

```python
from criteria_pattern import Criteria, Filter, Operator

criteria = Criteria(filters=[
    Filter(field='hostname', operator=Operator.CONTAINS, value='macbook', ignore_case=True),
])
```

This matches `MacBook-Pro-01` and `MACBOOK-02`. The table lists every operator that accepts `ignore_case=True`.

| Operators | Required value |
| --- | --- |
| `CONTAINS`, `NOT_CONTAINS` | Literal substring |
| `STARTS_WITH`, `NOT_STARTS_WITH` | Literal prefix |
| `ENDS_WITH`, `NOT_ENDS_WITH` | Literal suffix |
| `EQUAL`, `NOT_EQUAL` | Literal string |
| `IN`, `NOT_IN` | Non-empty list or tuple of strings |
| `OVERLAPS`, `NOT_OVERLAPS` | Non-empty list or tuple of strings |

`ignore_case` defaults to `False`. Use a Python boolean or a JSON boolean. Enabled filters include `ignore_case: true` in primitive output. Other operators, non-string operands, and `FieldReference` operands raise `IntegrityError` when the flag is enabled. See [converter behavior](../converters/README.md#case-insensitive-text-matching) for JSON request configuration and SQL dialect details.

## Pagination

Pagination uses positive integer value objects:

- `page_size` means limit the number of returned rows.
- `page_number` is one-based and requires `page_size`.
- SQL converters calculate `OFFSET` as `page_size * (page_number - 1)`.

```python
criteria = Criteria(page_size=50, page_number=3)
```

`page_size` without `page_number` is valid and renders a `LIMIT` without an `OFFSET`.

```python
criteria = Criteria(page_size=50)
```

You can remove pagination from an existing criteria:

```python
criteria.clean_pagination()
```

`clean_pagination()` mutates the criteria and returns the same instance. On composed criteria it clears pagination from the wrapped child criteria.

## Validation Behavior

Criteria Pattern uses value objects to validate model integrity:

- Filter and order fields must be non-empty, trimmed, printable strings.
- Operators must be valid `Operator` enum values.
- Directions must be valid `Direction` enum values.
- One `Criteria` cannot order by the same field twice. Composed criteria are not checked, so avoid ordering both sides by the same field.
- `page_number` cannot be supplied without `page_size`.

User-facing allowlist validation is handled by converters. See the [Security Guide](../security/README.md).

## Primitive Conversion

`Criteria`, `Filter`, `Order`, `FieldReference` and `JsonField` support `from_primitives()` and `to_primitives()`:

```python
from criteria_pattern import Criteria

criteria = Criteria.from_primitives(
    primitives={
        'filters': [{'field': 'age', 'operator': 'GREATER', 'value': 18}],
        'orders': [{'field': 'name', 'direction': 'ASC'}],
        'page_size': 20,
    },
)

print(criteria.filters[0].field, criteria.filters[0].operator, criteria.filters[0].value)
# >>> age GREATER 18
assert Criteria.from_primitives(primitives=criteria.to_primitives()) == criteria
```

Two cases do not survive a round trip:

- A `FieldReference` filter value becomes a dictionary such as `{'field': 'deadline'}` and stays a dictionary.
- Criteria composed more than one level deep cannot be rebuilt, because the primitives do not record whether a node was `AND` or `OR`.

`from_primitives()` does not check allowlists. For untrusted request data, use a request converter such as `BodyToCriteriaConverter`.

## Handling Errors

Models and converters raise the errors in `criteria_pattern.errors`:

| Error | Raised when |
| --- | --- |
| `IntegrityError` | A model or request has an invalid shape, a structural limit is exceeded, or a per-field rule rejects a filter |
| `InvalidTableError` | The table is not in `valid_tables` |
| `InvalidColumnError` | A selected column, filter field or order field is not allowed |
| `InvalidOperatorError` | An operator is not in `valid_operators` |
| `InvalidDirectionError` | A direction is not in `valid_directions` |
| `PaginationBoundsError` | The page size or page number is above its maximum |

Catch the errors a request converter can raise and return a client error:

```python
from criteria_pattern import Operator
from criteria_pattern.converters import SimpleUrlToCriteriaConverter
from criteria_pattern.errors import (
    IntegrityError,
    InvalidColumnError,
    InvalidDirectionError,
    InvalidOperatorError,
    PaginationBoundsError,
)

REQUEST_ERRORS = (
    IntegrityError,
    InvalidColumnError,
    InvalidDirectionError,
    InvalidOperatorError,
    PaginationBoundsError,
)

try:
    SimpleUrlToCriteriaConverter.convert(
        url='password=secret',
        valid_fields=['name'],
        valid_operators=[Operator.EQUAL],
    )
except REQUEST_ERRORS as error:
    print(type(error).__name__)
    # >>> InvalidColumnError
```

Every error has a `message` property. Messages can list the allowed values, so decide whether to return them to clients or only log them.

## Common Recipe

```python
from criteria_pattern import Criteria, Direction, Filter, Operator, Order


tenant_scope = Criteria(filters=[Filter(field='tenant_id', operator=Operator.EQUAL, value='tenant_123')])
active_scope = Criteria(filters=[Filter(field='is_active', operator=Operator.EQUAL, value=True)])
search_scope = Criteria(filters=[Filter(field='email', operator=Operator.ENDS_WITH, value='@acme.com')])
sort_scope = Criteria(orders=[Order(field='created_datetime', direction=Direction.DESC)])

criteria = tenant_scope & active_scope & search_scope & sort_scope
```

That criteria can later be passed to any SQL converter without changing the domain logic.
