<a name="readme-top"></a>

# 🤏🏻 Criteria Pattern

<p align="center">
    <a href="https://github.com/adriamontoto/criteria-pattern/actions/workflows/ci.yaml?event=push&branch=master" target="_blank">
        <img src="https://github.com/adriamontoto/criteria-pattern/actions/workflows/ci.yaml/badge.svg?event=push&branch=master" alt="CI Pipeline">
    </a>
    <a href="https://coverage-badge.samuelcolvin.workers.dev/redirect/adriamontoto/criteria-pattern" target="_blank">
        <img src="https://coverage-badge.samuelcolvin.workers.dev/adriamontoto/criteria-pattern.svg" alt="Coverage Pipeline">
    </a>
    <a href="https://pypi.org/project/criteria-pattern" target="_blank">
        <img src="https://img.shields.io/pypi/v/criteria-pattern?color=%2334D058&label=pypi%20package" alt="Package Version">
    </a>
    <a href="https://pypi.org/project/criteria-pattern/" target="_blank">
        <img src="https://img.shields.io/pypi/pyversions/criteria-pattern.svg?color=%2334D058" alt="Supported Python Versions">
    </a>
    <a href="https://pepy.tech/projects/criteria-pattern" target="_blank">
        <img src="https://static.pepy.tech/badge/criteria-pattern/month" alt="Package Downloads">
    </a>
</p>

The **Criteria Pattern** is a Python 🐍 package for describing filters, sorting and pagination as typed, composable objects 🤏🏻. Build a criteria in code or parse it from a request body or URL, then convert it to parameterized SQL for PostgreSQL, MySQL, MariaDB or SQLite 🗄️. Allowlist validation is enabled by default, so an endpoint only accepts the fields, operators and directions you list.
<br><br>

## Table of Contents

- [📥 Installation](#installation)
- [📚 Documentation](#documentation)
- [⚡ Quick Start](#quick-start)
- [🤔 Why Criteria?](#why-criteria)
- [✨ Features](#features)
- [💻 Utilization](#utilization)
  - [🧱 Core Concepts](#core-concepts)
  - [🧮 Supported Operators](#supported-operators)
  - [🔄 Available Converters](#available-converters)
  - [🔐 Security For User-Facing APIs](#security-for-user-facing-apis)
  - [🛡️ SQL Conversion And Safety](#sql-conversion-and-safety)
  - [📦 Request Body Examples](#request-body-examples)
  - [🧭 Structured URL Query Examples](#structured-url-query-examples)
  - [🎯 Real-Life Case: Multi-tenant User Search Service](#real-life-case)
  - [🔎 Simple URL Query Examples](#simple-url-query-examples)
  - [🧪 Testing Helpers](#testing-helpers)
- [🤝 Contributing](#contributing)
- [🔑 License](#license)

<p align="right">
    <a href="#readme-top">🔼 Back to top</a>
</p><br><br>

<a name="installation"></a>

## 📥 Installation

You can install **Criteria Pattern** using `pip`:

```bash
pip install criteria-pattern
```

You can install the companion AI-agent skill from [skills.sh](https://www.skills.sh/) with Vercel's `skills` CLI:

```bash
npx skills add adriamontoto/criteria-pattern
```

Review the skill source in [`skills/criteria-pattern`](skills/criteria-pattern) before installing it in sensitive environments.

<p align="right">
    <a href="#readme-top">🔼 Back to top</a>
</p><br><br>

<a name="documentation"></a>

## 📚 Documentation

The root README is the entry point. Deeper guides live in this repository and are linked here:

- [`📚 Documentation Hub`](docs/README.md): Guide index, public imports and recommended flow.
- [`🧱 Usage Guide`](docs/usage/README.md): Core models, composition rules, operators and pagination.
- [`🔄 Converter Guide`](docs/converters/README.md): SQL converters, request converters, placeholder styles and mapping.
- [`🔐 Security Guide`](docs/security/README.md): User-facing criteria safety and injection prevention.
- [`🧪 Testing Guide`](docs/testing/README.md): Object mother helpers and testing recommendations.
- [`AI Skill`](skills/criteria-pattern/SKILL.md): Installable skill package that teaches AI agents how to use Criteria Pattern safely.

<p align="right">
    <a href="#readme-top">🔼 Back to top</a>
</p><br><br>

<a name="quick-start"></a>

## ⚡ Quick Start

Parse a request body, convert it to SQL and run it. This example uses the standard library `sqlite3` driver, so you can paste it into a Python shell:

```python
import sqlite3

from criteria_pattern import Direction, Operator
from criteria_pattern.converters import BodyToCriteriaConverter, CriteriaToSqliteConverter

connection = sqlite3.connect(':memory:')
connection.execute('CREATE TABLE users (name TEXT, age INTEGER)')
connection.executemany('INSERT INTO users VALUES (?, ?)', [('Ada', 36), ('Alan', 41), ('Tim', 12)])

criteria = BodyToCriteriaConverter.convert(
    body={
        'filters': [{'field': 'age', 'operator': 'gte', 'value': 18}],
        'orders': [{'field': 'name', 'direction': 'desc'}],
        'page_size': 10,
    },
    valid_fields=['name', 'age'],
    valid_operators=[Operator.GREATER_OR_EQUAL],
    valid_directions=[Direction.ASC, Direction.DESC],
)

query, parameters = CriteriaToSqliteConverter.convert(
    criteria=criteria,
    table='users',
    columns=['name', 'age'],
    valid_columns=['name', 'age'],
    valid_operators=[Operator.GREATER_OR_EQUAL],
    valid_directions=[Direction.ASC, Direction.DESC],
)

print(query)
# >>> SELECT "name", "age" FROM "users" WHERE "age" >= :parameter_0 ORDER BY "name" DESC LIMIT :limit_1;
print(parameters)
# >>> {'parameter_0': 18, 'limit_1': 10}
print(connection.execute(query, parameters).fetchall())
# >>> [('Alan', 41), ('Ada', 36)]
```

<p align="right">
    <a href="#readme-top">🔼 Back to top</a>
</p><br><br>

<a name="why-criteria"></a>

## 🤔 Why Criteria?

Search endpoints tend to grow one optional argument per filter, and each argument adds a branch that builds SQL by hand:

```python
def search_users(status: str | None = None, minimum_age: int | None = None) -> tuple[str, list[object]]:
    conditions: list[str] = []
    parameters: list[object] = []

    if status is not None:
        conditions.append('status = %s')
        parameters.append(status)

    if minimum_age is not None:
        conditions.append('age >= %s')
        parameters.append(minimum_age)

    where = f' WHERE {" AND ".join(conditions)}' if conditions else ''

    return f'SELECT * FROM users{where}', parameters
```

With a criteria, the repository method takes one argument, and a new filter does not change its signature:

```python
from criteria_pattern import Criteria, Operator
from criteria_pattern.converters import CriteriaToMysqlConverter


def search_users(criteria: Criteria) -> tuple[str, list[object]]:
    return CriteriaToMysqlConverter.convert(
        criteria=criteria,
        table='users',
        valid_columns=['status', 'age'],
        valid_operators=[Operator.EQUAL, Operator.GREATER_OR_EQUAL],
    )
```

Use a criteria when filters are optional, combined at runtime, or chosen by a client. Write plain SQL when a query is fixed, or when it needs joins, grouping or aggregates: the SQL converters only render `SELECT` queries over one table.

<p align="right">
    <a href="#readme-top">🔼 Back to top</a>
</p><br><br>

<a name="features"></a>

## ✨ Features

**Criteria Pattern** gives you a typed, reusable way to describe queries before deciding how they should be executed.

- 🧱 **Composable criteria objects** with filters, orders, page size and page number.
- 🔗 **Boolean composition** with `&`, `|` and `~` for `AND`, `OR` and `NOT` logic.
- 🔎 **22 filter operators** covering equality, comparison, text matching, ranges, null checks, list membership and array overlap.
- 🔡 **Case-insensitive text matching** per filter with `ignore_case=True`.
- ↔️ **Column comparisons** on the same row with `FieldReference`.
- 🧬 **JSON text filters and sorting** on top-level keys with `JsonField`.
- ↕️ **Ordering primitives** with duplicate order-field protection.
- 📄 **Pagination primitives** that enforce positive integer values and consistent page-number usage.
- 🗄️ **SQL converters** for PostgreSQL, MySQL, MariaDB and SQLite.
- 🧾 **Request converters** for decoded request bodies, structured URL queries and compact suffix-based URL queries.
- 🛡️ **Security-oriented allowlist validation** for tables, columns, fields, operators, directions and pagination bounds.
- 🎯 **Per-field rules** with `FilterFieldRule` to limit operators and parse values, including with value objects.
- 🧰 **Field and operator mapping** so public API names can be translated to internal model or database names.
- 🧪 **Object mother testing helpers** for downstream projects that want realistic criteria fixtures.

<p align="right">
    <a href="#readme-top">🔼 Back to top</a>
</p><br><br>

<a name="utilization"></a>

## 💻 Utilization

```python
from criteria_pattern import Criteria, Filter, Operator
from criteria_pattern.converters import CriteriaToPostgresqlConverter

is_adult = Criteria(filters=[Filter(field='age', operator=Operator.GREATER_OR_EQUAL, value=18)])
email_is_gmail = Criteria(filters=[Filter(field='email', operator=Operator.ENDS_WITH, value='@gmail.com')])
email_is_yahoo = Criteria(filters=[Filter(field='email', operator=Operator.ENDS_WITH, value='@yahoo.com')])

query, parameters = CriteriaToPostgresqlConverter.convert(
    criteria=is_adult & (email_is_gmail | email_is_yahoo),
    table='user',
    valid_columns=['age', 'email'],
    valid_operators=[Operator.GREATER_OR_EQUAL, Operator.ENDS_WITH],
)
print(query)
print(parameters)
# >>> SELECT * FROM "user" WHERE ("age" >= %(parameter_0)s AND ("email" LIKE '%%' || %(parameter_1)s ESCAPE '\' OR "email" LIKE '%%' || %(parameter_2)s ESCAPE '\'));
# >>> {'parameter_0': 18, 'parameter_1': '@gmail.com', 'parameter_2': '@yahoo.com'}
```

<a name="core-concepts"></a>

### 🧱 Core Concepts

The main model is `Criteria`. A criteria can contain filters, orders and pagination:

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

Criteria can be composed without losing the boolean structure:

```python
from criteria_pattern import Criteria, Filter, Operator


is_active = Criteria(filters=[Filter(field='status', operator=Operator.EQUAL, value='ACTIVE')])
is_adult = Criteria(filters=[Filter(field='age', operator=Operator.GREATER_OR_EQUAL, value=18)])
has_company_email = Criteria(filters=[Filter(field='email', operator=Operator.ENDS_WITH, value='@acme.com')])

criteria = is_active & (is_adult | has_company_email)
not_archived = ~Criteria(filters=[Filter(field='archived_datetime', operator=Operator.IS_NOT_NULL, value=None)])
```

Pagination is optional. `page_size` can be used alone for `LIMIT`, while `page_number` must be used with `page_size` so converters can calculate the offset.

<p align="right">
    <a href="#readme-top">🔼 Back to top</a>
</p>

<a name="supported-operators"></a>

### 🧮 Supported Operators

| Operator | Meaning | Expected value |
| --- | --- | --- |
| `EQUAL` | Field equals value | scalar |
| `NOT_EQUAL` | Field does not equal value | scalar |
| `GREATER` | Field is greater than value | scalar |
| `GREATER_OR_EQUAL` | Field is greater than or equal to value | scalar |
| `LESS` | Field is less than value | scalar |
| `LESS_OR_EQUAL` | Field is less than or equal to value | scalar |
| `LIKE` | Field matches the whole value; `%` and `_` are escaped | scalar |
| `NOT_LIKE` | Field does not match the whole value; `%` and `_` are escaped | scalar |
| `CONTAINS` | Field contains value | scalar |
| `NOT_CONTAINS` | Field does not contain value | scalar |
| `STARTS_WITH` | Field starts with value | scalar |
| `NOT_STARTS_WITH` | Field does not start with value | scalar |
| `ENDS_WITH` | Field ends with value | scalar |
| `NOT_ENDS_WITH` | Field does not end with value | scalar |
| `BETWEEN` | Field is between two values | two values |
| `NOT_BETWEEN` | Field is not between two values | two values |
| `IS_NULL` | Field is null | ignored / `None` |
| `IS_NOT_NULL` | Field is not null | ignored / `None` |
| `IN` | Field is one of many values | one or more values |
| `NOT_IN` | Field is not one of many values | one or more values |
| `OVERLAPS` | Array field shares at least one value with the requested list | one or more values |
| `NOT_OVERLAPS` | Array field shares no values with the requested list | one or more values |

Use `CONTAINS`, `STARTS_WITH` or `ENDS_WITH` for partial matches. Use `IS_NULL` to find nulls: `EQUAL` with `None` renders `= NULL`, which matches no rows.

Set `ignore_case=True` on a `Filter` for literal text equality, substring, prefix, suffix, membership, and array overlap, including their negations. See [case-insensitive text matching](docs/usage/README.md#case-insensitive-text-matching).

<p align="right">
    <a href="#readme-top">🔼 Back to top</a>
</p>

<a name="available-converters"></a>

### 🔄 Available Converters

The package includes converters for SQL generation and request parsing:

- [`criteria_pattern.converters.CriteriaToPostgresqlConverter`](https://github.com/adriamontoto/criteria-pattern/blob/master/criteria_pattern/converters/criteria_to_postgresql_converter.py): Converts a `Criteria` object into PostgreSQL SQL + parameters.
- [`criteria_pattern.converters.CriteriaToMysqlConverter`](https://github.com/adriamontoto/criteria-pattern/blob/master/criteria_pattern/converters/criteria_to_mysql_converter.py): Converts a `Criteria` object into MySQL SQL + parameters.
- [`criteria_pattern.converters.CriteriaToMariadbConverter`](https://github.com/adriamontoto/criteria-pattern/blob/master/criteria_pattern/converters/criteria_to_mariadb_converter.py): Converts a `Criteria` object into MariaDB SQL + parameters.
- [`criteria_pattern.converters.CriteriaToSqliteConverter`](https://github.com/adriamontoto/criteria-pattern/blob/master/criteria_pattern/converters/criteria_to_sqlite_converter.py): Converts a `Criteria` object into SQLite SQL + parameters.
- [`criteria_pattern.converters.SimpleUrlToCriteriaConverter`](https://github.com/adriamontoto/criteria-pattern/blob/master/criteria_pattern/converters/simple_url_to_criteria_converter.py): Parses simple public URL query parameters into a `Criteria` object.
- [`criteria_pattern.converters.UrlToCriteriaConverter`](https://github.com/adriamontoto/criteria-pattern/blob/master/criteria_pattern/converters/url_to_criteria_converter.py): Parses URL query parameters into a `Criteria` object.
- [`criteria_pattern.converters.BodyToCriteriaConverter`](https://github.com/adriamontoto/criteria-pattern/blob/master/criteria_pattern/converters/body_to_criteria_converter.py): Parses decoded request bodies into a `Criteria` object.

SQL converter output uses the placeholder style expected by each database family:

| Converter | Placeholder style | Parameters |
| --- | --- | --- |
| `CriteriaToPostgresqlConverter` | `%(parameter_0)s` | `dict[str, object]` |
| `CriteriaToMysqlConverter` | `%s` | `list[object]` |
| `CriteriaToMariadbConverter` | `%s` | `list[object]` |
| `CriteriaToSqliteConverter` | `:parameter_0` | `dict[str, object]` |

<p align="right">
    <a href="#readme-top">🔼 Back to top</a>
</p>

<a name="security-for-user-facing-apis"></a>

### 🔐 Security For User-Facing APIs

When criteria comes from a URL, JSON body, form, dashboard or any other user-facing surface, treat every field, operator, direction and pagination value as untrusted.

Criteria Pattern parameterizes **filter values** for SQL converters, quotes SQL identifiers per dialect, and enables allowlist validation by default. SQL identifiers still cannot be safely parameterized by database drivers, so for user-facing APIs you must pass explicit `valid_*` allowlists instead of relying on implicit defaults derived from the current criteria.

Use this rule of thumb:

| Input kind | Risk | Recommended protection |
| --- | --- | --- |
| Filter values like `'Doe'`, `18` or `['ACTIVE']` | SQL value injection | Handled by converter parameters |
| Table names | SQL identifier injection | `valid_tables` allowlist (validation on by default) |
| Selected columns | SQL identifier injection | `valid_columns` allowlist (validation on by default) |
| Filter and order fields | SQL identifier injection | `valid_fields` when parsing; `valid_columns` with mapped SQL column names when converting |
| Operators | Query behavior abuse | `valid_operators` allowlist with only the operators you expose |
| Field and operator combinations, value types | Unexpected comparisons such as `identifier CONTAINS 'abc'` | `field_rules` with `FilterFieldRule` in request converters, and optionally SQL converters ([guide](docs/converters/README.md#per-field-filter-rules)) |
| Directions | Query behavior abuse | `valid_directions` allowlist |
| Page size and page number | Expensive queries / overflow | strict `max_page_size` / `max_page_number` (validation on by default) |

The safest user-facing flow is:

1. Keep allowlists in application code, not in request data.
2. Parse request input with `BodyToCriteriaConverter`, `UrlToCriteriaConverter` or `SimpleUrlToCriteriaConverter`.
3. Map public field names to internal field or column names with `fields_mapping`.
4. Pass the field, operator, direction and pagination limits to the request converter.
5. Pass the table, column, operator, direction and pagination limits again to the SQL converter.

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
    valid_tables=['users'],
    valid_columns=['id', 'name', 'created_datetime'],
    valid_operators=valid_operators,
    valid_directions=valid_directions,
    max_page_size=100,
    max_page_number=1000,
)
```

This keeps the public API flexible while ensuring SQL identifiers and query behavior are constrained by code you control.

<p align="right">
    <a href="#readme-top">🔼 Back to top</a>
</p>

<a name="sql-conversion-and-safety"></a>

### 🛡️ SQL Conversion And Safety

Filter values are bound as parameters. Identifiers are checked against allowlists, and these checks are enabled by default. Use `columns_mapping` when criteria field names differ from your database column names:

```python
from criteria_pattern import Criteria, Direction, Filter, Operator, Order
from criteria_pattern.converters import CriteriaToPostgresqlConverter


criteria = Criteria(
    filters=[Filter(field='public_name', operator=Operator.CONTAINS, value='Doe')],
    orders=[Order(field='created_datetime', direction=Direction.DESC)],
    page_size=20,
    page_number=2,
)

query, parameters = CriteriaToPostgresqlConverter.convert(
    criteria=criteria,
    table='users',
    columns=['id', 'name', 'email'],
    columns_mapping={'public_name': 'name'},
    valid_tables=['users'],
    valid_columns=['id', 'name', 'email', 'created_datetime'],
    valid_operators=[Operator.CONTAINS],
    valid_directions=[Direction.DESC],
    max_page_size=100,
    max_page_number=1000,
)

print(query)
print(parameters)
# >>> SELECT "id", "name", "email" FROM "users" WHERE "name" LIKE '%%' || %(parameter_0)s || '%%' ESCAPE '\' ORDER BY "created_datetime" DESC LIMIT %(limit_1)s OFFSET %(offset_2)s;
# >>> {'parameter_0': 'Doe', 'limit_1': 20, 'offset_2': 20}
```

The mapping is applied before validation, so `valid_columns` contains database column names such as `name`, not the criteria field name `public_name`.

<p align="right">
    <a href="#readme-top">🔼 Back to top</a>
</p>

<a name="request-body-examples"></a>

### 📦 Request Body Examples

Use `BodyToCriteriaConverter` when your API receives a decoded dictionary, for example from JSON.

```python
from criteria_pattern import Direction, Operator
from criteria_pattern.converters import BodyToCriteriaConverter


body = {
    'filters': [
        {'field': 'full_name', 'operator': 'contains', 'value': 'Doe'},
        {'field': 'status', 'operator': 'IN', 'value': ['ACTIVE', 'PENDING']},
        {'field': 'price', 'operator': 'BETWEEN', 'value': [10, 100]},
    ],
    'orders': [
        {'field': 'created_datetime', 'direction': 'desc'},
    ],
    'page_size': 20,
    'page_number': 1,
}

criteria = BodyToCriteriaConverter.convert(
    body=body,
    fields_mapping={'full_name': 'name'},
    valid_fields=['name', 'status', 'price', 'created_datetime'],
    valid_operators=[Operator.CONTAINS, Operator.IN, Operator.BETWEEN],
    valid_directions=[Direction.DESC],
)

print(criteria.filters[0].field, criteria.filters[0].operator, criteria.filters[0].value)
# >>> name CONTAINS Doe
```

Accepted body keys are `filters`, `where`, `orders`, `page_size` and `page_number`. Use `where` instead of `filters` for nested `and`, `or`, and `not` expressions; the two cannot be supplied together. See the [nested body example](docs/converters/README.md#bodytocriteriaconverter). Unknown keys, missing required filter/order keys and invalid value shapes raise `IntegrityError`.

<p align="right">
    <a href="#readme-top">🔼 Back to top</a>
</p>

<a name="structured-url-query-examples"></a>

### 🧭 Structured URL Query Examples

Use `UrlToCriteriaConverter` when you want an explicit URL format that can express filters, orders and pagination.

```python
from criteria_pattern import Direction, Operator
from criteria_pattern.converters import UrlToCriteriaConverter


url = (
    'https://api.example.com/users?'
    'filters[0][field]=name&filters[0][operator]=CONTAINS&filters[0][value]=Doe&'
    'filters[1][field]=age&filters[1][operator]=GREATER_OR_EQUAL&filters[1][value]=18&'
    'orders[0][field]=created_datetime&orders[0][direction]=DESC&'
    'page_size=20&page_number=1'
)

criteria = UrlToCriteriaConverter.convert(
    url=url,
    valid_fields=['name', 'age', 'created_datetime'],
    valid_operators=[Operator.CONTAINS, Operator.GREATER_OR_EQUAL],
    valid_directions=[Direction.DESC],
)

print(criteria.filters[0].field, criteria.filters[0].operator, criteria.filters[0].value)
# >>> name CONTAINS Doe

print(criteria.orders[0].field, criteria.orders[0].direction)
# >>> created_datetime DESC
```

Structured URL values are converted to useful primitive types where possible: booleans, `null` / `none`, integers and floats. Use bracketed `where[...]` parameters instead of `filters` for nested `and`, `or`, and `not` expressions; see the [URL `where` example](docs/converters/README.md#urltocriteriaconverter).

<p align="right">
    <a href="#readme-top">🔼 Back to top</a>
</p>

<a name="real-life-case"></a>

### 🎯 Real-Life Case: Multi-tenant User Search Service

Imagine an admin dashboard where each request must:

1. Always restrict results to the current tenant.
2. Optionally filter active users.
3. Search only users with company emails.
4. Sort by newest users first.

With Criteria Pattern, each concern is a small reusable criteria object. You combine them using `&` and `|`, then convert once to SQL:

```python
from criteria_pattern import Criteria, Direction, Filter, Operator, Order
from criteria_pattern.converters import CriteriaToPostgresqlConverter


class UserSearchService:
    def __init__(self, tenant_id: str) -> None:
        self.tenant_id = tenant_id

    def build_query(self, *, only_active: bool, corporate_domain: str) -> tuple[str, dict[str, object]]:
        tenant_scope = Criteria(filters=[Filter(field='tenant_id', operator=Operator.EQUAL, value=self.tenant_id)])
        active_scope = Criteria(filters=[Filter(field='is_active', operator=Operator.EQUAL, value=True)])
        email_scope = Criteria(filters=[Filter(field='email', operator=Operator.ENDS_WITH, value=corporate_domain)])
        sort_scope = Criteria(orders=[Order(field='created_datetime', direction=Direction.DESC)])

        criteria = tenant_scope & email_scope & sort_scope
        if only_active:
            criteria = criteria & active_scope

        return CriteriaToPostgresqlConverter.convert(
            criteria=criteria,
            table='users',
            valid_columns=['tenant_id', 'is_active', 'email', 'created_datetime'],
            valid_operators=[Operator.EQUAL, Operator.ENDS_WITH],
            valid_directions=[Direction.DESC],
        )


service = UserSearchService(tenant_id='tenant_123')
query, parameters = service.build_query(only_active=True, corporate_domain='@acme.com')

print(query)
print(parameters)
# >>> SELECT * FROM "users" WHERE (("tenant_id" = %(parameter_0)s AND "email" LIKE '%%' || %(parameter_1)s ESCAPE '\') AND "is_active" = %(parameter_2)s) ORDER BY "created_datetime" DESC;
# >>> {'parameter_0': 'tenant_123', 'parameter_1': '@acme.com', 'parameter_2': True}
```

<p align="right">
    <a href="#readme-top">🔼 Back to top</a>
</p><br><br>

<a name="simple-url-query-examples"></a>

### 🔎 Simple URL Query Examples

Use `SimpleUrlToCriteriaConverter` when you want a compact public query format where each parameter becomes one `AND` filter. Plain parameters use equality, and suffixes map to operators. The reserved `order_by` parameter sorts results (`order_by=-created_at,name`, where `-` means descending), and `ignore_case=name` makes the listed fields case-insensitive when `allow_ignore_case=True`.

```python
from criteria_pattern import Operator
from criteria_pattern.converters import SimpleUrlToCriteriaConverter


criteria = SimpleUrlToCriteriaConverter.convert(
    url='https://api.example.com/users?name=Doe&age_gte=18&page_size=20&page_number=1',
    valid_fields=['name', 'age'],
    valid_operators=[Operator.EQUAL, Operator.GREATER_OR_EQUAL],
)

print(criteria.filters[0].field, criteria.filters[0].operator, criteria.filters[0].value)
# >>> name EQUAL Doe

print(criteria.filters[1].field, criteria.filters[1].operator, criteria.filters[1].value)
# >>> age GREATER_OR_EQUAL 18

print(criteria.page_size, criteria.page_number)
# >>> 20 1
```

See the [converter guide](docs/converters/README.md#simpleurltocriteriaconverter) for every suffix, list values, field mapping and custom suffixes.

<p align="right">
    <a href="#readme-top">🔼 Back to top</a>
</p>

<a name="testing-helpers"></a>

### 🧪 Testing Helpers

The package includes object mother helpers for tests in downstream projects. They are useful when you need valid random criteria objects and want to override only the fields that matter for a specific test.

```python
from criteria_pattern import Filter, Operator
from criteria_pattern.models.testing.mothers import CriteriaMother
from criteria_pattern.models.testing.mothers.filter import FilterMother


criteria = CriteriaMother.with_filters(
    filters=[
        Filter(field='status', operator=Operator.EQUAL, value='ACTIVE'),
        FilterMother.create(field='age', operator=Operator.GREATER_OR_EQUAL, value=18),
    ]
)

print(criteria.has_filters())
# >>> True
```

Available helpers include `CriteriaMother`, `FilterMother`, `FiltersMother`, `OrderMother`, `OrdersMother`, `PageSizeMother`, `PageNumberMother`, plus field/operator/direction mothers under the filter and order testing packages.

<p align="right">
    <a href="#readme-top">🔼 Back to top</a>
</p>

<a name="contributing"></a>

## 🤝 Contributing

We love community help! Before you open an issue or pull request, please read:

- [`🤝 How to Contribute`](https://github.com/adriamontoto/criteria-pattern/blob/master/.github/CONTRIBUTING.md)
- [`🧭 Code of Conduct`](https://github.com/adriamontoto/criteria-pattern/blob/master/.github/CODE_OF_CONDUCT.md)
- [`🔐 Security Policy`](https://github.com/adriamontoto/criteria-pattern/blob/master/.github/SECURITY.md)

_Thank you for helping make **🤏🏻 Criteria Pattern** package awesome! 🌟_

<p align="right">
    <a href="#readme-top">🔼 Back to top</a>
</p><br><br>

<a name="license"></a>

## 🔑 License

This project is licensed under the terms of the [`MIT license`](https://github.com/adriamontoto/criteria-pattern/blob/master/LICENSE.md).

<p align="right">
    <a href="#readme-top">🔼 Back to top</a>
</p>
