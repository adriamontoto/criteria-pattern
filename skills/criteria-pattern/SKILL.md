---
name: criteria-pattern
description: >-
  Use this skill whenever working with the criteria-pattern Python package or designing criteria-based filtering in
  Python: Criteria, Filter, Operator, Order, Direction, pagination, SQL converters for PostgreSQL, MySQL, MariaDB, and
  SQLite, URL/body converters, allowlist security, injection checks, testing mothers, or package maintenance. Trigger
  even when the user only mentions filters, operators, directions, criteria, query conversion, user-facing search APIs,
  or secure dynamic SQL in a Criteria Pattern project.
license: MIT
compatibility: >-
  Designed for Agent Skills-compatible coding agents and Python 3.11+. Guidance follows the repository working tree;
  verify the consuming project's installed version because newer APIs may not be available there.
metadata:
  package: criteria-pattern
  source: https://github.com/adriamontoto/criteria-pattern
---

# Criteria Pattern

Use this skill to help users build, review, debug, or maintain code that uses the `criteria-pattern` Python package. Criteria Pattern represents filters, sorting, pagination, and boolean query composition as typed Python objects before converting them to SQL or request formats.
The package supports Python 3.11 and newer.

## Start Here

Before editing a consuming project, check its dependency files for `criteria-pattern` and the installed version, then follow its existing repository, naming and test conventions. The installed version is authoritative.

1. Identify the user's task:
   - Core model usage: read `references/models.md`.
   - Operators or directions: read `references/operators-and-directions.md`.
   - SQL/body/URL conversion: read `references/converters.md`.
   - User-facing input, SQL safety, allowlists, or security review: read `references/security.md`.
   - Tests, examples, fixtures, or object mothers: read `references/testing.md`.
2. Prefer local source and tests when working inside the Criteria Pattern repository. If installed-package behavior is uncertain, run `python skills/criteria-pattern/scripts/inspect_criteria_pattern.py` from the repository root or from the consuming project.
3. Use public imports first:

```python
from criteria_pattern import Criteria, Direction, Filter, Operator, Order
from criteria_pattern.converters import CriteriaToPostgresqlConverter
```

4. Keep security checks enabled for any user-controlled request data. Pass explicit `valid_*` allowlists instead of disabling checks.

## High-Level API

- `Criteria(filters=None, orders=None, page_size=None, page_number=None)` groups filters, orders, and optional pagination.
- `Filter(field, operator, value, ignore_case=False)` represents a predicate with an optional case-insensitive text comparison.
- `Order(field, direction)` represents one ordering rule.
- `Operator` has 22 values for equality, comparison, text matching, ranges, null checks, membership, and array overlap.
- `FieldReference(field)` compares with another column on the same row. `JsonField(column, key)` maps a field to a top-level JSON key.
- `FilterFieldRule(operators, parse_value=None)`, from `criteria_pattern.converters`, limits operators and parses values per field.
- `Direction` has `ASC` and `DESC`.
- Compose criteria with `&`, `|`, and `~`, or named methods `and_()`, `or_()`, and `not_()`.
- `page_size` may be used alone. `page_number` requires `page_size`.

## Converter Choice

Use the converter that matches the user's boundary:

| Need                                   | Converter                       |
| -------------------------------------- | ------------------------------- |
| PostgreSQL SELECT SQL                  | `CriteriaToPostgresqlConverter` |
| MySQL SELECT SQL                       | `CriteriaToMysqlConverter`      |
| MariaDB SELECT SQL                     | `CriteriaToMariadbConverter`    |
| SQLite SELECT SQL                      | `CriteriaToSqliteConverter`     |
| Decoded JSON-like body to `Criteria`   | `BodyToCriteriaConverter`       |
| Bracketed URL query to `Criteria`      | `UrlToCriteriaConverter`        |
| Compact suffix URL query to `Criteria` | `SimpleUrlToCriteriaConverter`  |

SQL converters return `(query, parameters)`. PostgreSQL and SQLite return named-parameter dictionaries; MySQL and MariaDB return positional parameter lists.

For filters and orders on top-level JSON strings, use `JsonField` in the SQL converter's `columns_mapping`. See the JSON text example in `references/converters.md`.

For same-row column comparisons, use `FieldReference` and allowlist every referenced field after mapping. See the operand rules and example in `references/converters.md`.

To restrict operators per field and parse request values strictly (for example as `UUID`, or through a `value_object_pattern` value object), pass `field_rules={field: FilterFieldRule(...)}` to the request converters. SQL converters accept the same `field_rules` and enforce only the per-field operators. See the per-field filter rules section in `references/converters.md`.

## Secure Production Recipe

For public APIs:

1. Parse request data with `BodyToCriteriaConverter`, `UrlToCriteriaConverter`, or `SimpleUrlToCriteriaConverter`.
2. Map public names to internal names with `fields_mapping`.
3. Validate fields, operators, directions, and pagination bounds with explicit allowlists.
4. Convert to SQL with table, column, criteria, operator, direction, and pagination validation still enabled.
5. Pass the returned SQL and parameters to the database driver. Do not interpolate filter values into SQL strings.

```python
from criteria_pattern import Direction, Operator
from criteria_pattern.converters import BodyToCriteriaConverter, CriteriaToPostgresqlConverter

criteria = BodyToCriteriaConverter.convert(
    body={
        'filters': [{'field': 'q', 'operator': 'contains', 'value': 'Doe'}],
        'orders': [{'field': 'created', 'direction': 'DESC'}],
        'page_size': 20,
        'page_number': 1,
    },
    fields_mapping={'q': 'name', 'created': 'created_datetime'},
    valid_fields=['name', 'created_datetime'],
    valid_operators=[Operator.CONTAINS],
    valid_directions=[Direction.DESC],
    max_page_size=100,
    max_page_number=1000,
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

## Important Defaults

- Converter validation flags default to `True`.
- Omitted or empty `valid_fields`, `valid_columns`, `valid_operators`, and `valid_directions` deny everything for that dimension when the corresponding check is enabled.
- SQL `valid_tables` defaults to `[table]` when omitted.
- Request converters default to maximum 100 filters, 100 orders, 100 `IN` values, page size 1000, and page number 10000.
- The body and bracketed URL converters accept nested `where` expressions as an alternative to `filters`; they default to depth 32.
- SQL converters default to boolean composition depth 32, 100 `IN` values, page size 1000, page number 10000, and operator allowlist size `len(Operator)`.
- Literal searches keep percent signs, underscores, and backslashes literal. See the security reference for details.

## Review Checklist

- Every converter call passes the `valid_*` allowlists it needs, and no `check_*` flag is disabled for request data.
- `valid_fields` contains names after `fields_mapping`. `valid_columns` contains SQL column names after `columns_mapping`.
- Server-side scopes, such as a tenant filter, are added with `&` in application code and never read from the request.
- Public endpoints set `max_page_size` and `max_page_number` below the defaults.
- `field_rules` is used when fields need different operators or strict value types.
- The query and parameters go to the driver unchanged, with the converter that matches the driver's placeholder style.
- Request errors from `criteria_pattern.errors` become client errors instead of server errors.
- Tests cover an accepted request and rejected fields, operators, directions and page sizes.

## Common Mistakes

- Do not use `LIKE` with `%` or `_` wildcards. They are escaped and matched literally; use `CONTAINS`, `STARTS_WITH`, or `ENDS_WITH`.
- Do not use `EQUAL` with `None` to find nulls. Use `IS_NULL`.
- Do not omit an allowlist to mean "allow everything". Omitted allowlists deny everything, except `valid_tables`, which allows the supplied `table`.
- Do not order both sides of a composed criteria by the same field. Duplicates are only rejected inside one `Criteria`.
- Do not parse request data with `Criteria.from_primitives()`. It checks no allowlists; use a request converter.
- Do not expect joins, grouping, or aggregates. SQL converters render `SELECT` queries over one table.

## When Editing This Repository

Follow the repository `AGENTS.md`. When public APIs, converter defaults, operators, or security behavior change, update this skill, its references, and the matching guide under `docs/` in the same change.
