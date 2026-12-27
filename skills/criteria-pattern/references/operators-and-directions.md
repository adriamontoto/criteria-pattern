# Operators And Directions

Import operators and directions from the root package:

```python
from criteria_pattern import Direction, Operator
```

## Operators

`Operator` is a `StrEnum` with 22 values.

| Operator | Value shape | SQL meaning |
| --- | --- | --- |
| `Operator.EQUAL` | scalar | `=` |
| `Operator.NOT_EQUAL` | scalar | `!=` |
| `Operator.GREATER` | scalar | `>` |
| `Operator.GREATER_OR_EQUAL` | scalar | `>=` |
| `Operator.LESS` | scalar | `<` |
| `Operator.LESS_OR_EQUAL` | scalar | `<=` |
| `Operator.LIKE` | scalar, wildcards escaped | `LIKE value ESCAPE '\'` |
| `Operator.NOT_LIKE` | scalar, wildcards escaped | `NOT LIKE value ESCAPE '\'` |
| `Operator.CONTAINS` | scalar | `LIKE '%value%' ESCAPE '\'` |
| `Operator.NOT_CONTAINS` | scalar | `NOT LIKE '%value%' ESCAPE '\'` |
| `Operator.STARTS_WITH` | scalar | `LIKE 'value%' ESCAPE '\'` |
| `Operator.NOT_STARTS_WITH` | scalar | `NOT LIKE 'value%' ESCAPE '\'` |
| `Operator.ENDS_WITH` | scalar | `LIKE '%value' ESCAPE '\'` |
| `Operator.NOT_ENDS_WITH` | scalar | `NOT LIKE '%value' ESCAPE '\'` |
| `Operator.BETWEEN` | exactly two values | `BETWEEN start AND end` |
| `Operator.NOT_BETWEEN` | exactly two values | `NOT BETWEEN start AND end` |
| `Operator.IS_NULL` | ignored; use `None` | `IS NULL` |
| `Operator.IS_NOT_NULL` | ignored; use `None` | `IS NOT NULL` |
| `Operator.IN` | one or more values | `IN (...)` |
| `Operator.NOT_IN` | one or more values | `NOT IN (...)` |
| `Operator.OVERLAPS` | non-empty homogeneous scalar list | arrays share at least one element |
| `Operator.NOT_OVERLAPS` | non-empty homogeneous scalar list | arrays share no elements |

PostgreSQL and SQLite use `ESCAPE '\'` as shown. MySQL and MariaDB use `ESCAPE '!'` and build wildcards with `CHAR(37 USING ascii)`, so the SQL is valid with or without `NO_BACKSLASH_ESCAPES` and safe for drivers that interpolate `%s`.

`LIKE` escapes `%` and `_` in the value, so it compares the whole field value. Use `CONTAINS`, `STARTS_WITH`, or `ENDS_WITH` for partial matches. `EQUAL` with `None` renders `= NULL` and matches no rows; use `IS_NULL`.

`Operator` methods classify members: `is_range()`, `is_membership()`, `is_overlap()`, `is_null_check()`, `accepts_reference_list()` (range and membership), and `supports_ignore_case()`.

The base `Filter` model stores the value as supplied. Request converters normalize value shapes for range, list, null, boolean, numeric, and null-like strings.

`OVERLAPS` and `NOT_OVERLAPS` accept strings, integers, finite floats or booleans of one type; null and nested values are rejected. PostgreSQL uses native arrays, while MySQL 8.0.17+, MariaDB 10.9+ and SQLite with JSON1 use JSON arrays. Overlap filters need an ordinary array column; a `JsonField` target raises `IntegrityError`. SQL NULL produces an unknown result. The existing `max_in_values` bound applies to overlap lists.

Set `ignore_case=True` for `EQUAL`, `CONTAINS`, `STARTS_WITH`, `ENDS_WITH`, `IN`, and `OVERLAPS`, plus their negations. Use literal strings, or non-empty lists or tuples of strings for membership and overlap. Enabling the option with other operators or with a `FieldReference` raises `IntegrityError`.

## Direction

`Direction` is a `StrEnum` with:

| Direction | Meaning |
| --- | --- |
| `Direction.ASC` | Ascending order |
| `Direction.DESC` | Descending order |

## Request Converter Aliases

`BodyToCriteriaConverter` and `UrlToCriteriaConverter` accept the same case-insensitive aliases, such as:

| Input alias | Parsed operator |
| --- | --- |
| `EQUAL`, `EQ` | `Operator.EQUAL` |
| `NOT_EQUAL`, `NE` | `Operator.NOT_EQUAL` |
| `GREATER`, `GREATER_THAN`, `GT` | `Operator.GREATER` |
| `GREATER_OR_EQUAL`, `GREATER_THAN_OR_EQUAL`, `GREATER_THAN_OR_EQUALS`, `GREATER_EQUAL`, `GTE`, `GE` | `Operator.GREATER_OR_EQUAL` |
| `LESS`, `LESS_THAN`, `LT` | `Operator.LESS` |
| `LESS_OR_EQUAL`, `LESS_THAN_OR_EQUAL`, `LESS_THAN_OR_EQUALS`, `LESS_EQUAL`, `LTE`, `LE` | `Operator.LESS_OR_EQUAL` |
| `LIKE`, `NOT_LIKE` | LIKE operators |
| `CONTAINS`, `NOT_CONTAINS` | Contains operators |
| `STARTS_WITH`, `NOT_STARTS_WITH` | Prefix operators |
| `ENDS_WITH`, `NOT_ENDS_WITH` | Suffix operators |
| `BETWEEN`, `NOT_BETWEEN` | Range operators |
| `IS_NULL`, `IS_NOT_NULL` | Null operators |
| `IN`, `NOT_IN` | List operators |
| `OVERLAPS` | Array overlap operator |
| `NOT_OVERLAPS` | Negated array overlap operator |

Directions accept `ASC` and `DESC`, case-insensitively.

`BodyToCriteriaConverter.convert(..., operator_mapping={...})` and `UrlToCriteriaConverter.convert(..., operator_mapping={...})` can add aliases or override existing aliases before validation. Use this when an API wants public words such as `after` mapped to `Operator.GREATER`.

## Simple URL Suffixes

`SimpleUrlToCriteriaConverter` maps query parameter suffixes:

| Suffix | Operator |
| --- | --- |
| no suffix, `_eq` | `Operator.EQUAL` |
| `_ne` | `Operator.NOT_EQUAL` |
| `_gt` | `Operator.GREATER` |
| `_ge`, `_gte` | `Operator.GREATER_OR_EQUAL` |
| `_lt` | `Operator.LESS` |
| `_le`, `_lte` | `Operator.LESS_OR_EQUAL` |
| `_like`, `_not_like` | LIKE operators |
| `_contains`, `_not_contains` | Contains operators |
| `_starts_with`, `_not_starts_with` | Prefix operators |
| `_ends_with`, `_not_ends_with` | Suffix operators |
| `_between`, `_not_between` | Range operators |
| `_is_null`, `_is_not_null` | Null operators |
| `_in`, `_not_in` | List operators |
| `_overlaps` | Array overlap operator |
| `_not_overlaps` | Negated array overlap operator |

`suffix_operator_mapping` can add or override suffix behavior.
