# Testing

Criteria Pattern includes object mother helpers for downstream tests.

## Imports

High-level helpers:

```python
from criteria_pattern.models.testing.mothers import (
    CriteriaMother,
    FilterMother,
    FiltersMother,
    OrderMother,
    OrdersMother,
    PageNumberMother,
    PageSizeMother,
)
```

More specific helpers live under:

```python
from criteria_pattern.models.testing.mothers.filter import (
    FilterFieldMother,
    FilterMother,
    FilterOperatorMother,
    FilterValueMother,
    OperatorMother,
)
from criteria_pattern.models.testing.mothers.order import (
    DirectionMother,
    OrderDirectionMother,
    OrderFieldMother,
    OrderMother,
)
```

## Deterministic Converter Tests

Use explicit values when asserting exact SQL, parameters, dictionaries, primitive output, or ordering. Random object mothers are useful for construction and validation tests, but can make exact-output tests flaky.

```python
from criteria_pattern import Criteria, Filter, Operator
from criteria_pattern.converters import CriteriaToPostgresqlConverter

criteria = Criteria(filters=[Filter(field='name', operator=Operator.CONTAINS, value='Doe')])

query, parameters = CriteriaToPostgresqlConverter.convert(
    criteria=criteria,
    table='users',
    valid_tables=['users'],
    valid_columns=['name'],
    valid_operators=[Operator.CONTAINS],
)

assert query == 'SELECT * FROM "users" WHERE "name" LIKE \'%%\' || %(parameter_0)s || \'%%\' ESCAPE \'\\\';'
assert parameters == {'parameter_0': 'Doe'}
```

A criteria without orders does not need `valid_directions`. When it has orders, pass the explicit allowlist instead of disabling the check.

## Security Regression Tests

For user-facing paths, test both accepted and rejected inputs.

```python
from pytest import raises

from criteria_pattern import Operator
from criteria_pattern.converters import BodyToCriteriaConverter
from criteria_pattern.errors import InvalidColumnError

with raises(InvalidColumnError):
    BodyToCriteriaConverter.convert(
        body={'filters': [{'field': 'unknown', 'operator': 'CONTAINS', 'value': 'Doe'}]},
        valid_fields=['name'],
        valid_operators=[Operator.CONTAINS],
    )
```

Useful cases:

- Unknown field is rejected.
- Unknown selected SQL column is rejected.
- Unknown table is rejected.
- Operator outside endpoint allowlist is rejected.
- Direction outside endpoint allowlist is rejected.
- Oversized page size or page number raises `PaginationBoundsError`.
- Oversized `IN` lists raise `IntegrityError`.
- LIKE values containing `%` or `_` are escaped in generated SQL and parameters.

## Package Maintenance Tests

When changing package behavior, update the matching reference and guide too:

- Operator changes: `references/operators-and-directions.md` and `docs/usage/README.md`.
- Converter default or signature changes: `references/converters.md` and `docs/converters/README.md`.
- Security changes: `references/security.md` and `docs/security/README.md`.

Run normal project verification for package code changes:

```bash
make format
make lint
make test
make coverage
```

For documentation-only skill updates, run the changed examples and compare their output with the documented output.
