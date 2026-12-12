"""
Test CriteriaToSqliteConverter class.
"""

from collections.abc import Mapping, Sequence
from json import dumps
from typing import Any

from object_mother_pattern import IntegerMother
from pytest import mark, raises as assert_raises
from sqlglot import parse_one

from criteria_pattern import Criteria, Direction, FieldReference, Filter, JsonField, Operator, Order
from criteria_pattern.converters import CriteriaToSqliteConverter, FilterFieldRule
from criteria_pattern.errors import (
    IntegrityError,
    InvalidColumnError,
    InvalidDirectionError,
    InvalidOperatorError,
    InvalidTableError,
    PaginationBoundsError,
)
from criteria_pattern.models.testing.mothers import CriteriaMother, FilterMother, OrderMother


def assert_valid_sqlite_syntax(*, query: str) -> None:
    """
    Helper function to validate that the generated SQL query is valid SQLite syntax using sqlglot.

    Args:
        query (str): The SQL query to validate.

    Raises:
        AssertionError: If the query is not valid SQLite syntax.
    """
    try:
        parsed = parse_one(sql=query, dialect='sqlite')
        normalized = parsed.sql(dialect='sqlite')

        assert normalized is not None

    except Exception as exception:
        raise AssertionError('Invalid SQLite syntax.') from exception


def _sql_allowlist_kwargs(
    *,
    criteria: Criteria,
    table: str,
    columns: Sequence[str] | None = None,
    columns_mapping: Mapping[str, str] | None = None,
    tables: Sequence[str] | None = None,
    operators: Sequence[Operator] | None = None,
    directions: Sequence[Direction] | None = None,
) -> dict[str, Any]:
    selected_columns = list(columns or ['*'])
    mapping = columns_mapping or {}
    allowlisted_columns = {column for column in selected_columns if column != '*'}
    allowlisted_columns.update(mapping.values())
    for filter in criteria.filters:
        allowlisted_columns.add(mapping.get(filter.field, filter.field))
    for order in criteria.orders:
        allowlisted_columns.add(mapping.get(order.field, order.field))
    if not allowlisted_columns and any(column == '*' for column in selected_columns):
        allowlisted_columns.add('*')
    resolved_operators = (
        list(operators)
        if operators is not None
        else sorted(
            {Operator(value=filter.operator) for filter in criteria.filters}, key=lambda operator: operator.value
        )
        or list(Operator)
    )
    resolved_directions = (
        list(directions)
        if directions is not None
        else sorted(
            {Direction(value=order.direction) for order in criteria.orders}, key=lambda direction: direction.value
        )
        or [Direction.ASC, Direction.DESC]
    )
    return {
        'valid_tables': list(tables) if tables is not None else [table],
        'valid_columns': sorted(allowlisted_columns),
        'valid_operators': resolved_operators,
        'valid_directions': resolved_directions,
    }


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_empty_criteria_and_all_columns() -> None:
    """
    Test CriteriaToSqliteConverter class with an empty Criteria object and all columns.
    """
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=CriteriaMother.empty(),
        table='user',
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    assert query == 'SELECT * FROM "user";'
    assert parameters == {}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_empty_criteria() -> None:
    """
    Test CriteriaToSqliteConverter class with an empty Criteria object.
    """
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=CriteriaMother.empty(),
        table='user',
        columns=['id', 'name'],
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    assert query == 'SELECT "id", "name" FROM "user";'
    assert parameters == {}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_equal_filter() -> None:
    """
    Test CriteriaToSqliteConverter class with an EQUAL filter.
    """
    filter = Filter(field='name', operator=Operator.EQUAL, value='John Doe')
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=CriteriaMother.with_filters(filters=[filter]),
        table='user',
        columns=['id', 'name', 'email'],
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    assert query == 'SELECT "id", "name", "email" FROM "user" WHERE "name" = :parameter_0;'
    assert parameters == {'parameter_0': 'John Doe'}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_not_equal_filter() -> None:
    """
    Test CriteriaToSqliteConverter class with a NOT EQUAL filter.
    """
    filter = Filter(field='name', operator=Operator.NOT_EQUAL, value='John Doe')
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=CriteriaMother.with_filters(filters=[filter]),
        table='user',
        columns=['id', 'name', 'email'],
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    assert query == 'SELECT "id", "name", "email" FROM "user" WHERE "name" != :parameter_0;'
    assert parameters == {'parameter_0': 'John Doe'}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_greater_filter() -> None:
    """
    Test CriteriaToSqliteConverter class with a GREATER filter.
    """
    filter = Filter(field='age', operator=Operator.GREATER, value=18)
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=CriteriaMother.with_filters(filters=[filter]),
        table='user',
        columns=['id', 'name', 'email'],
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    assert query == 'SELECT "id", "name", "email" FROM "user" WHERE "age" > :parameter_0;'
    assert parameters == {'parameter_0': 18}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_greater_or_equal_filter() -> None:
    """
    Test CriteriaToSqliteConverter class with a GREATER OR EQUAL filter.
    """
    filter = Filter(field='age', operator=Operator.GREATER_OR_EQUAL, value=18)
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=CriteriaMother.with_filters(filters=[filter]),
        table='user',
        columns=['id', 'name', 'email'],
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    assert query == 'SELECT "id", "name", "email" FROM "user" WHERE "age" >= :parameter_0;'
    assert parameters == {'parameter_0': 18}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_less_filter() -> None:
    """
    Test CriteriaToSqliteConverter class with a LESS filter.
    """
    filter = Filter(field='age', operator=Operator.LESS, value=18)
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=CriteriaMother.with_filters(filters=[filter]),
        table='user',
        columns=['id', 'name', 'email'],
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    assert query == 'SELECT "id", "name", "email" FROM "user" WHERE "age" < :parameter_0;'
    assert parameters == {'parameter_0': 18}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_less_or_equal_filter() -> None:
    """
    Test CriteriaToSqliteConverter class with a LESS OR EQUAL filter.
    """
    filter = Filter(field='age', operator=Operator.LESS_OR_EQUAL, value=18)
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=CriteriaMother.with_filters(filters=[filter]),
        table='user',
        columns=['id', 'name', 'email'],
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    assert query == 'SELECT "id", "name", "email" FROM "user" WHERE "age" <= :parameter_0;'
    assert parameters == {'parameter_0': 18}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_like_filter() -> None:
    """
    Test CriteriaToSqliteConverter class with a LIKE filter.
    """
    filter = Filter(field='name', operator=Operator.LIKE, value='John')
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=CriteriaMother.with_filters(filters=[filter]),
        table='user',
        columns=['id', 'name', 'email'],
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    assert CriteriaToSqliteConverter.SQL_LIKE_ESCAPE_CLAUSE in query
    assert parameters == {'parameter_0': 'John'}


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_not_like_filter() -> None:
    """
    Test CriteriaToSqliteConverter class with a NOT LIKE filter.
    """
    filter = Filter(field='name', operator=Operator.NOT_LIKE, value='John')
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=CriteriaMother.with_filters(filters=[filter]),
        table='user',
        columns=['id', 'name', 'email'],
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    assert CriteriaToSqliteConverter.SQL_LIKE_ESCAPE_CLAUSE in query
    assert parameters == {'parameter_0': 'John'}


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_contains_filter() -> None:
    """
    Test CriteriaToSqliteConverter class with a CONTAINS filter.
    """
    filter = Filter(field='name', operator=Operator.CONTAINS, value='John')
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=CriteriaMother.with_filters(filters=[filter]),
        table='user',
        columns=['id', 'name', 'email'],
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    assert CriteriaToSqliteConverter.SQL_LIKE_ESCAPE_CLAUSE in query
    assert parameters == {'parameter_0': 'John'}


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_not_contains_filter() -> None:
    """
    Test CriteriaToSqliteConverter class with a NOT CONTAINS filter.
    """
    filter = Filter(field='name', operator=Operator.NOT_CONTAINS, value='John')
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=CriteriaMother.with_filters(filters=[filter]),
        table='user',
        columns=['id', 'name', 'email'],
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    assert CriteriaToSqliteConverter.SQL_LIKE_ESCAPE_CLAUSE in query
    assert parameters == {'parameter_0': 'John'}


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_starts_with_filter() -> None:
    """
    Test CriteriaToSqliteConverter class with a STARTS WITH filter.
    """
    filter = Filter(field='name', operator=Operator.STARTS_WITH, value='John')
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=CriteriaMother.with_filters(filters=[filter]),
        table='user',
        columns=['id', 'name', 'email'],
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    assert CriteriaToSqliteConverter.SQL_LIKE_ESCAPE_CLAUSE in query
    assert parameters == {'parameter_0': 'John'}


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_not_starts_with_filter() -> None:
    """
    Test CriteriaToSqliteConverter class with a NOT STARTS WITH filter.
    """
    filter = Filter(field='name', operator=Operator.NOT_STARTS_WITH, value='John')
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=CriteriaMother.with_filters(filters=[filter]),
        table='user',
        columns=['id', 'name', 'email'],
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    assert CriteriaToSqliteConverter.SQL_LIKE_ESCAPE_CLAUSE in query
    assert parameters == {'parameter_0': 'John'}


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_ends_with_filter() -> None:
    """
    Test CriteriaToSqliteConverter class with a ENDS WITH filter.
    """
    filter = Filter(field='name', operator=Operator.ENDS_WITH, value='Doe')
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=CriteriaMother.with_filters(filters=[filter]),
        table='user',
        columns=['id', 'name', 'email'],
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    assert CriteriaToSqliteConverter.SQL_LIKE_ESCAPE_CLAUSE in query
    assert parameters == {'parameter_0': 'Doe'}


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_not_ends_with_filter() -> None:
    """
    Test CriteriaToSqliteConverter class with a NOT ENDS WITH filter.
    """
    filter = Filter(field='name', operator=Operator.NOT_ENDS_WITH, value='Doe')
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=CriteriaMother.with_filters(filters=[filter]),
        table='user',
        columns=['id', 'name', 'email'],
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    assert CriteriaToSqliteConverter.SQL_LIKE_ESCAPE_CLAUSE in query
    assert parameters == {'parameter_0': 'Doe'}


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_between_filter_list() -> None:
    """
    Test CriteriaToSqliteConverter class with a BETWEEN filter using a list of values.
    """
    filter = Filter(field='age', operator=Operator.BETWEEN, value=[18, 30])
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=CriteriaMother.with_filters(filters=[filter]),
        table='user',
        columns=['id', 'name', 'email'],
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    assert query == 'SELECT "id", "name", "email" FROM "user" WHERE "age" BETWEEN :parameter_0 AND :parameter_1;'
    assert parameters == {'parameter_0': 18, 'parameter_1': 30}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_between_filter_tuple() -> None:
    """
    Test CriteriaToSqliteConverter class with a BETWEEN filter using a tuple of values.
    """
    filter = Filter(field='age', operator=Operator.BETWEEN, value=(18, 30))
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=CriteriaMother.with_filters(filters=[filter]),
        table='user',
        columns=['id', 'name', 'email'],
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    assert query == 'SELECT "id", "name", "email" FROM "user" WHERE "age" BETWEEN :parameter_0 AND :parameter_1;'
    assert parameters == {'parameter_0': 18, 'parameter_1': 30}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_not_between_filter_list() -> None:
    """
    Test CriteriaToSqliteConverter class with a NOT BETWEEN filter.
    """
    filter = Filter(field='age', operator=Operator.NOT_BETWEEN, value=[18, 30])
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=CriteriaMother.with_filters(filters=[filter]),
        table='user',
        columns=['id', 'name', 'email'],
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    assert query == 'SELECT "id", "name", "email" FROM "user" WHERE "age" NOT BETWEEN :parameter_0 AND :parameter_1;'
    assert parameters == {'parameter_0': 18, 'parameter_1': 30}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_not_between_filter_tuple() -> None:
    """
    Test CriteriaToSqliteConverter class with a NOT BETWEEN filter using a tuple of values.
    """
    filter = Filter(field='age', operator=Operator.NOT_BETWEEN, value=(18, 30))
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=CriteriaMother.with_filters(filters=[filter]),
        table='user',
        columns=['id', 'name', 'email'],
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    assert query == 'SELECT "id", "name", "email" FROM "user" WHERE "age" NOT BETWEEN :parameter_0 AND :parameter_1;'
    assert parameters == {'parameter_0': 18, 'parameter_1': 30}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_is_null_filter() -> None:
    """
    Test CriteriaToSqliteConverter class with an IS NULL filter.
    """
    filter = Filter(field='email', operator=Operator.IS_NULL, value=None)
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=CriteriaMother.with_filters(filters=[filter]),
        table='user',
        columns=['id', 'name', 'email'],
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    assert query == 'SELECT "id", "name", "email" FROM "user" WHERE "email" IS NULL;'
    assert parameters == {}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_is_not_null_filter() -> None:
    """
    Test CriteriaToSqliteConverter class with an IS NOT NULL filter.
    """
    filter = Filter(field='email', operator=Operator.IS_NOT_NULL, value=None)
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=CriteriaMother.with_filters(filters=[filter]),
        table='user',
        columns=['id', 'name', 'email'],
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    assert query == 'SELECT "id", "name", "email" FROM "user" WHERE "email" IS NOT NULL;'
    assert parameters == {}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_in_filter() -> None:
    """
    Test CriteriaToSqliteConverter class with an IN filter.
    """
    filter = Filter(field='status', operator=Operator.IN, value=['active', 'pending', 'inactive'])
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=CriteriaMother.with_filters(filters=[filter]),
        table='user',
        columns=['id', 'name', 'status'],
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    assert query == 'SELECT "id", "name", "status" FROM "user" WHERE "status" IN (:parameter_0, :parameter_1, :parameter_2);'  # noqa: E501  # fmt: skip
    assert parameters == {'parameter_0': 'active', 'parameter_1': 'pending', 'parameter_2': 'inactive'}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_not_in_filter() -> None:
    """
    Test CriteriaToSqliteConverter class with a NOT IN filter.
    """
    filter = Filter(field='status', operator=Operator.NOT_IN, value=['deleted', 'banned'])
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=CriteriaMother.with_filters(filters=[filter]),
        table='user',
        columns=['id', 'name', 'status'],
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    assert query == 'SELECT "id", "name", "status" FROM "user" WHERE "status" NOT IN (:parameter_0, :parameter_1);'
    assert parameters == {'parameter_0': 'deleted', 'parameter_1': 'banned'}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_and_criteria() -> None:
    """
    Test CriteriaToSqliteConverter class with an AND Criteria object.
    """
    filter1 = Filter(field='name', operator=Operator.EQUAL, value='John Doe')
    filter2 = Filter(field='email', operator=Operator.IS_NOT_NULL, value=None)
    criteria1 = CriteriaMother.with_filters(filters=[filter1])
    criteria2 = CriteriaMother.with_filters(filters=[filter2])
    query1, parameters1 = CriteriaToSqliteConverter.convert(
        criteria=criteria1 & criteria2,
        table='user',
        columns=['*'],
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )
    query2, parameters2 = CriteriaToSqliteConverter.convert(
        criteria=criteria2 & criteria1,
        table='user',
        columns=['*'],
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    assert query1 == 'SELECT * FROM "user" WHERE ("name" = :parameter_0 AND "email" IS NOT NULL);'
    assert parameters1 == {'parameter_0': 'John Doe'}
    assert_valid_sqlite_syntax(query=query1)
    assert query2 == 'SELECT * FROM "user" WHERE ("email" IS NOT NULL AND "name" = :parameter_0);'
    assert parameters2 == {'parameter_0': 'John Doe'}
    assert_valid_sqlite_syntax(query=query2)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_or_criteria() -> None:
    """
    Test CriteriaToSqliteConverter class with an OR Criteria object.
    """
    filter1 = Filter(field='name', operator=Operator.EQUAL, value='John Doe')
    filter2 = Filter(field='email', operator=Operator.IS_NOT_NULL, value=None)
    criteria1 = CriteriaMother.with_filters(filters=[filter1])
    criteria2 = CriteriaMother.with_filters(filters=[filter2])
    query1, parameters1 = CriteriaToSqliteConverter.convert(
        criteria=criteria1 | criteria2,
        table='user',
        columns=['*'],
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )
    query2, parameters2 = CriteriaToSqliteConverter.convert(
        criteria=criteria2 | criteria1,
        table='user',
        columns=['*'],
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    assert query1 == 'SELECT * FROM "user" WHERE ("name" = :parameter_0 OR "email" IS NOT NULL);'
    assert parameters1 == {'parameter_0': 'John Doe'}
    assert_valid_sqlite_syntax(query=query1)
    assert query2 == 'SELECT * FROM "user" WHERE ("email" IS NOT NULL OR "name" = :parameter_0);'
    assert parameters2 == {'parameter_0': 'John Doe'}
    assert_valid_sqlite_syntax(query=query2)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_not_criteria() -> None:
    """
    Test CriteriaToSqliteConverter class with a NOT Criteria object.
    """
    filter = Filter(field='name', operator=Operator.EQUAL, value='John Doe')
    criteria = CriteriaMother.with_filters(filters=[filter])
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=~criteria,
        table='user',
        columns=['*'],
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    assert query == 'SELECT * FROM "user" WHERE NOT ("name" = :parameter_0);'
    assert parameters == {'parameter_0': 'John Doe'}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_and_criteria_empty_left() -> None:
    """
    Test CriteriaToSqliteConverter class with an AND Criteria where left side is empty.
    """
    empty_criteria = Criteria()
    filter = Filter(field='name', operator=Operator.EQUAL, value='John Doe')
    criteria_with_filter = CriteriaMother.with_filters(filters=[filter])

    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=empty_criteria & criteria_with_filter,
        table='user',
        columns=['*'],
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    assert query == 'SELECT * FROM "user" WHERE "name" = :parameter_0;'
    assert parameters == {'parameter_0': 'John Doe'}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_and_criteria_empty_right() -> None:
    """
    Test CriteriaToSqliteConverter class with an AND Criteria where right side is empty.
    """
    empty_criteria = Criteria()
    filter = Filter(field='name', operator=Operator.EQUAL, value='John Doe')
    criteria_with_filter = CriteriaMother.with_filters(filters=[filter])

    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=criteria_with_filter & empty_criteria,
        table='user',
        columns=['*'],
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    assert query == 'SELECT * FROM "user" WHERE "name" = :parameter_0;'
    assert parameters == {'parameter_0': 'John Doe'}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_and_criteria_both_empty() -> None:
    """
    Test CriteriaToSqliteConverter class with an AND Criteria where both sides are empty.
    """
    empty_criteria1 = Criteria()
    empty_criteria2 = Criteria()

    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=empty_criteria1 & empty_criteria2,
        table='user',
        columns=['*'],
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    assert query == 'SELECT * FROM "user";'
    assert parameters == {}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_or_criteria_empty_left() -> None:
    """
    Test CriteriaToSqliteConverter class with an OR Criteria where left side is empty.
    """
    empty_criteria = Criteria()
    filter = Filter(field='name', operator=Operator.EQUAL, value='John Doe')
    criteria_with_filter = CriteriaMother.with_filters(filters=[filter])

    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=empty_criteria | criteria_with_filter,
        table='user',
        columns=['*'],
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    assert query == 'SELECT * FROM "user" WHERE "name" = :parameter_0;'
    assert parameters == {'parameter_0': 'John Doe'}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_or_criteria_empty_right() -> None:
    """
    Test CriteriaToSqliteConverter class with an OR Criteria where right side is empty.
    """
    empty_criteria = Criteria()
    filter = Filter(field='name', operator=Operator.EQUAL, value='John Doe')
    criteria_with_filter = CriteriaMother.with_filters(filters=[filter])

    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=criteria_with_filter | empty_criteria,
        table='user',
        columns=['*'],
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    assert query == 'SELECT * FROM "user" WHERE "name" = :parameter_0;'
    assert parameters == {'parameter_0': 'John Doe'}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_or_criteria_both_empty() -> None:
    """
    Test CriteriaToSqliteConverter class with an OR Criteria where both sides are empty.
    """
    empty_criteria1 = Criteria()
    empty_criteria2 = Criteria()

    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=empty_criteria1 | empty_criteria2,
        table='user',
        columns=['*'],
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    assert query == 'SELECT * FROM "user";'
    assert parameters == {}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_not_empty_criteria() -> None:
    """
    Test CriteriaToSqliteConverter class with a NOT of empty Criteria.
    """
    empty_criteria = Criteria()

    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=~empty_criteria,
        table='user',
        columns=['*'],
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    assert query == 'SELECT * FROM "user";'
    assert parameters == {}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_complex_empty_combination() -> None:
    """
    Test CriteriaToSqliteConverter with complex combinations including empty criteria.
    This replicates the issue from main.py adapted for SQLite.
    """
    criteria = Criteria()
    orders = [Order(field='created_date', direction=Direction.DESC), Order(field='identifier', direction=Direction.ASC)]
    match_by_organization = Criteria(
        filters=[Filter(field='organization_identifier', operator=Operator.EQUAL, value='test')],
        orders=orders,
    )

    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=match_by_organization & criteria,
        table='test_table',
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    assert query == 'SELECT * FROM "test_table" WHERE "organization_identifier" = :parameter_0 ORDER BY "created_date" DESC, "identifier" ASC;'  # noqa: E501 # fmt: skip
    assert parameters == {'parameter_0': 'test'}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_nested_empty_and_criteria() -> None:
    """
    Test CriteriaToSqliteConverter with nested AND where both sides are empty.
    This forces the recursive processor to hit the branch where both conditions are empty.
    """
    empty_criteria1 = Criteria()
    empty_criteria2 = Criteria()
    filter_criteria = Filter(field='name', operator=Operator.EQUAL, value='John')
    main_criteria = CriteriaMother.with_filters(filters=[filter_criteria])

    nested_empty = empty_criteria1 & empty_criteria2
    combined = main_criteria & nested_empty

    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=combined,
        table='user',
        columns=['*'],
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    assert query == 'SELECT * FROM "user" WHERE "name" = :parameter_0;'
    assert parameters == {'parameter_0': 'John'}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_nested_empty_or_criteria() -> None:
    """
    Test CriteriaToSqliteConverter with nested OR where both sides are empty.
    This forces the recursive processor to hit the branch where both conditions are empty.
    """
    empty_criteria1 = Criteria()
    empty_criteria2 = Criteria()
    filter_criteria = Filter(field='name', operator=Operator.EQUAL, value='John')
    main_criteria = CriteriaMother.with_filters(filters=[filter_criteria])

    nested_empty = empty_criteria1 | empty_criteria2
    combined = main_criteria | nested_empty

    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=combined,
        table='user',
        columns=['*'],
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    assert query == 'SELECT * FROM "user" WHERE "name" = :parameter_0;'
    assert parameters == {'parameter_0': 'John'}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_nested_empty_not_criteria() -> None:
    """
    Test CriteriaToSqliteConverter with nested NOT of empty criteria.
    This forces the recursive processor to hit the branch where NOT condition is empty.
    """
    empty_criteria = Criteria()
    filter_criteria = Filter(field='name', operator=Operator.EQUAL, value='John')
    main_criteria = CriteriaMother.with_filters(filters=[filter_criteria])

    not_empty = ~empty_criteria
    combined = main_criteria & not_empty

    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=combined,
        table='user',
        columns=['*'],
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    assert query == 'SELECT * FROM "user" WHERE "name" = :parameter_0;'
    assert parameters == {'parameter_0': 'John'}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_mixed_criteria() -> None:
    """
    Test CriteriaToSqliteConverter class with a mixed Criteria object.
    """
    filter1 = Filter(field='name', operator=Operator.EQUAL, value='John Doe')
    filter2 = Filter(field='email', operator=Operator.IS_NOT_NULL, value=None)
    filter3 = Filter(field='age', operator=Operator.LESS, value=18)
    criteria1 = CriteriaMother.with_filters(filters=[filter1])
    criteria2 = CriteriaMother.with_filters(filters=[filter2])
    criteria3 = CriteriaMother.with_filters(filters=[filter3])
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=criteria1 & (criteria2 | ~criteria3),
        table='user',
        columns=['*'],
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    assert query == 'SELECT * FROM "user" WHERE ("name" = :parameter_0 AND ("email" IS NOT NULL OR NOT ("age" < :parameter_1)));'  # noqa: E501 # fmt: skip
    assert parameters == {'parameter_0': 'John Doe', 'parameter_1': 18}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_asc_order() -> None:
    """
    Test CriteriaToSqliteConverter class with an ASC order.
    """
    order = Order(field='name', direction=Direction.ASC)
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=CriteriaMother.with_orders(orders=[order]),
        table='user',
        columns=['id', 'name', 'email'],
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    assert query == 'SELECT "id", "name", "email" FROM "user" ORDER BY "name" ASC;'
    assert parameters == {}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_desc_order() -> None:
    """
    Test CriteriaToSqliteConverter class with a DESC order.
    """
    order = Order(field='name', direction=Direction.DESC)
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=CriteriaMother.with_orders(orders=[order]),
        table='user',
        columns=['id', 'name', 'email'],
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    assert query == 'SELECT "id", "name", "email" FROM "user" ORDER BY "name" DESC;'
    assert parameters == {}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_multiple_orders_on_the_same_criteria() -> None:
    """
    Test CriteriaToSqliteConverter class with multiple orders on the same Criteria object.
    """
    order1 = Order(field='name', direction=Direction.ASC)
    order2 = Order(field='email', direction=Direction.DESC)
    criteria = CriteriaMother.with_orders(orders=[order1, order2])
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=criteria,
        table='user',
        columns=['*'],
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    assert query == 'SELECT * FROM "user" ORDER BY "name" ASC, "email" DESC;'
    assert parameters == {}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_multiple_orders_on_different_criteria() -> None:
    """
    Test CriteriaToSqliteConverter class with multiple orders on different Criteria objects.
    """
    order1 = Order(field='name', direction=Direction.ASC)
    order2 = Order(field='age', direction=Direction.ASC)
    order3 = Order(field='email', direction=Direction.DESC)
    criteria1 = CriteriaMother.with_orders(orders=[order1, order2])
    criteria2 = CriteriaMother.with_orders(orders=[order3])
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=criteria1 & criteria2,
        table='user',
        columns=['*'],
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    assert query == 'SELECT * FROM "user" ORDER BY "name" ASC, "age" ASC, "email" DESC;'
    assert parameters == {}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_filtered_and_ordered_criteria() -> None:
    """
    Test CriteriaToSqliteConverter class with a filtered and ordered Criteria object.
    """
    filter1 = Filter(field='name', operator=Operator.EQUAL, value='John Doe')
    filter2 = Filter(field='email', operator=Operator.IS_NOT_NULL, value=None)
    filter3 = Filter(field='age', operator=Operator.LESS, value=18)
    order1 = Order(field='email', direction=Direction.DESC)
    order2 = Order(field='name', direction=Direction.ASC)
    criteria1 = CriteriaMother.create(value=Criteria(filters=[filter1], orders=[order1]))
    criteria2 = CriteriaMother.create(value=Criteria(filters=[filter2], orders=[order2]))
    criteria3 = CriteriaMother.create(value=Criteria(filters=[filter3]))
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=criteria1 & (criteria2 | ~criteria3),
        table='user',
        columns=['id', 'name', 'email'],
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    assert query == 'SELECT "id", "name", "email" FROM "user" WHERE ("name" = :parameter_0 AND ("email" IS NOT NULL OR NOT ("age" < :parameter_1))) ORDER BY "email" DESC, "name" ASC;'  # noqa: E501 # fmt: skip
    assert parameters == {'parameter_0': 'John Doe', 'parameter_1': 18}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_columns_mapping() -> None:
    """
    Test CriteriaToSqliteConverter class with columns mapping.
    """
    filter = Filter(field='full_name', operator=Operator.EQUAL, value='John Doe')
    order = Order(field='full_name', direction=Direction.ASC)
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=Criteria(filters=[filter], orders=[order]),
        table='user',
        columns=['id', 'name', 'email'],
        columns_mapping={'full_name': 'name'},
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    assert query == 'SELECT "id", "name", "email" FROM "user" WHERE "name" = :parameter_0 ORDER BY "name" ASC;'
    assert parameters == {'parameter_0': 'John Doe'}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_columns_mapping_with_spaces() -> None:
    """
    Test CriteriaToSqliteConverter class with columns mapping with spaces.
    """
    filter = Filter(field='full name', operator=Operator.EQUAL, value='John Doe')
    order = Order(field='full name', direction=Direction.ASC)
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=Criteria(filters=[filter], orders=[order]),
        table='user',
        columns=['id', 'name', 'email'],
        columns_mapping={'full name': 'name'},
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    assert query == 'SELECT "id", "name", "email" FROM "user" WHERE "name" = :parameter_0 ORDER BY "name" ASC;'
    assert parameters == {'parameter_0': 'John Doe'}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_table_injection_check_disabled() -> None:
    """
    Test CriteriaToSqliteConverter class with table injection when check_table_injection is disabled.
    """
    filter: Filter[Any] = FilterMother.create(field='id; DROP TABLE user;', operator=Operator.EQUAL)

    CriteriaToSqliteConverter.convert(
        check_table_injection=False,
        criteria=CriteriaMother.create(filters=[filter]),
        table='user; DROP TABLE user;',
        valid_tables=['user'],
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_table_injection() -> None:
    """
    Test CriteriaToSqliteConverter class with table injection.
    """
    with assert_raises(
        expected_exception=InvalidTableError,
        match='Invalid table specified <<<user; DROP TABLE user;>>>. Valid tables are <<<user>>>.',
    ):
        CriteriaToSqliteConverter.convert(
            criteria=CriteriaMother.create(),
            table='user; DROP TABLE user;',
            check_table_injection=True,
            valid_tables=['user'],
            check_column_injection=False,
            check_criteria_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
            check_pagination_bounds=False,
        )


@mark.unit_testing
def test_criteria_to_sqlite_converter_without_table_injection() -> None:
    """
    Test CriteriaToSqliteConverter class without table injection.
    """
    filter: Filter[Any] = FilterMother.create(operator=Operator.EQUAL)

    CriteriaToSqliteConverter.convert(
        criteria=CriteriaMother.create(filters=[filter]),
        table='user',
        check_table_injection=True,
        valid_tables=['user'],
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_column_injection_check_disabled() -> None:
    """
    Test CriteriaToSqliteConverter class with columns injection when check_columns_injection is disabled.
    """
    filter: Filter[Any] = FilterMother.create(operator=Operator.EQUAL)

    CriteriaToSqliteConverter.convert(
        check_column_injection=False,
        criteria=CriteriaMother.create(filters=[filter]),
        table='user',
        columns=['id; DROP TABLE user;', 'name'],
        check_table_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_column_injection() -> None:
    """
    Test CriteriaToSqliteConverter class with columns injection.
    """
    with assert_raises(
        expected_exception=InvalidColumnError,
        match='Invalid column specified <<<id; DROP TABLE user;>>>. Valid columns are <<<id, name>>>.',
    ):
        CriteriaToSqliteConverter.convert(
            criteria=CriteriaMother.create(),
            table='user',
            columns=['id; DROP TABLE user;', 'name'],
            check_column_injection=True,
            valid_columns=['id', 'name'],
            check_table_injection=False,
            check_criteria_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
            check_pagination_bounds=False,
        )


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_column_injection_with_star_invalid() -> None:
    """
    Test CriteriaToSqliteConverter class with columns injection where columns attribute is a star and is invalid.
    """
    with assert_raises(
        expected_exception=InvalidColumnError,
        match=r'Invalid column specified <<<evil>>>. Valid columns are <<<id, name>>>.',
    ):
        CriteriaToSqliteConverter.convert(
            criteria=CriteriaMother.empty(),
            table='user',
            columns=['evil'],
            check_column_injection=True,
            valid_columns=['id', 'name'],
            check_table_injection=False,
            check_criteria_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
            check_pagination_bounds=False,
        )


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_column_injection_with_star_valid() -> None:
    """
    Test CriteriaToSqliteConverter class with columns injection where columns attribute is a star and is valid.
    """
    filter: Filter[Any] = FilterMother.create(field='*', operator=Operator.EQUAL)

    CriteriaToSqliteConverter.convert(
        criteria=CriteriaMother.with_filters(filters=[filter]),
        table='user',
        check_column_injection=True,
        valid_columns=['*', 'id', 'name'],
        check_table_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_column_injection_with_star_and_columns() -> None:
    """
    Test CriteriaToSqliteConverter class with columns injection with star and columns.
    """
    with assert_raises(
        expected_exception=InvalidColumnError,
        match=r'Invalid column specified <<<evil>>>. Valid columns are <<<id, name>>>.',
    ):
        CriteriaToSqliteConverter.convert(
            criteria=CriteriaMother.empty(),
            table='user',
            columns=['*', 'id', 'name', 'evil'],
            check_column_injection=True,
            valid_columns=['id', 'name'],
            check_table_injection=False,
            check_criteria_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
            check_pagination_bounds=False,
        )


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_column_mapping_injection() -> None:
    """
    Test CriteriaToSqliteConverter class with columns injection.
    """
    with assert_raises(
        expected_exception=InvalidColumnError,
        match='Invalid column specified <<<id; DROP TABLE user;>>>. Valid columns are <<<id, name>>>.',
    ):
        CriteriaToSqliteConverter.convert(
            criteria=CriteriaMother.create(),
            table='user',
            columns=['id', 'name'],
            columns_mapping={'fullname': 'name', 'id': 'id; DROP TABLE user;'},
            check_column_injection=True,
            valid_columns=['id', 'name'],
            check_table_injection=False,
            check_criteria_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
            check_pagination_bounds=False,
        )


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_filter_field_injection_check_disabled() -> None:
    """
    Test CriteriaToSqliteConverter class with filter field injection when check_criteria_injection is disabled.
    """
    filter: Filter[Any] = FilterMother.create(field='id; DROP TABLE user;', operator=Operator.EQUAL)

    CriteriaToSqliteConverter.convert(
        check_criteria_injection=False,
        criteria=CriteriaMother.with_filters(filters=[filter]),
        table='user',
        columns=['id', 'name'],
        valid_columns=['id', 'name'],
        check_table_injection=False,
        check_column_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_filter_field_injection() -> None:
    """
    Test CriteriaToSqliteConverter class with filter field injection.
    """
    filter: Filter[Any] = FilterMother.create(field='id; DROP TABLE user;')

    with assert_raises(
        expected_exception=InvalidColumnError,
        match='Invalid column specified <<<id; DROP TABLE user;>>>. Valid columns are <<<id, name>>>.',
    ):
        CriteriaToSqliteConverter.convert(
            criteria=CriteriaMother.with_filters(filters=[filter]),
            table='user',
            columns=['id', 'name'],
            check_criteria_injection=True,
            valid_columns=['id', 'name'],
            check_table_injection=False,
            check_column_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
            check_pagination_bounds=False,
        )


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_filter_value_injection() -> None:
    """
    Test CriteriaToSqliteConverter class with filter value injection.
    """
    filter = Filter(field='id', operator=Operator.EQUAL, value='1; DROP TABLE user;')
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=CriteriaMother.with_filters(filters=[filter]),
        table='user',
        columns=['id', 'name'],
        check_criteria_injection=True,
        valid_columns=['id', 'name'],
        check_table_injection=False,
        check_column_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    assert query == 'SELECT "id", "name" FROM "user" WHERE "id" = :parameter_0;'
    assert parameters == {'parameter_0': '1; DROP TABLE user;'}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_order_field_injection() -> None:
    """
    Test CriteriaToSqliteConverter class with order field injection.
    """
    order = OrderMother.create(field='id; DROP TABLE user;')

    with assert_raises(
        expected_exception=InvalidColumnError,
        match='Invalid column specified <<<id; DROP TABLE user;>>>. Valid columns are <<<id, name>>>.',
    ):
        CriteriaToSqliteConverter.convert(
            criteria=CriteriaMother.with_orders(orders=[order]),
            table='user',
            columns=['id', 'name'],
            check_criteria_injection=True,
            valid_columns=['id', 'name'],
            check_table_injection=False,
            check_column_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
            check_pagination_bounds=False,
        )


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_two_order_fields_injection() -> None:
    """
    Test CriteriaToSqliteConverter class with order field injection.
    """
    order1 = OrderMother.create(field='name')
    order2 = OrderMother.create(field='id; DROP TABLE user;')
    criteria1 = CriteriaMother.with_orders(orders=[order1])
    criteria2 = CriteriaMother.with_orders(orders=[order2])

    with assert_raises(
        expected_exception=InvalidColumnError,
        match='Invalid column specified <<<id; DROP TABLE user;>>>. Valid columns are <<<id, name>>>.',
    ):
        CriteriaToSqliteConverter.convert(
            criteria=criteria1 & criteria2,
            table='user',
            columns=['id', 'name'],
            check_criteria_injection=True,
            valid_columns=['id', 'name'],
            check_table_injection=False,
            check_column_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
            check_pagination_bounds=False,
        )


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_operator_injection_check_disabled() -> None:
    """
    Test CriteriaToSqliteConverter class with operator injection when check_operator_injection is disabled.
    """
    filter: Filter[Any] = FilterMother.create()

    CriteriaToSqliteConverter.convert(
        check_operator_injection=False,
        criteria=CriteriaMother.with_filters(filters=[filter]),
        table='user',
        columns=['id', 'name'],
        valid_operators=[Operator.GREATER, Operator.LESS],
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_operator_injection() -> None:
    """
    Test CriteriaToSqliteConverter class with operator injection.
    """
    filter: Filter[Any] = FilterMother.create(operator=Operator.EQUAL)

    with assert_raises(
        expected_exception=InvalidOperatorError,
        match='Invalid operator specified <<<EQUAL>>>. Valid operators are <<<GREATER, LESS>>>.',
    ):
        CriteriaToSqliteConverter.convert(
            criteria=CriteriaMother.with_filters(filters=[filter]),
            table='user',
            columns=['id', 'name'],
            check_operator_injection=True,
            valid_operators=[Operator.GREATER, Operator.LESS],
            check_table_injection=False,
            check_column_injection=False,
            check_criteria_injection=False,
            check_direction_injection=False,
            check_pagination_bounds=False,
        )


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_valid_operator() -> None:
    """
    Test CriteriaToSqliteConverter class with valid operator.
    """
    filter: Filter[Any] = FilterMother.create(field='id', operator=Operator.GREATER, value=1)

    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=CriteriaMother.with_filters(filters=[filter]),
        table='user',
        columns=['id', 'name'],
        check_operator_injection=True,
        valid_operators=[Operator.GREATER, Operator.LESS],
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    assert query == 'SELECT "id", "name" FROM "user" WHERE "id" > :parameter_0;'
    assert parameters == {'parameter_0': 1}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_multiple_filters_operator_injection() -> None:
    """
    Test CriteriaToSqliteConverter class with multiple filters where one has invalid operator.
    """
    filter1: Filter[Any] = FilterMother.create(operator=Operator.GREATER)
    filter2: Filter[Any] = FilterMother.create(operator=Operator.EQUAL)

    with assert_raises(
        expected_exception=InvalidOperatorError,
        match='Invalid operator specified <<<EQUAL>>>. Valid operators are <<<GREATER, LESS>>>.',
    ):
        CriteriaToSqliteConverter.convert(
            criteria=CriteriaMother.with_filters(filters=[filter1, filter2]),
            table='user',
            columns=['id', 'name'],
            check_operator_injection=True,
            valid_operators=[Operator.GREATER, Operator.LESS],
            check_table_injection=False,
            check_column_injection=False,
            check_criteria_injection=False,
            check_direction_injection=False,
            check_pagination_bounds=False,
        )


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_complex_criteria_operator_injection() -> None:
    """
    Test CriteriaToSqliteConverter class with complex criteria containing invalid operator.
    """
    criteria1 = CriteriaMother.create(filters=[FilterMother.create(operator=Operator.GREATER)])
    criteria2 = CriteriaMother.create(filters=[FilterMother.create(operator=Operator.LESS)])
    criteria3 = CriteriaMother.create(filters=[FilterMother.create(operator=Operator.LIKE)])

    with assert_raises(
        expected_exception=InvalidOperatorError,
        match='Invalid operator specified <<<LIKE>>>. Valid operators are <<<GREATER, LESS>>>.',
    ):
        CriteriaToSqliteConverter.convert(
            criteria=criteria1 & (criteria2 | criteria3),
            table='user',
            columns=['id', 'name', 'age'],
            check_operator_injection=True,
            valid_operators=[Operator.GREATER, Operator.LESS],
            check_table_injection=False,
            check_column_injection=False,
            check_criteria_injection=False,
            check_direction_injection=False,
            check_pagination_bounds=False,
        )


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_direction_injection_check_disabled() -> None:
    """
    Test CriteriaToSqliteConverter class with direction injection when check_direction_injection is disabled.
    """
    order: Order = OrderMother.create()

    CriteriaToSqliteConverter.convert(
        check_direction_injection=False,
        criteria=CriteriaMother.with_orders(orders=[order]),
        table='user',
        columns=['id', 'name'],
        valid_directions=[Direction.ASC],
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_pagination_bounds=False,
    )


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_direction_injection() -> None:
    """
    Test CriteriaToSqliteConverter class with direction injection.
    """
    order: Order = OrderMother.create(direction=Direction.DESC)

    with assert_raises(
        expected_exception=InvalidDirectionError,
        match='Invalid direction specified <<<DESC>>>. Valid directions are <<<ASC>>>.',
    ):
        CriteriaToSqliteConverter.convert(
            criteria=CriteriaMother.with_orders(orders=[order]),
            table='user',
            columns=['id', 'name'],
            check_direction_injection=True,
            valid_directions=[Direction.ASC],
            check_table_injection=False,
            check_column_injection=False,
            check_criteria_injection=False,
            check_operator_injection=False,
            check_pagination_bounds=False,
        )


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_valid_direction() -> None:
    """
    Test CriteriaToSqliteConverter class with valid direction.
    """
    order: Order = OrderMother.create(field='id', direction=Direction.ASC)

    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=CriteriaMother.with_orders(orders=[order]),
        table='user',
        columns=['id', 'name'],
        check_direction_injection=True,
        valid_directions=[Direction.ASC, Direction.DESC],
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_pagination_bounds=False,
    )

    assert query == 'SELECT "id", "name" FROM "user" ORDER BY "id" ASC;'
    assert parameters == {}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_multiple_orders_direction_injection() -> None:
    """
    Test CriteriaToSqliteConverter class with multiple orders where one has invalid direction.
    """
    order1: Order = OrderMother.create(direction=Direction.ASC)
    order2: Order = OrderMother.create(direction=Direction.DESC)

    with assert_raises(
        expected_exception=InvalidDirectionError,
        match='Invalid direction specified <<<DESC>>>. Valid directions are <<<ASC>>>.',
    ):
        CriteriaToSqliteConverter.convert(
            criteria=CriteriaMother.with_orders(orders=[order1, order2]),
            table='user',
            columns=['id', 'name'],
            check_direction_injection=True,
            valid_directions=[Direction.ASC],
            check_table_injection=False,
            check_column_injection=False,
            check_criteria_injection=False,
            check_operator_injection=False,
            check_pagination_bounds=False,
        )


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_complex_criteria_direction_injection() -> None:
    """
    Test CriteriaToSqliteConverter class with complex criteria containing invalid direction.
    """
    criteria1 = CriteriaMother.create(orders=[OrderMother.create(direction=Direction.ASC)])
    criteria2 = CriteriaMother.create(orders=[OrderMother.create(direction=Direction.DESC)])

    with assert_raises(
        expected_exception=InvalidDirectionError,
        match='Invalid direction specified <<<DESC>>>. Valid directions are <<<ASC>>>.',
    ):
        CriteriaToSqliteConverter.convert(
            criteria=criteria1 & criteria2,
            table='user',
            columns=['id', 'name', 'age'],
            check_direction_injection=True,
            valid_directions=[Direction.ASC],
            check_table_injection=False,
            check_column_injection=False,
            check_criteria_injection=False,
            check_operator_injection=False,
            check_pagination_bounds=False,
        )


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_pagination() -> None:
    """
    Test CriteriaToSqliteConverter class with pagination.
    """
    page_size = IntegerMother.positive()
    page_number = IntegerMother.positive()

    criteria = Criteria(page_size=page_size, page_number=page_number)
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=criteria,
        table='user',
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    expected_offset = (page_number - 1) * page_size
    expected_query = 'SELECT * FROM "user" LIMIT :limit_0 OFFSET :offset_1;'  # noqa: S608

    assert query == expected_query
    assert parameters == {'limit_0': page_size, 'offset_1': expected_offset}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_without_pagination() -> None:
    """
    Test CriteriaToSqliteConverter class without pagination.
    """
    criteria = Criteria()
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=criteria,
        table='user',
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    assert query == 'SELECT * FROM "user";'
    assert parameters == {}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_filters_and_pagination() -> None:
    """
    Test CriteriaToSqliteConverter class with filters and pagination.
    """
    page_size = IntegerMother.positive()
    page_number = IntegerMother.positive()

    filter = Filter(field='name', operator=Operator.EQUAL, value='John')
    criteria = Criteria(filters=[filter], page_size=page_size, page_number=page_number)
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=criteria,
        table='user',
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    expected_offset = (page_number - 1) * page_size
    expected_query = 'SELECT * FROM "user" WHERE "name" = :parameter_0 LIMIT :limit_1 OFFSET :offset_2;'  # noqa: S608

    assert query == expected_query
    assert parameters == {'parameter_0': 'John', 'limit_1': page_size, 'offset_2': expected_offset}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_orders_and_pagination() -> None:
    """
    Test CriteriaToSqliteConverter class with orders and pagination.
    """
    page_size = IntegerMother.positive()
    page_number = IntegerMother.positive()

    order = Order(field='name', direction=Direction.ASC)
    criteria = Criteria(orders=[order], page_size=page_size, page_number=page_number)
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=criteria,
        table='user',
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    expected_offset = (page_number - 1) * page_size
    expected_query = 'SELECT * FROM "user" ORDER BY "name" ASC LIMIT :limit_0 OFFSET :offset_1;'  # noqa: S608

    assert query == expected_query
    assert parameters == {'limit_0': page_size, 'offset_1': expected_offset}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_filters_orders_and_pagination() -> None:
    """
    Test CriteriaToSqliteConverter class with filters, orders, and pagination.
    """
    page_size = IntegerMother.positive()
    page_number = IntegerMother.positive()

    filter = Filter(field='age', operator=Operator.GREATER_OR_EQUAL, value=18)
    order = Order(field='name', direction=Direction.DESC)
    criteria = Criteria(filters=[filter], orders=[order], page_size=page_size, page_number=page_number)
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=criteria,
        table='user',
        columns=['id', 'name', 'age'],
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    expected_offset = (page_number - 1) * page_size
    expected_query = 'SELECT "id", "name", "age" FROM "user" WHERE "age" >= :parameter_0 ORDER BY "name" DESC LIMIT :limit_1 OFFSET :offset_2;'  # noqa: S608, E501

    assert query == expected_query
    assert parameters == {'parameter_0': 18, 'limit_1': page_size, 'offset_2': expected_offset}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_pagination_first_page() -> None:
    """
    Test CriteriaToSqliteConverter class with pagination for first page.
    """
    criteria = Criteria(page_size=10, page_number=1)
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=criteria,
        table='user',
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    assert query == 'SELECT * FROM "user" LIMIT :limit_0 OFFSET :offset_1;'
    assert parameters == {'limit_0': 10, 'offset_1': 0}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_pagination_second_page() -> None:
    """
    Test CriteriaToSqliteConverter class with pagination for second page.
    """
    criteria = Criteria(page_size=10, page_number=2)
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=criteria,
        table='user',
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    assert query == 'SELECT * FROM "user" LIMIT :limit_0 OFFSET :offset_1;'
    assert parameters == {'limit_0': 10, 'offset_1': 10}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_pagination_with_combined_criteria() -> None:
    """
    Test CriteriaToSqliteConverter class with pagination using combined criteria.
    """
    filter1 = Filter(field='active', operator=Operator.EQUAL, value=True)
    filter2 = Filter(field='age', operator=Operator.GREATER, value=18)

    criteria1 = Criteria(filters=[filter1], page_size=20, page_number=3)
    criteria2 = Criteria(filters=[filter2])

    combined_criteria = criteria1 & criteria2
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=combined_criteria,
        table='user',
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    expected_offset = (3 - 1) * 20
    expected_query = (
        'SELECT * FROM "user" WHERE ("active" = :parameter_0 AND "age" > :parameter_1) LIMIT :limit_2 OFFSET :offset_3;'  # noqa: S608, E501
    )

    assert query == expected_query
    assert parameters == {'parameter_0': True, 'parameter_1': 18, 'limit_2': 20, 'offset_3': expected_offset}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_page_size_only() -> None:
    """
    Test CriteriaToSqliteConverter generates LIMIT without OFFSET when only page_size is provided.
    """
    page_size = IntegerMother.positive()
    criteria = Criteria(page_size=page_size)

    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=criteria,
        table='user',
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    expected_query = 'SELECT * FROM "user" LIMIT :limit_0;'

    assert query == expected_query
    assert parameters == {'limit_0': page_size}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_filters_and_page_size_only() -> None:
    """
    Test CriteriaToSqliteConverter with filters and LIMIT without OFFSET.
    """
    filter: Filter[Any] = FilterMother.create(operator=Operator.EQUAL)
    page_size = IntegerMother.positive()

    criteria = Criteria(filters=[filter], page_size=page_size)

    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=criteria,
        table='user',
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    expected_query = f'SELECT * FROM "user" WHERE "{filter.field}" = :parameter_0 LIMIT :limit_1;'  # noqa: S608

    assert query == expected_query
    assert parameters == {'parameter_0': filter.value, 'limit_1': page_size}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_orders_and_page_size_only() -> None:
    """
    Test CriteriaToSqliteConverter with orders and LIMIT without OFFSET.
    """
    order = OrderMother.create(direction=Direction.ASC)
    page_size = IntegerMother.positive()

    criteria = Criteria(orders=[order], page_size=page_size)

    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=criteria,
        table='user',
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    expected_query = f'SELECT * FROM "user" ORDER BY "{order.field}" ASC LIMIT :limit_0;'  # noqa: S608

    assert query == expected_query
    assert parameters == {'limit_0': page_size}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_multiple_filters_in_same_criteria() -> None:
    """
    Test CriteriaToSqliteConverter class with multiple filters in the same Criteria object.
    This should produce AND conditions between filters.
    """
    filter1 = Filter(field='age', operator=Operator.GREATER_OR_EQUAL, value=18)
    filter2 = Filter(field='email', operator=Operator.ENDS_WITH, value='@gmail.com')

    criteria = Criteria(filters=[filter1, filter2])
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=criteria,
        table='user',
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    expected_parameters = {'parameter_0': 18, 'parameter_1': '@gmail.com'}

    assert CriteriaToSqliteConverter.SQL_LIKE_ESCAPE_CLAUSE in query
    assert parameters == expected_parameters


@mark.unit_testing
def test_criteria_to_sqlite_converter_and_criteria_pagination_left_has_right_none() -> None:
    """
    Test CriteriaToSqliteConverter with AndCriteria where left has pagination, right has none.
    Should use left pagination.
    """
    left_criteria = Criteria(
        filters=[Filter(field='age', operator=Operator.GREATER, value=18)],
        page_size=10,
        page_number=2,
    )
    right_criteria = Criteria(filters=[Filter(field='status', operator=Operator.EQUAL, value='active')])

    and_criteria = left_criteria & right_criteria
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=and_criteria,
        table='user',
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    expected_query = 'SELECT * FROM "user" WHERE ("age" > :parameter_0 AND "status" = :parameter_1) LIMIT :limit_2 OFFSET :offset_3;'  # noqa: E501  # fmt: skip
    expected_parameters = {'parameter_0': 18, 'parameter_1': 'active', 'limit_2': 10, 'offset_3': 10}

    assert query == expected_query
    assert parameters == expected_parameters
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_and_criteria_pagination_left_none_right_has() -> None:
    """
    Test CriteriaToSqliteConverter with AndCriteria where left has no pagination, right has pagination.
    Should fallback to right pagination (NEW BEHAVIOR).
    """
    left_criteria = Criteria(filters=[Filter(field='age', operator=Operator.GREATER, value=18)])
    right_criteria = Criteria(
        filters=[Filter(field='status', operator=Operator.EQUAL, value='active')],
        page_size=15,
        page_number=3,
    )

    and_criteria = left_criteria & right_criteria
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=and_criteria,
        table='user',
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    expected_query = 'SELECT * FROM "user" WHERE ("age" > :parameter_0 AND "status" = :parameter_1) LIMIT :limit_2 OFFSET :offset_3;'  # noqa: E501  # fmt: skip
    expected_parameters = {'parameter_0': 18, 'parameter_1': 'active', 'limit_2': 15, 'offset_3': 30}

    assert query == expected_query
    assert parameters == expected_parameters
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_and_criteria_pagination_both_have() -> None:
    """
    Test CriteriaToSqliteConverter with AndCriteria where both have pagination.
    Should use left pagination (existing behavior).
    """
    left_criteria = Criteria(
        filters=[Filter(field='age', operator=Operator.GREATER, value=18)],
        page_size=10,
        page_number=2,
    )
    right_criteria = Criteria(
        filters=[Filter(field='status', operator=Operator.EQUAL, value='active')],
        page_size=20,
        page_number=5,
    )

    and_criteria = left_criteria & right_criteria
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=and_criteria,
        table='user',
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    expected_query = 'SELECT * FROM "user" WHERE ("age" > :parameter_0 AND "status" = :parameter_1) LIMIT :limit_2 OFFSET :offset_3;'  # noqa: E501  # fmt: skip
    expected_parameters = {'parameter_0': 18, 'parameter_1': 'active', 'limit_2': 10, 'offset_3': 10}

    assert query == expected_query
    assert parameters == expected_parameters
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_and_criteria_pagination_both_none() -> None:
    """
    Test CriteriaToSqliteConverter with AndCriteria where neither has pagination.
    Should have no pagination (existing behavior).
    """
    left_criteria = Criteria(filters=[Filter(field='age', operator=Operator.GREATER, value=18)])
    right_criteria = Criteria(filters=[Filter(field='status', operator=Operator.EQUAL, value='active')])

    and_criteria = left_criteria & right_criteria
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=and_criteria,
        table='user',
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    expected_query = 'SELECT * FROM "user" WHERE ("age" > :parameter_0 AND "status" = :parameter_1);'
    expected_parameters = {'parameter_0': 18, 'parameter_1': 'active'}

    assert query == expected_query
    assert parameters == expected_parameters
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_or_criteria_pagination_left_has_right_none() -> None:
    """
    Test CriteriaToSqliteConverter with OrCriteria where left has pagination, right has none.
    Should use left pagination.
    """
    left_criteria = Criteria(
        filters=[Filter(field='age', operator=Operator.GREATER, value=18)],
        page_size=10,
        page_number=2,
    )
    right_criteria = Criteria(filters=[Filter(field='status', operator=Operator.EQUAL, value='active')])

    or_criteria = left_criteria | right_criteria
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=or_criteria,
        table='user',
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    expected_query = 'SELECT * FROM "user" WHERE ("age" > :parameter_0 OR "status" = :parameter_1) LIMIT :limit_2 OFFSET :offset_3;'  # noqa: E501  # fmt: skip
    expected_parameters = {'parameter_0': 18, 'parameter_1': 'active', 'limit_2': 10, 'offset_3': 10}

    assert query == expected_query
    assert parameters == expected_parameters
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_or_criteria_pagination_left_none_right_has() -> None:
    """
    Test CriteriaToSqliteConverter with OrCriteria where left has no pagination, right has pagination.
    Should fallback to right pagination (NEW BEHAVIOR).
    """
    left_criteria = Criteria(filters=[Filter(field='age', operator=Operator.GREATER, value=18)])
    right_criteria = Criteria(
        filters=[Filter(field='status', operator=Operator.EQUAL, value='active')],
        page_size=15,
        page_number=3,
    )

    or_criteria = left_criteria | right_criteria
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=or_criteria,
        table='user',
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    expected_query = 'SELECT * FROM "user" WHERE ("age" > :parameter_0 OR "status" = :parameter_1) LIMIT :limit_2 OFFSET :offset_3;'  # noqa: E501  # fmt: skip
    expected_parameters = {'parameter_0': 18, 'parameter_1': 'active', 'limit_2': 15, 'offset_3': 30}

    assert query == expected_query
    assert parameters == expected_parameters
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_pagination_bounds_check_disabled() -> None:
    """
    Test CriteriaToSqliteConverter with pagination bounds check disabled (should not raise).
    """
    page_size = IntegerMother.positive(max=50000)
    page_number = IntegerMother.positive(max=50000)
    criteria = Criteria(page_size=page_size, page_number=page_number)

    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=criteria,
        table='user',
        check_pagination_bounds=False,
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_offset = (page_number - 1) * page_size
    expected_query = 'SELECT * FROM "user" LIMIT :limit_0 OFFSET :offset_1;'

    assert query == expected_query
    assert parameters == {'limit_0': page_size, 'offset_1': expected_offset}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_page_size_bounds_exceeded() -> None:
    """
    Test CriteriaToSqliteConverter raises PaginationBoundsError when page_size exceeds limit.
    """
    page_size = IntegerMother.positive()
    page_number = IntegerMother.positive()
    criteria = Criteria(page_size=page_size, page_number=page_number)

    with assert_raises(
        expected_exception=PaginationBoundsError,
        match=f'Pagination <<<page_size>>> <<<{page_size}>>> exceeds maximum allowed value <<<0>>>.',
    ):
        CriteriaToSqliteConverter.convert(
            criteria=criteria,
            table='user',
            check_pagination_bounds=True,
            max_page_size=0,
            check_table_injection=False,
            check_column_injection=False,
            check_criteria_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
        )


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_page_number_bounds_exceeded() -> None:
    """
    Test CriteriaToSqliteConverter raises PaginationBoundsError when page_number exceeds limit.
    """
    page_size = IntegerMother.positive()
    page_number = IntegerMother.positive()
    criteria = Criteria(page_size=page_size, page_number=page_number)

    with assert_raises(
        expected_exception=PaginationBoundsError,
        match=f'Pagination <<<page_number>>> <<<{page_number}>>> exceeds maximum allowed value <<<0>>>.',
    ):
        CriteriaToSqliteConverter.convert(
            criteria=criteria,
            table='user',
            check_pagination_bounds=True,
            max_page_number=0,
            check_table_injection=False,
            check_column_injection=False,
            check_criteria_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
        )


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_valid_pagination_bounds() -> None:
    """
    Test CriteriaToSqliteConverter with valid pagination parameters within bounds.
    """
    page_size = IntegerMother.positive()
    page_number = IntegerMother.positive()
    criteria = Criteria(page_size=page_size, page_number=page_number)

    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=criteria,
        table='user',
        check_pagination_bounds=True,
        max_page_size=10000,
        max_page_number=10000,
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_offset = (page_number - 1) * page_size
    expected_query = 'SELECT * FROM "user" LIMIT :limit_0 OFFSET :offset_1;'

    assert query == expected_query
    assert parameters == {'limit_0': page_size, 'offset_1': expected_offset}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_none_pagination_bounds_check() -> None:
    """
    Test CriteriaToSqliteConverter with no pagination and bounds checking enabled.
    """
    criteria = CriteriaMother.without_pagination()

    CriteriaToSqliteConverter.convert(
        criteria=criteria,
        table='user',
        check_pagination_bounds=True,
        max_page_size=IntegerMother.positive(),
        max_page_number=IntegerMother.positive(),
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )


@mark.unit_testing
def test_criteria_to_sqlite_converter_escape_like_pattern_value_escapes_wildcards() -> None:
    """
    Test SQLite converter escapes SQL wildcard characters in LIKE pattern values.
    """
    assert CriteriaToSqliteConverter._escape_like_pattern_value(value='100%_off') == '100\\%\\_off'


@mark.unit_testing
def test_criteria_to_sqlite_converter_escapes_like_wildcards_in_contains_query() -> None:
    """
    Test SQLite converter escapes wildcard characters for CONTAINS filters.
    """
    criteria = Criteria(filters=[Filter(field='name', operator=Operator.CONTAINS, value='100%')])

    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=criteria,
        table='users',
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    assert CriteriaToSqliteConverter.SQL_LIKE_ESCAPE_CLAUSE in query
    assert parameters == {'parameter_0': '100\\%'}


@mark.unit_testing
def test_criteria_to_sqlite_converter_quote_double_quoted_identifier_escapes_embedded_quotes() -> None:
    """
    Test SQLite converter escapes embedded double quotes in identifiers.
    """
    assert CriteriaToSqliteConverter._quote_double_quoted_identifier(identifier='id" OR 1=1 --') == '"id"" OR 1=1 --"'


@mark.unit_testing
def test_criteria_to_sqlite_converter_convert_escapes_embedded_double_quotes_in_generated_sql() -> None:
    """
    Test SQLite converter escapes double quotes in identifiers used in generated SQL.
    """
    malicious = 'id" OR 1=1 --'
    criteria = Criteria(filters=[Filter(field=malicious, operator=Operator.EQUAL, value=1)])

    query, _ = CriteriaToSqliteConverter.convert(
        criteria=criteria,
        table=malicious,
        columns=[malicious],
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    assert query == 'SELECT "id"" OR 1=1 --" FROM "id"" OR 1=1 --" WHERE "id"" OR 1=1 --" = :parameter_0;'


@mark.unit_testing
def test_criteria_to_sqlite_converter_rejects_deep_criteria_composition() -> None:
    """
    Test SQLite converter rejects criteria trees deeper than the configured maximum.
    """
    nested = Criteria(filters=[Filter(field='name', operator=Operator.EQUAL, value='Doe')])
    for _ in range(CriteriaToSqliteConverter.DEFAULT_MAX_CRITERIA_COMPOSITION_DEPTH + 1):
        other = Criteria(filters=[Filter(field='name', operator=Operator.EQUAL, value='Doe')])
        nested = other & nested

    with assert_raises(
        expected_exception=IntegrityError,
        match='criteria composition depth',
    ):
        CriteriaToSqliteConverter.convert(
            criteria=nested,
            table='users',
            check_table_injection=False,
            check_column_injection=False,
            check_criteria_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
            check_pagination_bounds=False,
        )


@mark.unit_testing
def test_criteria_to_sqlite_converter_rejects_default_max_page_size() -> None:
    """
    Test SQLite converter applies default pagination maxima when bounds checking is enabled.
    """
    criteria = Criteria(page_size=CriteriaToSqliteConverter.DEFAULT_MAX_PAGE_SIZE + 1, page_number=1)

    with assert_raises(
        expected_exception=PaginationBoundsError,
        match=f'exceeds maximum allowed value <<<{CriteriaToSqliteConverter.DEFAULT_MAX_PAGE_SIZE}>>>',
    ):
        CriteriaToSqliteConverter.convert(
            criteria=criteria,
            table='users',
            **_sql_allowlist_kwargs(criteria=criteria, table='users'),
        )


@mark.unit_testing
def test_criteria_to_sqlite_converter_validate_criteria_rejects_unmapped_sql_column() -> None:
    """
    Test SQLite converter rejects mapped SQL columns that are not allowlisted.
    """
    criteria = Criteria(filters=[Filter(field='public_name', operator=Operator.EQUAL, value='Doe')])

    with assert_raises(
        expected_exception=InvalidColumnError,
        match='Invalid column specified <<<secret_column>>>. Valid columns are <<<public_name>>>.',
    ):
        CriteriaToSqliteConverter._validate_criteria(
            criteria=criteria,
            columns_mapping={'public_name': 'secret_column'},
            valid_columns=['public_name'],
        )


@mark.unit_testing
def test_criteria_to_sqlite_converter_and_criteria_depth_counts_boolean_nodes() -> None:
    """
    Test SQLite converter measures composed criteria depth on boolean nodes only.
    """
    left = Criteria(filters=[Filter(field='name', operator=Operator.EQUAL, value='Doe')])
    right = Criteria(filters=[Filter(field='age', operator=Operator.GREATER_OR_EQUAL, value=18)])
    composed = left & right

    assert CriteriaToSqliteConverter._criteria_composition_depth(criteria=composed) == 1


@mark.unit_testing
def test_criteria_to_sqlite_converter_rejects_large_operator_allowlist() -> None:
    """
    Test SQLite converter rejects explicit operator allowlists above the configured maximum.
    """
    operators = [Operator.EQUAL] * (CriteriaToSqliteConverter.DEFAULT_MAX_OPERATOR_ALLOWLIST + 1)
    criteria = Criteria(filters=[Filter(field='name', operator=Operator.EQUAL, value='Doe')])

    with assert_raises(
        expected_exception=IntegrityError,
        match='valid_operators exceeds maximum limit',
    ):
        CriteriaToSqliteConverter.convert(
            criteria=criteria,
            table='users',
            valid_operators=operators,
            check_table_injection=False,
            check_column_injection=False,
            check_criteria_injection=False,
            check_direction_injection=False,
            check_pagination_bounds=False,
        )


@mark.unit_testing
def test_criteria_to_sqlite_converter_rejects_large_not_in_list_in_composed_criteria() -> None:
    """
    Test SQLite converter rejects NOT IN lists above the limit inside composed criteria.
    """
    large_values = list(range(CriteriaToSqliteConverter.DEFAULT_MAX_IN_VALUES + 1))
    inner = Criteria(filters=[Filter(field='status', operator=Operator.NOT_IN, value=large_values)])
    criteria = inner & Criteria(filters=[Filter(field='name', operator=Operator.EQUAL, value='Doe')])

    with assert_raises(
        expected_exception=IntegrityError,
        match='IN values for field <<<status>>>',
    ):
        CriteriaToSqliteConverter.convert(
            criteria=criteria,
            table='users',
            max_in_values=CriteriaToSqliteConverter.DEFAULT_MAX_IN_VALUES,
            check_table_injection=False,
            check_column_injection=False,
            check_criteria_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
            check_pagination_bounds=False,
        )


@mark.unit_testing
def test_criteria_to_sqlite_converter_ignores_non_list_in_values_during_bounds_check() -> None:
    """
    Test SQLite converter skips IN bounds checks when the filter value is not a list or tuple.
    """
    criteria = Criteria(filters=[Filter(field='status', operator=Operator.IN, value='active')])

    CriteriaToSqliteConverter._ensure_criteria_in_list_sizes(
        criteria=criteria,
        limit=CriteriaToSqliteConverter.DEFAULT_MAX_IN_VALUES,
    )


@mark.unit_testing
def test_sqlite_array_overlap_binds_values_with_overlaps() -> None:
    """
    Test sqlite array overlap binds values with overlaps.
    """
    criteria = Criteria(
        filters=[Filter(field='regions', operator=Operator.OVERLAPS, value=['spain', 'andorra'])]
    ) & Criteria(filters=[Filter(field='name', operator=Operator.EQUAL, value='example')])
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=criteria,
        table='catalog',
        valid_columns=['regions', 'name'],
        valid_operators=[Operator.OVERLAPS, Operator.EQUAL],
        valid_directions=[],
    )

    assert 'spain' not in query
    assert 'andorra' not in query
    assert 'example' not in query
    assert 'NOT (' not in query
    assert 'json_each("regions")' in query
    assert parameters == {'parameter_0': dumps(['spain', 'andorra']), 'parameter_1': 'example'}


@mark.unit_testing
def test_sqlite_array_overlap_binds_values_with_not_overlaps() -> None:
    """
    Test sqlite array overlap binds values with not overlaps.
    """
    criteria = Criteria(
        filters=[Filter(field='regions', operator=Operator.NOT_OVERLAPS, value=['spain', 'andorra'])]
    ) & Criteria(filters=[Filter(field='name', operator=Operator.EQUAL, value='example')])
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=criteria,
        table='catalog',
        valid_columns=['regions', 'name'],
        valid_operators=[Operator.NOT_OVERLAPS, Operator.EQUAL],
        valid_directions=[],
    )

    assert 'spain' not in query
    assert 'andorra' not in query
    assert 'example' not in query
    assert 'NOT (' in query
    assert 'json_each("regions")' in query
    assert parameters == {'parameter_0': dumps(['spain', 'andorra']), 'parameter_1': 'example'}


@mark.unit_testing
def test_sqlite_array_overlap_rejects_invalid_values_with_overlaps_and_empty_list() -> None:
    """
    Test sqlite array overlap rejects invalid values with overlaps and empty list.
    """
    criteria = Criteria(filters=[Filter(field='regions', operator=Operator.OVERLAPS, value=[])])

    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^OVERLAPS and NOT_OVERLAPS require a non\-empty list of values\.$',
    ):
        CriteriaToSqliteConverter.convert(
            criteria=criteria,
            table='catalog',
            valid_columns=['regions'],
            valid_operators=[Operator.OVERLAPS],
            valid_directions=[],
        )


@mark.unit_testing
def test_sqlite_array_overlap_rejects_invalid_values_with_overlaps_and_scalar() -> None:
    """
    Test sqlite array overlap rejects invalid values with overlaps and scalar.
    """
    criteria = Criteria(filters=[Filter(field='regions', operator=Operator.OVERLAPS, value='spain')])

    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^OVERLAPS and NOT_OVERLAPS require a non\-empty list of values\.$',
    ):
        CriteriaToSqliteConverter.convert(
            criteria=criteria,
            table='catalog',
            valid_columns=['regions'],
            valid_operators=[Operator.OVERLAPS],
            valid_directions=[],
        )


@mark.unit_testing
def test_sqlite_array_overlap_rejects_invalid_values_with_overlaps_and_null_element() -> None:
    """
    Test sqlite array overlap rejects invalid values with overlaps and null element.
    """
    criteria = Criteria(filters=[Filter(field='regions', operator=Operator.OVERLAPS, value=[None])])

    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^OVERLAPS and NOT_OVERLAPS require values of one supported scalar type\.$',
    ):
        CriteriaToSqliteConverter.convert(
            criteria=criteria,
            table='catalog',
            valid_columns=['regions'],
            valid_operators=[Operator.OVERLAPS],
            valid_directions=[],
        )


@mark.unit_testing
def test_sqlite_array_overlap_rejects_invalid_values_with_overlaps_and_mixed_elements() -> None:
    """
    Test sqlite array overlap rejects invalid values with overlaps and mixed elements.
    """
    criteria = Criteria(filters=[Filter(field='regions', operator=Operator.OVERLAPS, value=['spain', 1])])

    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^OVERLAPS and NOT_OVERLAPS require values of one supported scalar type\.$',
    ):
        CriteriaToSqliteConverter.convert(
            criteria=criteria,
            table='catalog',
            valid_columns=['regions'],
            valid_operators=[Operator.OVERLAPS],
            valid_directions=[],
        )


@mark.unit_testing
def test_sqlite_array_overlap_rejects_invalid_values_with_overlaps_and_non_finite_element() -> None:
    """
    Test sqlite array overlap rejects invalid values with overlaps and non finite element.
    """
    criteria = Criteria(filters=[Filter(field='regions', operator=Operator.OVERLAPS, value=[float('inf')])])

    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^OVERLAPS and NOT_OVERLAPS require finite numeric values\.$',
    ):
        CriteriaToSqliteConverter.convert(
            criteria=criteria,
            table='catalog',
            valid_columns=['regions'],
            valid_operators=[Operator.OVERLAPS],
            valid_directions=[],
        )


@mark.unit_testing
def test_sqlite_array_overlap_rejects_invalid_values_with_overlaps_and_nested_list() -> None:
    """
    Test sqlite array overlap rejects invalid values with overlaps and nested list.
    """
    criteria = Criteria(filters=[Filter(field='regions', operator=Operator.OVERLAPS, value=[['spain']])])

    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^OVERLAPS and NOT_OVERLAPS require values of one supported scalar type\.$',
    ):
        CriteriaToSqliteConverter.convert(
            criteria=criteria,
            table='catalog',
            valid_columns=['regions'],
            valid_operators=[Operator.OVERLAPS],
            valid_directions=[],
        )


@mark.unit_testing
def test_sqlite_array_overlap_rejects_invalid_values_with_not_overlaps_and_empty_list() -> None:
    """
    Test sqlite array overlap rejects invalid values with not overlaps and empty list.
    """
    criteria = Criteria(filters=[Filter(field='regions', operator=Operator.NOT_OVERLAPS, value=[])])

    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^OVERLAPS and NOT_OVERLAPS require a non\-empty list of values\.$',
    ):
        CriteriaToSqliteConverter.convert(
            criteria=criteria,
            table='catalog',
            valid_columns=['regions'],
            valid_operators=[Operator.NOT_OVERLAPS],
            valid_directions=[],
        )


@mark.unit_testing
def test_sqlite_array_overlap_rejects_invalid_values_with_not_overlaps_and_scalar() -> None:
    """
    Test sqlite array overlap rejects invalid values with not overlaps and scalar.
    """
    criteria = Criteria(filters=[Filter(field='regions', operator=Operator.NOT_OVERLAPS, value='spain')])

    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^OVERLAPS and NOT_OVERLAPS require a non\-empty list of values\.$',
    ):
        CriteriaToSqliteConverter.convert(
            criteria=criteria,
            table='catalog',
            valid_columns=['regions'],
            valid_operators=[Operator.NOT_OVERLAPS],
            valid_directions=[],
        )


@mark.unit_testing
def test_sqlite_array_overlap_rejects_invalid_values_with_not_overlaps_and_null_element() -> None:
    """
    Test sqlite array overlap rejects invalid values with not overlaps and null element.
    """
    criteria = Criteria(filters=[Filter(field='regions', operator=Operator.NOT_OVERLAPS, value=[None])])

    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^OVERLAPS and NOT_OVERLAPS require values of one supported scalar type\.$',
    ):
        CriteriaToSqliteConverter.convert(
            criteria=criteria,
            table='catalog',
            valid_columns=['regions'],
            valid_operators=[Operator.NOT_OVERLAPS],
            valid_directions=[],
        )


@mark.unit_testing
def test_sqlite_array_overlap_rejects_invalid_values_with_not_overlaps_and_mixed_elements() -> None:
    """
    Test sqlite array overlap rejects invalid values with not overlaps and mixed elements.
    """
    criteria = Criteria(filters=[Filter(field='regions', operator=Operator.NOT_OVERLAPS, value=['spain', 1])])

    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^OVERLAPS and NOT_OVERLAPS require values of one supported scalar type\.$',
    ):
        CriteriaToSqliteConverter.convert(
            criteria=criteria,
            table='catalog',
            valid_columns=['regions'],
            valid_operators=[Operator.NOT_OVERLAPS],
            valid_directions=[],
        )


@mark.unit_testing
def test_sqlite_array_overlap_rejects_invalid_values_with_not_overlaps_and_non_finite_element() -> None:
    """
    Test sqlite array overlap rejects invalid values with not overlaps and non finite element.
    """
    criteria = Criteria(filters=[Filter(field='regions', operator=Operator.NOT_OVERLAPS, value=[float('inf')])])

    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^OVERLAPS and NOT_OVERLAPS require finite numeric values\.$',
    ):
        CriteriaToSqliteConverter.convert(
            criteria=criteria,
            table='catalog',
            valid_columns=['regions'],
            valid_operators=[Operator.NOT_OVERLAPS],
            valid_directions=[],
        )


@mark.unit_testing
def test_sqlite_array_overlap_rejects_invalid_values_with_not_overlaps_and_nested_list() -> None:
    """
    Test sqlite array overlap rejects invalid values with not overlaps and nested list.
    """
    criteria = Criteria(filters=[Filter(field='regions', operator=Operator.NOT_OVERLAPS, value=[['spain']])])

    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^OVERLAPS and NOT_OVERLAPS require values of one supported scalar type\.$',
    ):
        CriteriaToSqliteConverter.convert(
            criteria=criteria,
            table='catalog',
            valid_columns=['regions'],
            valid_operators=[Operator.NOT_OVERLAPS],
            valid_directions=[],
        )


@mark.unit_testing
def test_sqlite_array_overlap_obeys_limits_and_allowlists_with_overlaps() -> None:
    """
    Test sqlite array overlap obeys limits and allowlists with overlaps.
    """
    criteria = Criteria(filters=[Filter(field='regions', operator=Operator.OVERLAPS, value=['spain', 'andorra'])])

    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^CriteriaToSqliteConverter IN values for field <<<regions>>> exceeds maximum limit of <<<1>>>\.$',
    ):
        CriteriaToSqliteConverter.convert(
            criteria=criteria,
            table='catalog',
            valid_columns=['regions'],
            valid_operators=[Operator.OVERLAPS],
            valid_directions=[],
            max_in_values=1,
        )

    with assert_raises(
        expected_exception=InvalidOperatorError,
        match=r'^Invalid operator specified <<<OVERLAPS>>>\. Valid operators are <<<IN>>>\.$',
    ):
        CriteriaToSqliteConverter.convert(
            criteria=criteria,
            table='catalog',
            valid_columns=['regions'],
            valid_operators=[Operator.IN],
            valid_directions=[],
        )


@mark.unit_testing
def test_sqlite_array_overlap_obeys_limits_and_allowlists_with_not_overlaps() -> None:
    """
    Test sqlite array overlap obeys limits and allowlists with not overlaps.
    """
    criteria = Criteria(filters=[Filter(field='regions', operator=Operator.NOT_OVERLAPS, value=['spain', 'andorra'])])

    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^CriteriaToSqliteConverter IN values for field <<<regions>>> exceeds maximum limit of <<<1>>>\.$',
    ):
        CriteriaToSqliteConverter.convert(
            criteria=criteria,
            table='catalog',
            valid_columns=['regions'],
            valid_operators=[Operator.NOT_OVERLAPS],
            valid_directions=[],
            max_in_values=1,
        )

    with assert_raises(
        expected_exception=InvalidOperatorError,
        match=r'^Invalid operator specified <<<NOT_OVERLAPS>>>\. Valid operators are <<<IN>>>\.$',
    ):
        CriteriaToSqliteConverter.convert(
            criteria=criteria,
            table='catalog',
            valid_columns=['regions'],
            valid_operators=[Operator.IN],
            valid_directions=[],
        )


@mark.unit_testing
def test_sqlite_overlap_with_pagination() -> None:
    """
    Test SQLite overlap generates a filter before ordering and pagination.
    """
    criteria = Criteria(filters=[Filter(field='regions', operator=Operator.OVERLAPS, value=['spain', 'andorra'])])
    page = criteria & Criteria(orders=[Order(field='name', direction=Direction.ASC)], page_size=2, page_number=1)
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=page,
        table='catalog',
        columns=['name'],
        valid_columns=['name', 'regions'],
        valid_operators=[Operator.OVERLAPS],
        valid_directions=[Direction.ASC],
    )

    assert 'CASE WHEN "regions" IS NULL THEN NULL ELSE EXISTS' in query
    assert 'FROM json_each("regions") AS stored JOIN json_each(:parameter_0) AS requested' in query
    assert 'stored.value = requested.value' in query
    assert query.endswith('ORDER BY "name" ASC LIMIT :limit_1 OFFSET :offset_2;')
    assert parameters == {'parameter_0': dumps(['spain', 'andorra']), 'limit_1': 2, 'offset_2': 0}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_sqlite_negated_overlap() -> None:
    """
    Test SQLite negated criteria generates a null-preserving overlap condition.
    """
    criteria = Criteria(filters=[Filter(field='regions', operator=Operator.OVERLAPS, value=['spain', 'andorra'])])
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=~criteria,
        table='catalog',
        columns=['name'],
        valid_columns=['name', 'regions'],
        valid_operators=[Operator.OVERLAPS],
        valid_directions=[],
    )

    assert 'WHERE NOT ((CASE WHEN "regions" IS NULL THEN NULL ELSE EXISTS' in query
    assert 'FROM json_each("regions") AS stored JOIN json_each(:parameter_0) AS requested' in query
    assert parameters == {'parameter_0': dumps(['spain', 'andorra'])}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_sqlite_not_overlap() -> None:
    """
    Test SQLite NOT_OVERLAPS generates a null-preserving overlap condition.
    """
    criteria = Criteria(filters=[Filter(field='regions', operator=Operator.NOT_OVERLAPS, value=['spain', 'andorra'])])
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=criteria,
        table='catalog',
        columns=['name'],
        valid_columns=['name', 'regions'],
        valid_operators=[Operator.NOT_OVERLAPS],
        valid_directions=[],
    )

    assert 'WHERE NOT ((CASE WHEN "regions" IS NULL THEN NULL ELSE EXISTS' in query
    assert 'FROM json_each("regions") AS stored JOIN json_each(:parameter_0) AS requested' in query
    assert parameters == {'parameter_0': dumps(['spain', 'andorra'])}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_non_string_like_value() -> None:
    """
    Test SQLite converter preserves a non-string value in a LIKE parameter.
    """
    criteria = Criteria(filters=[Filter(field='name', operator=Operator.LIKE, value=42)])
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=criteria,
        table='catalog',
        valid_columns=['name'],
        valid_operators=[Operator.LIKE],
        valid_directions=[],
    )

    assert '"name" LIKE :parameter_0' in query
    assert parameters == {'parameter_0': 42}


@mark.unit_testing
def test_sqlite_json_sort_with_filters_and_pagination() -> None:
    """
    Render JSON and ordinary sort fields with filters and pagination.
    """
    key = "provider.name's"
    path = '$."provider.name\'s"'
    criteria = Criteria(
        filters=[Filter(field='provider', operator=Operator.EQUAL, value='openai')],
        orders=[
            Order(field='provider', direction=Direction.ASC),
            Order(field='source', direction=Direction.DESC),
            Order(field='browser', direction=Direction.DESC),
        ],
        page_size=10,
        page_number=2,
    )

    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=criteria,
        table='events',
        columns_mapping={
            'provider': JsonField(column='metadata', key=key),
            'browser': JsonField(column='metadata', key='browser'),
            'source': 'channel',
        },
        valid_columns=['metadata', 'channel'],
        valid_operators=[Operator.EQUAL],
        valid_directions=[Direction.ASC, Direction.DESC],
    )

    assert query == 'SELECT * FROM "events" WHERE CASE WHEN json_type("metadata", :json_path_0) = \'text\' THEN json_extract("metadata", :json_path_0) END = :parameter_1 ORDER BY CASE WHEN json_type("metadata", :json_path_2) = \'text\' THEN json_extract("metadata", :json_path_2) END ASC, "channel" DESC, CASE WHEN json_type("metadata", :json_path_3) = \'text\' THEN json_extract("metadata", :json_path_3) END DESC LIMIT :limit_4 OFFSET :offset_5;'  # noqa: E501  # fmt: skip
    assert parameters == {
        'json_path_0': path,
        'parameter_1': 'openai',
        'json_path_2': path,
        'json_path_3': '$."browser"',
        'limit_4': 10,
        'offset_5': 10,
    }


@mark.unit_testing
def test_sqlite_json_sort_checks_backing_column_for_criteria_validation() -> None:
    """
    Check the backing JSON column when validating order fields.
    """
    criteria = Criteria(orders=[Order(field='provider', direction=Direction.ASC)])

    with assert_raises(
        expected_exception=InvalidColumnError,
        match=r'^Invalid column specified <<<metadata>>>\. Valid columns are <<<provider>>>\.$',
    ):
        CriteriaToSqliteConverter.convert(
            criteria=criteria,
            table='events',
            columns_mapping={'provider': JsonField(column='metadata', key='provider')},
            valid_columns=['provider'],
            valid_directions=[Direction.ASC],
            check_column_injection=False,
        )


@mark.unit_testing
def test_sqlite_json_sort_checks_direction_allowlist() -> None:
    """
    Reject an order direction that is not allowlisted.
    """
    criteria = Criteria(orders=[Order(field='provider', direction=Direction.ASC)])

    with assert_raises(
        expected_exception=InvalidDirectionError,
        match=r'^Invalid direction specified <<<ASC>>>\. Valid directions are <<<DESC>>>\.$',
    ):
        CriteriaToSqliteConverter.convert(
            criteria=criteria,
            table='events',
            columns_mapping={'provider': JsonField(column='metadata', key='provider')},
            valid_columns=['metadata'],
            valid_directions=[Direction.DESC],
        )


@mark.unit_testing
def test_sqlite_json_sort_without_criteria_validation() -> None:
    """
    Render a mapped JSON order when criteria validation is disabled.
    """
    criteria = Criteria(orders=[Order(field='provider', direction=Direction.ASC)])

    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=criteria,
        table='events',
        columns_mapping={'provider': JsonField(column='metadata', key='provider')},
        valid_columns=['metadata'],
        valid_directions=[Direction.ASC],
        check_criteria_injection=False,
    )

    assert query == 'SELECT * FROM "events" ORDER BY CASE WHEN json_type("metadata", :json_path_0) = \'text\' THEN json_extract("metadata", :json_path_0) END ASC;'  # noqa: E501  # fmt: skip
    assert parameters == {'json_path_0': '$."provider"'}


@mark.unit_testing
def test_sqlite_json_text_filters_in_composed_criteria() -> None:
    """
    Render a mapped JSON filter with ordinary filters, ordering, and pagination.
    """
    key = "provider.name's"
    path = '$."provider.name\'s"'
    provider = Criteria(filters=[Filter(field='provider', operator=Operator.EQUAL, value="O'Reilly")])
    source = Criteria(
        filters=[Filter(field='source', operator=Operator.EQUAL, value='web')],
        orders=[Order(field='source', direction=Direction.ASC)],
        page_size=10,
        page_number=2,
    )
    excluded = Criteria(filters=[Filter(field='provider', operator=Operator.IN, value=['openai', 'local'])])

    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=(provider | source) & ~excluded,
        table='events',
        columns_mapping={'source': 'channel', 'provider': JsonField(column='metadata', key=key)},
        valid_columns=['metadata', 'channel'],
        valid_operators=[Operator.EQUAL, Operator.IN],
        valid_directions=[Direction.ASC],
    )

    assert query == 'SELECT * FROM "events" WHERE ((CASE WHEN json_type("metadata", :json_path_0) = \'text\' THEN json_extract("metadata", :json_path_0) END = :parameter_1 OR "channel" = :parameter_2) AND NOT (CASE WHEN json_type("metadata", :json_path_3) = \'text\' THEN json_extract("metadata", :json_path_3) END IN (:parameter_4, :parameter_5))) ORDER BY "channel" ASC LIMIT :limit_6 OFFSET :offset_7;'  # noqa: E501  # fmt: skip
    assert parameters == {
        'json_path_0': path,
        'parameter_1': "O'Reilly",
        'parameter_2': 'web',
        'json_path_3': path,
        'parameter_4': 'openai',
        'parameter_5': 'local',
        'limit_6': 10,
        'offset_7': 10,
    }


@mark.unit_testing
def test_sqlite_json_filter_requires_backing_column_for_column_validation() -> None:
    """
    Check the backing JSON column when validating mapped columns.
    """
    criteria = Criteria(filters=[Filter(field='provider', operator=Operator.EQUAL, value='openai')])

    with assert_raises(
        expected_exception=InvalidColumnError,
        match=r'^Invalid column specified <<<metadata>>>\. Valid columns are <<<provider>>>\.$',
    ):
        CriteriaToSqliteConverter.convert(
            criteria=criteria,
            table='events',
            columns_mapping={'provider': JsonField(column='metadata', key='provider')},
            valid_columns=['provider'],
            valid_operators=[Operator.EQUAL],
            check_criteria_injection=False,
        )


@mark.unit_testing
def test_sqlite_json_filter_requires_backing_column_for_criteria_validation() -> None:
    """
    Check the backing JSON column when validating criteria fields.
    """
    criteria = Criteria(filters=[Filter(field='provider', operator=Operator.EQUAL, value='openai')])

    with assert_raises(
        expected_exception=InvalidColumnError,
        match=r'^Invalid column specified <<<metadata>>>\. Valid columns are <<<provider>>>\.$',
    ):
        CriteriaToSqliteConverter.convert(
            criteria=criteria,
            table='events',
            columns_mapping={'provider': JsonField(column='metadata', key='provider')},
            valid_columns=['provider'],
            valid_operators=[Operator.EQUAL],
            check_column_injection=False,
        )


@mark.unit_testing
def test_sqlite_json_filter_treats_dotted_keys_as_literal() -> None:
    """
    Bind the key with punctuation as one quoted JSON path segment.
    """
    key = "provider.name's"
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=Criteria(filters=[Filter(field='provider', operator=Operator.EQUAL, value='openai')]),
        table='events',
        columns=['id'],
        columns_mapping={'provider': JsonField(column='metadata', key=key)},
        valid_columns=['id', 'metadata'],
        valid_operators=[Operator.EQUAL],
    )

    assert query == 'SELECT "id" FROM "events" WHERE CASE WHEN json_type("metadata", :json_path_0) = \'text\' THEN json_extract("metadata", :json_path_0) END = :parameter_1;'  # noqa: E501  # fmt: skip
    assert parameters == {'json_path_0': '$."provider.name\'s"', 'parameter_1': 'openai'}


@mark.unit_testing
def test_sqlite_json_filter_uses_the_operator_allowlist() -> None:
    """
    Apply the same operator allowlist to JSON-backed filters.
    """
    criteria = Criteria(filters=[Filter(field='provider', operator=Operator.GREATER, value='a')])

    with assert_raises(expected_exception=InvalidOperatorError, match='Invalid operator specified <<<GREATER>>>'):
        CriteriaToSqliteConverter.convert(
            criteria=criteria,
            table='events',
            columns_mapping={'provider': JsonField(column='metadata', key='provider')},
            valid_columns=['metadata'],
            valid_operators=[Operator.EQUAL],
        )


@mark.unit_testing
def test_sqlite_json_filter_renders_inequality_for_text() -> None:
    """
    Render inequality against the text-only JSON expression.
    """
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=Criteria(filters=[Filter(field='provider', operator=Operator.NOT_EQUAL, value='openai')]),
        table='events',
        columns_mapping={'provider': JsonField(column='metadata', key='provider')},
        valid_columns=['metadata'],
        valid_operators=[Operator.NOT_EQUAL],
    )

    assert query == 'SELECT * FROM "events" WHERE CASE WHEN json_type("metadata", :json_path_0) = \'text\' THEN json_extract("metadata", :json_path_0) END != :parameter_1;'  # noqa: E501  # fmt: skip
    assert parameters == {'json_path_0': '$."provider"', 'parameter_1': 'openai'}


@mark.unit_testing
def test_sqlite_json_filter_binds_each_not_in_value() -> None:
    """
    Bind the JSON path and each value in the exclusion list.
    """
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=Criteria(filters=[Filter(field='provider', operator=Operator.NOT_IN, value=('chrome', 'true'))]),
        table='events',
        columns_mapping={'provider': JsonField(column='metadata', key='provider')},
        valid_columns=['metadata'],
        valid_operators=[Operator.NOT_IN],
    )

    assert query == 'SELECT * FROM "events" WHERE CASE WHEN json_type("metadata", :json_path_0) = \'text\' THEN json_extract("metadata", :json_path_0) END NOT IN (:parameter_1, :parameter_2);'  # noqa: E501  # fmt: skip
    assert parameters == {'json_path_0': '$."provider"', 'parameter_1': 'chrome', 'parameter_2': 'true'}


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_field_reference_and_equal() -> None:
    """
    Test that the converter uses a mapped reference for equality and binds the literal.
    """
    comparison = CriteriaMother.with_filters(
        filters=[Filter(field='completed', operator=Operator.EQUAL, value=FieldReference(field='deadline'))],
    )
    status = CriteriaMother.with_filters(filters=[Filter(field='status', operator=Operator.EQUAL, value='deadline')])

    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=comparison & status,
        table='tasks',
        columns_mapping={'completed': 'completed_datetime', 'deadline': 'due_datetime'},
        valid_columns=['completed_datetime', 'due_datetime', 'status'],
        valid_operators=[Operator.EQUAL],
    )

    assert query == 'SELECT * FROM "tasks" WHERE ("completed_datetime" = "due_datetime" AND "status" = :parameter_0);'
    assert parameters == {'parameter_0': 'deadline'}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_field_reference_and_not_equal() -> None:
    """
    Test that the converter uses a mapped reference for inequality and binds the literal.
    """
    comparison = CriteriaMother.with_filters(
        filters=[Filter(field='completed', operator=Operator.NOT_EQUAL, value=FieldReference(field='deadline'))],
    )
    status = CriteriaMother.with_filters(filters=[Filter(field='status', operator=Operator.EQUAL, value='deadline')])

    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=comparison & status,
        table='tasks',
        columns_mapping={'completed': 'completed_datetime', 'deadline': 'due_datetime'},
        valid_columns=['completed_datetime', 'due_datetime', 'status'],
        valid_operators=[Operator.NOT_EQUAL, Operator.EQUAL],
    )

    assert query == 'SELECT * FROM "tasks" WHERE ("completed_datetime" != "due_datetime" AND "status" = :parameter_0);'
    assert parameters == {'parameter_0': 'deadline'}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_field_reference_and_greater() -> None:
    """
    Test that the converter uses a mapped reference for a greater-than comparison and binds the literal.
    """
    comparison = CriteriaMother.with_filters(
        filters=[Filter(field='completed', operator=Operator.GREATER, value=FieldReference(field='deadline'))],
    )
    status = CriteriaMother.with_filters(filters=[Filter(field='status', operator=Operator.EQUAL, value='deadline')])

    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=comparison & status,
        table='tasks',
        columns_mapping={'completed': 'completed_datetime', 'deadline': 'due_datetime'},
        valid_columns=['completed_datetime', 'due_datetime', 'status'],
        valid_operators=[Operator.GREATER, Operator.EQUAL],
    )

    assert query == 'SELECT * FROM "tasks" WHERE ("completed_datetime" > "due_datetime" AND "status" = :parameter_0);'
    assert parameters == {'parameter_0': 'deadline'}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_field_reference_and_greater_or_equal() -> None:
    """
    Test that the converter uses a mapped reference for an inclusive greater-than comparison and binds the literal.
    """
    comparison = CriteriaMother.with_filters(
        filters=[Filter(field='completed', operator=Operator.GREATER_OR_EQUAL, value=FieldReference(field='deadline'))],
    )
    status = CriteriaMother.with_filters(filters=[Filter(field='status', operator=Operator.EQUAL, value='deadline')])

    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=comparison & status,
        table='tasks',
        columns_mapping={'completed': 'completed_datetime', 'deadline': 'due_datetime'},
        valid_columns=['completed_datetime', 'due_datetime', 'status'],
        valid_operators=[Operator.GREATER_OR_EQUAL, Operator.EQUAL],
    )

    assert query == 'SELECT * FROM "tasks" WHERE ("completed_datetime" >= "due_datetime" AND "status" = :parameter_0);'
    assert parameters == {'parameter_0': 'deadline'}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_field_reference_and_less() -> None:
    """
    Test that the converter uses a mapped reference for a less-than comparison and binds the literal.
    """
    comparison = CriteriaMother.with_filters(
        filters=[Filter(field='completed', operator=Operator.LESS, value=FieldReference(field='deadline'))],
    )
    status = CriteriaMother.with_filters(filters=[Filter(field='status', operator=Operator.EQUAL, value='deadline')])

    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=comparison & status,
        table='tasks',
        columns_mapping={'completed': 'completed_datetime', 'deadline': 'due_datetime'},
        valid_columns=['completed_datetime', 'due_datetime', 'status'],
        valid_operators=[Operator.LESS, Operator.EQUAL],
    )

    assert query == 'SELECT * FROM "tasks" WHERE ("completed_datetime" < "due_datetime" AND "status" = :parameter_0);'
    assert parameters == {'parameter_0': 'deadline'}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_field_reference_and_less_or_equal() -> None:
    """
    Test that the converter uses a mapped reference for an inclusive less-than comparison and binds the literal.
    """
    comparison = CriteriaMother.with_filters(
        filters=[Filter(field='completed', operator=Operator.LESS_OR_EQUAL, value=FieldReference(field='deadline'))],
    )
    status = CriteriaMother.with_filters(filters=[Filter(field='status', operator=Operator.EQUAL, value='deadline')])

    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=comparison & status,
        table='tasks',
        columns_mapping={'completed': 'completed_datetime', 'deadline': 'due_datetime'},
        valid_columns=['completed_datetime', 'due_datetime', 'status'],
        valid_operators=[Operator.LESS_OR_EQUAL, Operator.EQUAL],
    )

    assert query == 'SELECT * FROM "tasks" WHERE ("completed_datetime" <= "due_datetime" AND "status" = :parameter_0);'
    assert parameters == {'parameter_0': 'deadline'}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_field_reference_and_like() -> None:
    """
    Test that LIKE escapes wildcard characters from the referenced column.
    """
    criteria = CriteriaMother.with_filters(
        filters=[Filter(field='content', operator=Operator.LIKE, value=FieldReference(field='needle'))],
    )

    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=criteria,
        table='tasks',
        valid_columns=['content', 'needle'],
        valid_operators=[Operator.LIKE],
    )

    assert query == """SELECT * FROM "tasks" WHERE "content" LIKE REPLACE(REPLACE(REPLACE("needle", '!', '!!'), CHAR(37), '!' || CHAR(37)), '_', '!_') ESCAPE '!';"""  # noqa: E501  # fmt: skip
    assert parameters == {}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_field_reference_and_not_like() -> None:
    """
    Test that NOT_LIKE escapes wildcard characters from the referenced column.
    """
    criteria = CriteriaMother.with_filters(
        filters=[Filter(field='content', operator=Operator.NOT_LIKE, value=FieldReference(field='needle'))],
    )

    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=criteria,
        table='tasks',
        valid_columns=['content', 'needle'],
        valid_operators=[Operator.NOT_LIKE],
    )

    assert query == """SELECT * FROM "tasks" WHERE "content" NOT LIKE REPLACE(REPLACE(REPLACE("needle", '!', '!!'), CHAR(37), '!' || CHAR(37)), '_', '!_') ESCAPE '!';"""  # noqa: E501  # fmt: skip
    assert parameters == {}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_field_reference_and_contains() -> None:
    """
    Test that CONTAINS escapes wildcard characters from the referenced column.
    """
    criteria = CriteriaMother.with_filters(
        filters=[Filter(field='content', operator=Operator.CONTAINS, value=FieldReference(field='needle'))],
    )

    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=criteria,
        table='tasks',
        valid_columns=['content', 'needle'],
        valid_operators=[Operator.CONTAINS],
    )

    assert query == """SELECT * FROM "tasks" WHERE "content" LIKE CHAR(37) || REPLACE(REPLACE(REPLACE("needle", '!', '!!'), CHAR(37), '!' || CHAR(37)), '_', '!_') || CHAR(37) ESCAPE '!';"""  # noqa: E501  # fmt: skip
    assert parameters == {}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_field_reference_and_not_contains() -> None:
    """
    Test that NOT_CONTAINS escapes wildcard characters from the referenced column.
    """
    criteria = CriteriaMother.with_filters(
        filters=[Filter(field='content', operator=Operator.NOT_CONTAINS, value=FieldReference(field='needle'))],
    )

    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=criteria,
        table='tasks',
        valid_columns=['content', 'needle'],
        valid_operators=[Operator.NOT_CONTAINS],
    )

    assert query == """SELECT * FROM "tasks" WHERE "content" NOT LIKE CHAR(37) || REPLACE(REPLACE(REPLACE("needle", '!', '!!'), CHAR(37), '!' || CHAR(37)), '_', '!_') || CHAR(37) ESCAPE '!';"""  # noqa: E501  # fmt: skip
    assert parameters == {}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_field_reference_and_starts_with() -> None:
    """
    Test that STARTS_WITH escapes wildcard characters from the referenced column.
    """
    criteria = CriteriaMother.with_filters(
        filters=[Filter(field='content', operator=Operator.STARTS_WITH, value=FieldReference(field='needle'))],
    )

    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=criteria,
        table='tasks',
        valid_columns=['content', 'needle'],
        valid_operators=[Operator.STARTS_WITH],
    )

    assert query == """SELECT * FROM "tasks" WHERE "content" LIKE REPLACE(REPLACE(REPLACE("needle", '!', '!!'), CHAR(37), '!' || CHAR(37)), '_', '!_') || CHAR(37) ESCAPE '!';"""  # noqa: E501  # fmt: skip
    assert parameters == {}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_field_reference_and_not_starts_with() -> None:
    """
    Test that NOT_STARTS_WITH escapes wildcard characters from the referenced column.
    """
    criteria = CriteriaMother.with_filters(
        filters=[Filter(field='content', operator=Operator.NOT_STARTS_WITH, value=FieldReference(field='needle'))],
    )

    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=criteria,
        table='tasks',
        valid_columns=['content', 'needle'],
        valid_operators=[Operator.NOT_STARTS_WITH],
    )

    assert query == """SELECT * FROM "tasks" WHERE "content" NOT LIKE REPLACE(REPLACE(REPLACE("needle", '!', '!!'), CHAR(37), '!' || CHAR(37)), '_', '!_') || CHAR(37) ESCAPE '!';"""  # noqa: E501  # fmt: skip
    assert parameters == {}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_field_reference_and_ends_with() -> None:
    """
    Test that ENDS_WITH escapes wildcard characters from the referenced column.
    """
    criteria = CriteriaMother.with_filters(
        filters=[Filter(field='content', operator=Operator.ENDS_WITH, value=FieldReference(field='needle'))],
    )

    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=criteria,
        table='tasks',
        valid_columns=['content', 'needle'],
        valid_operators=[Operator.ENDS_WITH],
    )

    assert query == """SELECT * FROM "tasks" WHERE "content" LIKE CHAR(37) || REPLACE(REPLACE(REPLACE("needle", '!', '!!'), CHAR(37), '!' || CHAR(37)), '_', '!_') ESCAPE '!';"""  # noqa: E501  # fmt: skip
    assert parameters == {}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_field_reference_and_not_ends_with() -> None:
    """
    Test that NOT_ENDS_WITH escapes wildcard characters from the referenced column.
    """
    criteria = CriteriaMother.with_filters(
        filters=[Filter(field='content', operator=Operator.NOT_ENDS_WITH, value=FieldReference(field='needle'))],
    )

    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=criteria,
        table='tasks',
        valid_columns=['content', 'needle'],
        valid_operators=[Operator.NOT_ENDS_WITH],
    )

    assert query == """SELECT * FROM "tasks" WHERE "content" NOT LIKE CHAR(37) || REPLACE(REPLACE(REPLACE("needle", '!', '!!'), CHAR(37), '!' || CHAR(37)), '_', '!_') ESCAPE '!';"""  # noqa: E501  # fmt: skip
    assert parameters == {}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_field_reference_and_between() -> None:
    """
    Test that BETWEEN reads the lower bound from a mapped column and binds the upper bound.
    """
    criteria = CriteriaMother.with_filters(
        filters=[
            Filter(field='points', operator=Operator.BETWEEN, value=[FieldReference(field='target'), 10]),
            Filter(field='limit', operator=Operator.EQUAL, value=30),
        ],
    )

    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=criteria,
        table='tasks',
        columns_mapping={'target': 'target_points', 'limit': 'max_points'},
        valid_columns=['points', 'target_points', 'max_points'],
        valid_operators=[Operator.BETWEEN, Operator.EQUAL],
    )

    assert query == 'SELECT * FROM "tasks" WHERE "points" BETWEEN "target_points" AND :parameter_0 AND "max_points" = :parameter_1;'  # noqa: E501  # fmt: skip
    assert parameters == {'parameter_0': 10, 'parameter_1': 30}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_field_reference_and_not_between() -> None:
    """
    Test that NOT BETWEEN binds the lower bound and reads the upper bound from a mapped column.
    """
    criteria = CriteriaMother.with_filters(
        filters=[
            Filter(field='points', operator=Operator.NOT_BETWEEN, value=[10, FieldReference(field='target')]),
            Filter(field='limit', operator=Operator.EQUAL, value=30),
        ],
    )

    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=criteria,
        table='tasks',
        columns_mapping={'target': 'target_points', 'limit': 'max_points'},
        valid_columns=['points', 'target_points', 'max_points'],
        valid_operators=[Operator.NOT_BETWEEN, Operator.EQUAL],
    )

    assert query == 'SELECT * FROM "tasks" WHERE "points" NOT BETWEEN :parameter_0 AND "target_points" AND "max_points" = :parameter_1;'  # noqa: E501  # fmt: skip
    assert parameters == {'parameter_0': 10, 'parameter_1': 30}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_field_reference_and_in() -> None:
    """
    Test that IN preserves literal binding order around a mapped field reference.
    """
    criteria = CriteriaMother.with_filters(
        filters=[
            Filter(field='points', operator=Operator.IN, value=[10, FieldReference(field='target'), 20]),
            Filter(field='limit', operator=Operator.EQUAL, value=30),
        ],
    )

    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=criteria,
        table='tasks',
        columns_mapping={'target': 'target_points', 'limit': 'max_points'},
        valid_columns=['points', 'target_points', 'max_points'],
        valid_operators=[Operator.IN, Operator.EQUAL],
    )

    assert query == 'SELECT * FROM "tasks" WHERE "points" IN (:parameter_0, "target_points", :parameter_1) AND "max_points" = :parameter_2;'  # noqa: E501  # fmt: skip
    assert parameters == {'parameter_0': 10, 'parameter_1': 20, 'parameter_2': 30}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_field_reference_and_not_in() -> None:
    """
    Test that NOT IN renders a standalone field reference as the sole candidate.
    """
    criteria = CriteriaMother.with_filters(
        filters=[
            Filter(field='points', operator=Operator.NOT_IN, value=FieldReference(field='target')),
            Filter(field='limit', operator=Operator.EQUAL, value=30),
        ],
    )

    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=criteria,
        table='tasks',
        columns_mapping={'target': 'target_points', 'limit': 'max_points'},
        valid_columns=['points', 'target_points', 'max_points'],
        valid_operators=[Operator.NOT_IN, Operator.EQUAL],
    )

    assert query == 'SELECT * FROM "tasks" WHERE "points" NOT IN ("target_points") AND "max_points" = :parameter_0;'
    assert parameters == {'parameter_0': 30}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_field_reference_and_overlaps() -> None:
    """
    Test that OVERLAPS compares two array columns and preserves nulls.
    """
    criteria = CriteriaMother.with_filters(
        filters=[Filter(field='tags', operator=Operator.OVERLAPS, value=FieldReference(field='wanted'))],
    )

    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=criteria,
        table='tasks',
        valid_columns=['tags', 'wanted'],
        valid_operators=[Operator.OVERLAPS],
    )

    assert query == """SELECT * FROM "tasks" WHERE (CASE WHEN "tags" IS NULL OR "wanted" IS NULL THEN NULL ELSE EXISTS (SELECT 1 FROM (SELECT "tags" AS left_array, "wanted" AS right_array) AS operands JOIN json_each(operands.left_array) AS stored JOIN json_each(operands.right_array) AS requested ON stored.value = requested.value AND (stored.type = requested.type OR (stored.type IN ('integer', 'real') AND requested.type IN ('integer', 'real')))) END);"""  # noqa: E501  # fmt: skip
    assert parameters == {}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_field_reference_and_not_overlaps() -> None:
    """
    Test that NOT_OVERLAPS compares two array columns and preserves nulls.
    """
    criteria = CriteriaMother.with_filters(
        filters=[Filter(field='tags', operator=Operator.NOT_OVERLAPS, value=FieldReference(field='wanted'))],
    )

    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=criteria,
        table='tasks',
        valid_columns=['tags', 'wanted'],
        valid_operators=[Operator.NOT_OVERLAPS],
    )

    assert query == """SELECT * FROM "tasks" WHERE NOT ((CASE WHEN "tags" IS NULL OR "wanted" IS NULL THEN NULL ELSE EXISTS (SELECT 1 FROM (SELECT "tags" AS left_array, "wanted" AS right_array) AS operands JOIN json_each(operands.left_array) AS stored JOIN json_each(operands.right_array) AS requested ON stored.value = requested.value AND (stored.type = requested.type OR (stored.type IN ('integer', 'real') AND requested.type IN ('integer', 'real')))) END));"""  # noqa: E501  # fmt: skip
    assert parameters == {}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_rejects_json_left_operand_with_field_reference() -> None:
    """
    Test that a field reference comparison requires a SQL column as its left operand.
    """
    criteria = CriteriaMother.with_filters(
        filters=[
            Filter(field='completed_datetime', operator=Operator.GREATER, value=FieldReference(field='due_datetime'))
        ],
    )

    with assert_raises(
        expected_exception=IntegrityError, match=r'^FieldReference comparisons require ordinary SQL columns\.$'
    ):
        CriteriaToSqliteConverter.convert(
            criteria=criteria,
            table='tasks',
            columns_mapping={'completed_datetime': JsonField(column='metadata', key='completed_datetime')},
            valid_columns=['completed_datetime', 'due_datetime', 'metadata'],
            valid_operators=[Operator.GREATER],
        )


@mark.unit_testing
def test_criteria_to_sqlite_converter_rejects_json_right_operand_with_field_reference() -> None:
    """
    Test that a field reference comparison requires a SQL column as its right operand.
    """
    criteria = CriteriaMother.with_filters(
        filters=[
            Filter(field='completed_datetime', operator=Operator.GREATER, value=FieldReference(field='due_datetime'))
        ],
    )

    with assert_raises(
        expected_exception=IntegrityError, match=r'^FieldReference comparisons require ordinary SQL columns\.$'
    ):
        CriteriaToSqliteConverter.convert(
            criteria=criteria,
            table='tasks',
            columns_mapping={'due_datetime': JsonField(column='metadata', key='due_datetime')},
            valid_columns=['completed_datetime', 'due_datetime', 'metadata'],
            valid_operators=[Operator.GREATER],
        )


@mark.unit_testing
def test_criteria_to_sqlite_converter_rejects_disallowed_field_reference_in_nested_criteria() -> None:
    """
    Test that nested criteria validate mapped field references against the column allowlist.
    """
    comparison = CriteriaMother.with_filters(
        filters=[Filter(field='completed_datetime', operator=Operator.GREATER, value=FieldReference(field='deadline'))],
    )

    with assert_raises(
        expected_exception=InvalidColumnError,
        match=r'^Invalid column specified <<<due_datetime>>>\. Valid columns are <<<completed_datetime, deadline>>>\.$',
    ):
        CriteriaToSqliteConverter.convert(
            criteria=~comparison,
            table='tasks',
            columns_mapping={'deadline': 'due_datetime'},
            check_column_injection=False,
            valid_columns=['completed_datetime', 'deadline'],
            valid_operators=[Operator.GREATER],
        )


@mark.unit_testing
def test_criteria_to_sqlite_converter_rejects_field_reference_exceeding_membership_limit() -> None:
    """
    Test that a standalone field reference counts as one membership operand.
    """
    criteria = CriteriaMother.with_filters(
        filters=[Filter(field='points', operator=Operator.IN, value=FieldReference(field='maximum'))],
    )

    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^CriteriaToSqliteConverter IN values for field <<<points>>> exceeds maximum limit of <<<0>>>\.$',
    ):
        CriteriaToSqliteConverter.convert(criteria=criteria, table='tasks', max_in_values=0)


@mark.unit_testing
def test_criteria_to_sqlite_converter_rejects_disallowed_field_reference_in_membership_list() -> None:
    """
    Test that a mapped field reference in a membership list must pass the column allowlist.
    """
    criteria = CriteriaMother.with_filters(
        filters=[Filter(field='points', operator=Operator.IN, value=[10, FieldReference(field='maximum')])],
    )

    with assert_raises(
        expected_exception=InvalidColumnError,
        match=r'^Invalid column specified <<<max_points>>>\. Valid columns are <<<points, maximum>>>\.$',
    ):
        CriteriaToSqliteConverter.convert(
            criteria=criteria,
            table='tasks',
            columns_mapping={'maximum': 'max_points'},
            check_column_injection=False,
            valid_columns=['points', 'maximum'],
            valid_operators=[Operator.IN],
        )


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_case_insensitive_contains() -> None:
    """
    Test that CONTAINS renders a literal substring comparison.
    """
    criteria = CriteriaMother.with_filters(
        filters=[Filter(field='sample', operator=Operator.CONTAINS, value='MaC%_!', ignore_case=True)],
    )

    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=criteria,
        table='samples',
        valid_columns=['sample'],
        valid_operators=[Operator.CONTAINS],
    )

    assert query == 'SELECT * FROM "samples" WHERE INSTR((LOWER("sample") COLLATE BINARY), (LOWER(:parameter_0) COLLATE BINARY)) > 0;'  # noqa: E501  # fmt: skip
    assert parameters == {'parameter_0': 'MaC%_!'}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_case_insensitive_not_contains() -> None:
    """
    Test that NOT_CONTAINS renders the negated literal substring comparison.
    """
    criteria = CriteriaMother.with_filters(
        filters=[Filter(field='sample', operator=Operator.NOT_CONTAINS, value='MaC%_!', ignore_case=True)],
    )

    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=criteria,
        table='samples',
        valid_columns=['sample'],
        valid_operators=[Operator.NOT_CONTAINS],
    )

    assert query == 'SELECT * FROM "samples" WHERE INSTR((LOWER("sample") COLLATE BINARY), (LOWER(:parameter_0) COLLATE BINARY)) = 0;'  # noqa: E501  # fmt: skip
    assert parameters == {'parameter_0': 'MaC%_!'}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_case_insensitive_starts_with() -> None:
    """
    Test that STARTS_WITH checks for a match at the first character.
    """
    criteria = CriteriaMother.with_filters(
        filters=[Filter(field='sample', operator=Operator.STARTS_WITH, value='MaC%_!', ignore_case=True)],
    )

    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=criteria,
        table='samples',
        valid_columns=['sample'],
        valid_operators=[Operator.STARTS_WITH],
    )

    assert query == 'SELECT * FROM "samples" WHERE INSTR((LOWER("sample") COLLATE BINARY), (LOWER(:parameter_0) COLLATE BINARY)) = 1;'  # noqa: E501  # fmt: skip
    assert parameters == {'parameter_0': 'MaC%_!'}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_case_insensitive_not_starts_with() -> None:
    """
    Test that NOT_STARTS_WITH checks that the match is absent from the first character.
    """
    criteria = CriteriaMother.with_filters(
        filters=[Filter(field='sample', operator=Operator.NOT_STARTS_WITH, value='MaC%_!', ignore_case=True)],
    )

    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=criteria,
        table='samples',
        valid_columns=['sample'],
        valid_operators=[Operator.NOT_STARTS_WITH],
    )

    assert query == 'SELECT * FROM "samples" WHERE INSTR((LOWER("sample") COLLATE BINARY), (LOWER(:parameter_0) COLLATE BINARY)) != 1;'  # noqa: E501  # fmt: skip
    assert parameters == {'parameter_0': 'MaC%_!'}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_case_insensitive_ends_with() -> None:
    """
    Test that ENDS_WITH compares the literal suffix using byte lengths.
    """
    criteria = CriteriaMother.with_filters(
        filters=[Filter(field='sample', operator=Operator.ENDS_WITH, value='MaC%_!\\', ignore_case=True)],
    )

    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=criteria,
        table='samples',
        valid_columns=['sample'],
        valid_operators=[Operator.ENDS_WITH],
    )

    assert query == 'SELECT * FROM "samples" WHERE SUBSTR(CAST((LOWER("sample") COLLATE BINARY) AS BLOB), MAX(1, LENGTH(CAST((LOWER("sample") COLLATE BINARY) AS BLOB)) - LENGTH(CAST((LOWER(:parameter_0) COLLATE BINARY) AS BLOB)) + 1)) = CAST((LOWER(:parameter_0) COLLATE BINARY) AS BLOB);'  # noqa: E501  # fmt: skip
    assert parameters == {'parameter_0': 'MaC%_!\\'}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_case_insensitive_not_ends_with() -> None:
    """
    Test that NOT_ENDS_WITH negates the suffix comparison using byte lengths.
    """
    criteria = CriteriaMother.with_filters(
        filters=[Filter(field='sample', operator=Operator.NOT_ENDS_WITH, value='MaC%_!\\', ignore_case=True)],
    )

    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=criteria,
        table='samples',
        valid_columns=['sample'],
        valid_operators=[Operator.NOT_ENDS_WITH],
    )

    assert query == 'SELECT * FROM "samples" WHERE SUBSTR(CAST((LOWER("sample") COLLATE BINARY) AS BLOB), MAX(1, LENGTH(CAST((LOWER("sample") COLLATE BINARY) AS BLOB)) - LENGTH(CAST((LOWER(:parameter_0) COLLATE BINARY) AS BLOB)) + 1)) != CAST((LOWER(:parameter_0) COLLATE BINARY) AS BLOB);'  # noqa: E501  # fmt: skip
    assert parameters == {'parameter_0': 'MaC%_!\\'}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_case_insensitive_equal() -> None:
    """
    Test that EQUAL compares two lowercase strings with binary collation.
    """
    criteria = CriteriaMother.with_filters(
        filters=[Filter(field='sample', operator=Operator.EQUAL, value='MaC%_!', ignore_case=True)],
    )

    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=criteria,
        table='samples',
        valid_columns=['sample'],
        valid_operators=[Operator.EQUAL],
    )

    assert query == 'SELECT * FROM "samples" WHERE (LOWER("sample") COLLATE BINARY) = (LOWER(:parameter_0) COLLATE BINARY);'  # noqa: E501  # fmt: skip
    assert parameters == {'parameter_0': 'MaC%_!'}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_case_insensitive_not_equal() -> None:
    """
    Test that NOT_EQUAL compares two lowercase strings with binary collation.
    """
    criteria = CriteriaMother.with_filters(
        filters=[Filter(field='sample', operator=Operator.NOT_EQUAL, value='MaC%_!', ignore_case=True)],
    )

    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=criteria,
        table='samples',
        valid_columns=['sample'],
        valid_operators=[Operator.NOT_EQUAL],
    )

    assert query == 'SELECT * FROM "samples" WHERE (LOWER("sample") COLLATE BINARY) != (LOWER(:parameter_0) COLLATE BINARY);'  # noqa: E501  # fmt: skip
    assert parameters == {'parameter_0': 'MaC%_!'}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_case_insensitive_in() -> None:
    """
    Test that IN compares folded whole strings with binary collation.
    """
    criteria = CriteriaMother.with_filters(
        filters=[Filter(field='sample', operator=Operator.IN, value=['MaC', 'TeSt'], ignore_case=True)],
    )

    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=criteria,
        table='samples',
        valid_columns=['sample'],
        valid_operators=[Operator.IN],
    )

    assert query == 'SELECT * FROM "samples" WHERE (LOWER("sample") COLLATE BINARY) IN ((LOWER(:parameter_0) COLLATE BINARY), (LOWER(:parameter_1) COLLATE BINARY));'  # noqa: E501  # fmt: skip
    assert parameters == {'parameter_0': 'MaC', 'parameter_1': 'TeSt'}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_case_insensitive_not_in() -> None:
    """
    Test that NOT_IN negates membership with binary collation.
    """
    criteria = CriteriaMother.with_filters(
        filters=[Filter(field='sample', operator=Operator.NOT_IN, value=['MaC', 'TeSt'], ignore_case=True)],
    )

    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=criteria,
        table='samples',
        valid_columns=['sample'],
        valid_operators=[Operator.NOT_IN],
    )

    assert query == 'SELECT * FROM "samples" WHERE (LOWER("sample") COLLATE BINARY) NOT IN ((LOWER(:parameter_0) COLLATE BINARY), (LOWER(:parameter_1) COLLATE BINARY));'  # noqa: E501  # fmt: skip
    assert parameters == {'parameter_0': 'MaC', 'parameter_1': 'TeSt'}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_case_insensitive_overlaps() -> None:
    """
    Test that OVERLAPS compares string elements and keeps the literal string null bound.
    """
    criteria = CriteriaMother.with_filters(
        filters=[Filter(field='tags', operator=Operator.OVERLAPS, value=['urgent', 'null'], ignore_case=True)],
    )

    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=criteria,
        table='samples',
        columns_mapping={'tags': 'value'},
        valid_columns=['value'],
        valid_operators=[Operator.OVERLAPS],
    )

    assert query == 'SELECT * FROM "samples" WHERE (CASE WHEN json_type("value") = \'array\' THEN EXISTS (SELECT 1 FROM (SELECT "value" AS source_array) AS operands JOIN json_each(operands.source_array) AS stored JOIN json_each(:parameter_0) AS requested ON stored.type = \'text\' AND (LOWER(stored.value) COLLATE BINARY) = (LOWER(requested.value) COLLATE BINARY)) END);'  # noqa: E501  # fmt: skip
    assert parameters == {'parameter_0': dumps(['urgent', 'null'])}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_case_insensitive_not_overlaps() -> None:
    """
    Test that NOT_OVERLAPS negates the string comparison and preserves the array guard.
    """
    criteria = CriteriaMother.with_filters(
        filters=[Filter(field='tags', operator=Operator.NOT_OVERLAPS, value=['urgent', '42'], ignore_case=True)],
    )

    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=criteria,
        table='samples',
        columns_mapping={'tags': 'value'},
        valid_columns=['value'],
        valid_operators=[Operator.NOT_OVERLAPS],
    )

    assert query == 'SELECT * FROM "samples" WHERE NOT ((CASE WHEN json_type("value") = \'array\' THEN EXISTS (SELECT 1 FROM (SELECT "value" AS source_array) AS operands JOIN json_each(operands.source_array) AS stored JOIN json_each(:parameter_0) AS requested ON stored.type = \'text\' AND (LOWER(stored.value) COLLATE BINARY) = (LOWER(requested.value) COLLATE BINARY)) END));'  # noqa: E501  # fmt: skip
    assert parameters == {'parameter_0': dumps(['urgent', '42'])}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_rejects_case_insensitive_overlap_on_a_json_field() -> None:
    """
    Test that case-insensitive array overlap requires an array column.
    """
    criteria = CriteriaMother.with_filters(
        filters=[Filter(field='tags', operator=Operator.OVERLAPS, value=['Urgent'], ignore_case=True)],
    )

    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^Array overlap with ignore_case requires an ordinary SQL column\.$',
    ):
        CriteriaToSqliteConverter.convert(
            criteria=criteria,
            table='samples',
            columns_mapping={'tags': JsonField(column='metadata', key='tags')},
            valid_columns=['metadata'],
            valid_operators=[Operator.OVERLAPS],
        )


@mark.unit_testing
def test_criteria_to_sqlite_converter_rejects_overlap_on_a_json_field() -> None:
    """
    Test that array overlap requires an array column instead of a JSON text field.
    """
    criteria = CriteriaMother.with_filters(
        filters=[Filter(field='tags', operator=Operator.OVERLAPS, value=['urgent'])],
    )

    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^Array overlap requires an ordinary SQL column\.$',
    ):
        CriteriaToSqliteConverter.convert(
            criteria=criteria,
            table='samples',
            columns_mapping={'tags': JsonField(column='metadata', key='tags')},
            valid_columns=['metadata'],
            valid_operators=[Operator.OVERLAPS],
        )


@mark.unit_testing
def test_criteria_to_sqlite_converter_rejects_not_overlap_on_a_json_field() -> None:
    """
    Test that negated array overlap requires an array column instead of a JSON text field.
    """
    criteria = CriteriaMother.with_filters(
        filters=[Filter(field='tags', operator=Operator.NOT_OVERLAPS, value=['urgent'])],
    )

    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^Array overlap requires an ordinary SQL column\.$',
    ):
        CriteriaToSqliteConverter.convert(
            criteria=criteria,
            table='samples',
            columns_mapping={'tags': JsonField(column='metadata', key='tags')},
            valid_columns=['metadata'],
            valid_operators=[Operator.NOT_OVERLAPS],
        )


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_case_insensitive_in_on_a_json_field() -> None:
    """
    Test that case-insensitive IN extracts JSON strings and binds the path and search value.
    """
    criteria = CriteriaMother.with_filters(
        filters=[Filter(field='provider', operator=Operator.IN, value=['OPENAI'], ignore_case=True)],
    )

    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=criteria,
        table='samples',
        columns_mapping={'provider': JsonField(column='metadata', key='provider')},
        valid_columns=['metadata'],
        valid_operators=[Operator.IN],
    )

    assert query == 'SELECT * FROM "samples" WHERE (LOWER(CASE WHEN json_type("metadata", :json_path_0) = \'text\' THEN json_extract("metadata", :json_path_0) END) COLLATE BINARY) IN ((LOWER(:parameter_1) COLLATE BINARY));'  # noqa: E501  # fmt: skip
    assert parameters == {'json_path_0': '$."provider"', 'parameter_1': 'OPENAI'}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_case_insensitive_not_in_on_a_json_field() -> None:
    """
    Test that case-insensitive NOT_IN extracts JSON strings and binds the path and search value.
    """
    criteria = CriteriaMother.with_filters(
        filters=[Filter(field='provider', operator=Operator.NOT_IN, value=['OPENAI'], ignore_case=True)],
    )

    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=criteria,
        table='samples',
        columns_mapping={'provider': JsonField(column='metadata', key='provider')},
        valid_columns=['metadata'],
        valid_operators=[Operator.NOT_IN],
    )

    assert query == 'SELECT * FROM "samples" WHERE (LOWER(CASE WHEN json_type("metadata", :json_path_0) = \'text\' THEN json_extract("metadata", :json_path_0) END) COLLATE BINARY) NOT IN ((LOWER(:parameter_1) COLLATE BINARY));'  # noqa: E501  # fmt: skip
    assert parameters == {'json_path_0': '$."provider"', 'parameter_1': 'OPENAI'}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_case_insensitive_contains_on_a_json_field() -> None:
    """
    Test that case-insensitive CONTAINS extracts JSON strings and binds the path and search value.
    """
    criteria = CriteriaMother.with_filters(
        filters=[Filter(field='provider', operator=Operator.CONTAINS, value='PENA', ignore_case=True)],
    )

    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=criteria,
        table='samples',
        columns_mapping={'provider': JsonField(column='metadata', key='provider')},
        valid_columns=['metadata'],
        valid_operators=[Operator.CONTAINS],
    )

    assert query == 'SELECT * FROM "samples" WHERE INSTR((LOWER(CASE WHEN json_type("metadata", :json_path_0) = \'text\' THEN json_extract("metadata", :json_path_0) END) COLLATE BINARY), (LOWER(:parameter_1) COLLATE BINARY)) > 0;'  # noqa: E501  # fmt: skip
    assert parameters == {'json_path_0': '$."provider"', 'parameter_1': 'PENA'}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_case_insensitive_equal_on_a_json_field() -> None:
    """
    Test that case-insensitive EQUAL extracts JSON strings and binds the path and search value.
    """
    criteria = CriteriaMother.with_filters(
        filters=[Filter(field='provider', operator=Operator.EQUAL, value='123', ignore_case=True)],
    )

    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=criteria,
        table='samples',
        columns_mapping={'provider': JsonField(column='metadata', key='provider')},
        valid_columns=['metadata'],
        valid_operators=[Operator.EQUAL],
    )

    assert query == 'SELECT * FROM "samples" WHERE (LOWER(CASE WHEN json_type("metadata", :json_path_0) = \'text\' THEN json_extract("metadata", :json_path_0) END) COLLATE BINARY) = (LOWER(:parameter_1) COLLATE BINARY);'  # noqa: E501  # fmt: skip
    assert parameters == {'json_path_0': '$."provider"', 'parameter_1': '123'}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_binds_embedded_nul_in_case_insensitive_prefix() -> None:
    """
    Test that a prefix containing NUL is passed to the driver as a literal parameter.
    """
    criteria = CriteriaMother.with_filters(
        filters=[Filter(field='sample', operator=Operator.STARTS_WITH, value='FOO\x00', ignore_case=True)],
    )

    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=criteria,
        table='samples',
        valid_columns=['sample'],
        valid_operators=[Operator.STARTS_WITH],
    )

    assert query == 'SELECT * FROM "samples" WHERE INSTR((LOWER("sample") COLLATE BINARY), (LOWER(:parameter_0) COLLATE BINARY)) = 1;'  # noqa: E501  # fmt: skip
    assert parameters == {'parameter_0': 'FOO\x00'}
    assert_valid_sqlite_syntax(query=query)


def _field_rule_parser_must_not_be_called(value: object) -> object:
    """
    Fail the test when a field rule parser runs.

    Args:
        value (object): The value passed to the parser.

    Raises:
        AssertionError: Always.
    """
    raise AssertionError(f'Parser must not be called for <<<{value}>>>.')


@mark.unit_testing
def test_criteria_to_sqlite_converter_field_rule_allows_listed_operator_without_parsing_value() -> None:
    """
    Test CriteriaToSqliteConverter accepts an operator listed in the field rule and does not run the rule parser.
    """
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=Criteria(filters=[Filter(field='status', operator=Operator.EQUAL, value='active')]),
        table='user',
        valid_columns=['status'],
        valid_operators=[Operator.EQUAL],
        field_rules={
            'status': FilterFieldRule(
                operators={Operator.EQUAL, Operator.IN},
                parse_value=_field_rule_parser_must_not_be_called,
            ),
        },
    )

    assert query == 'SELECT * FROM "user" WHERE "status" = :parameter_0;'  # noqa: S608
    assert parameters == {'parameter_0': 'active'}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_field_rule_uses_criteria_field_before_columns_mapping() -> None:
    """
    Test CriteriaToSqliteConverter looks up field rules by criteria field name, before columns_mapping is applied.
    """
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=Criteria(filters=[Filter(field='status', operator=Operator.EQUAL, value='active')]),
        table='user',
        columns_mapping={'status': 'user_status'},
        valid_columns=['user_status'],
        valid_operators=[Operator.EQUAL],
        field_rules={'status': FilterFieldRule(operators={Operator.EQUAL})},
    )

    assert query == 'SELECT * FROM "user" WHERE "user_status" = :parameter_0;'  # noqa: S608
    assert parameters == {'parameter_0': 'active'}
    assert_valid_sqlite_syntax(query=query)


@mark.unit_testing
def test_criteria_to_sqlite_converter_field_rule_rejects_operator_not_in_rule() -> None:
    """
    Test CriteriaToSqliteConverter rejects an operator that is missing from its field rule.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match='CriteriaToSqliteConverter filter field <<<status>>> does not allow operator <<<CONTAINS>>>. Allowed operators are <<<EQUAL, IN>>>.',  # noqa: E501
    ):
        CriteriaToSqliteConverter.convert(
            criteria=Criteria(filters=[Filter(field='status', operator=Operator.CONTAINS, value='act')]),
            table='user',
            valid_columns=['status'],
            valid_operators=[Operator.EQUAL, Operator.IN, Operator.CONTAINS],
            field_rules={'status': FilterFieldRule(operators={Operator.EQUAL, Operator.IN})},
        )


@mark.unit_testing
def test_criteria_to_sqlite_converter_field_rule_requires_rule_for_every_field() -> None:
    """
    Test CriteriaToSqliteConverter requires a field rule for every filter field when field rules are configured.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match='CriteriaToSqliteConverter filter field <<<name>>> has no field rule.',
    ):
        CriteriaToSqliteConverter.convert(
            criteria=Criteria(filters=[Filter(field='name', operator=Operator.EQUAL, value='Doe')]),
            table='user',
            valid_columns=['status', 'name'],
            valid_operators=[Operator.EQUAL],
            field_rules={'status': FilterFieldRule(operators={Operator.EQUAL})},
        )


@mark.unit_testing
def test_criteria_to_sqlite_converter_field_rule_checks_filters_inside_composed_criteria() -> None:
    """
    Test CriteriaToSqliteConverter applies field rules to filters nested in OR and NOT criteria.
    """
    active = Criteria(filters=[Filter(field='status', operator=Operator.EQUAL, value='active')])
    not_archived = ~Criteria(filters=[Filter(field='status', operator=Operator.CONTAINS, value='archived')])

    with assert_raises(
        expected_exception=IntegrityError,
        match='CriteriaToSqliteConverter filter field <<<status>>> does not allow operator <<<CONTAINS>>>. Allowed operators are <<<EQUAL>>>.',  # noqa: E501
    ):
        CriteriaToSqliteConverter.convert(
            criteria=active | not_archived,
            table='user',
            valid_columns=['status'],
            valid_operators=[Operator.EQUAL, Operator.CONTAINS],
            field_rules={'status': FilterFieldRule(operators={Operator.EQUAL})},
        )


@mark.unit_testing
def test_criteria_to_sqlite_converter_with_empty_criteria_and_schemas() -> None:
    """
    Test CriteriaToSqliteConverter class with an empty Criteria object and table schemas.
    """
    criteria = CriteriaMother.empty()

    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=criteria,
        table='identity.user',
        columns=['id', 'name'],
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    assert query == 'SELECT "id", "name" FROM "identity"."user";'
    assert parameters == {}
    assert_valid_sqlite_syntax(query=query)
