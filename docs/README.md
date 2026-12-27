# 🤏🏻 Criteria Pattern Documentation

This directory contains deeper guides for using **Criteria Pattern** in real applications. The project root [`README.md`](../README.md) is the quick overview; these pages explain the decisions, safety rules and converter behaviors in more detail.

## Guides

| Guide | Purpose |
| --- | --- |
| [🧱 Usage Guide](usage/README.md) | Core models, composition rules, operator value shapes, pagination, primitives and errors. |
| [🔄 Converter Guide](converters/README.md) | SQL converters, request converters, placeholder styles, mapping and per-field rules. |
| [🔐 Security Guide](security/README.md) | How to handle user-facing criteria safely and avoid SQL injection risks. |
| [🧪 Testing Guide](testing/README.md) | Object mother helpers and test-writing recommendations. |
| [🤖 AI Agent Skill](../skills/criteria-pattern/SKILL.md) | Teach coding agents to use the package safely. |

## Public Imports

Models:

```python
from criteria_pattern import Criteria, Direction, FieldReference, Filter, JsonField, Operator, Order, PageNumber, PageSize
```

Converters and per-field rules:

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

Errors:

```python
from criteria_pattern.errors import (
    IntegrityError,
    InvalidColumnError,
    InvalidDirectionError,
    InvalidOperatorError,
    InvalidTableError,
    PaginationBoundsError,
)
```

## Recommended Flow

1. Build a `Criteria` in code, or parse one with a request converter.
2. Pass explicit `valid_*` allowlists and pagination limits to the request converter.
3. Combine the parsed criteria with application rules, such as a tenant filter, using `&`.
4. Convert the result with the SQL converter for your database, and pass its allowlists too.
5. Give the returned query and parameters to your database driver unchanged.

## Recommended Reading Order

1. Start with the [Usage Guide](usage/README.md) to understand the domain objects.
2. Read the [Converter Guide](converters/README.md) for your input and database style.
3. Read the [Security Guide](security/README.md) before exposing criteria parsing to users.
4. Use the [Testing Guide](testing/README.md) when adding criteria-heavy tests to your project.

## Quick Safety Rule

Criteria Pattern parameterizes filter values in SQL converters, but SQL identifiers are different: table names, selected columns, filter fields and order fields must come from trusted code or explicit allowlists. See the [Security Guide](security/README.md) before wiring request data to SQL conversion.
