"""
Test CriteriaToMariadbConverter class.
"""

from collections.abc import Mapping, Sequence
from json import dumps
from typing import Any

from object_mother_pattern import IntegerMother
from pytest import mark, raises as assert_raises
from sqlglot import parse_one

from criteria_pattern import Criteria, Direction, FieldReference, Filter, JsonField, Operator, Order
from criteria_pattern.converters import CriteriaToMariadbConverter, FilterFieldRule
from criteria_pattern.errors import (
    IntegrityError,
    InvalidColumnError,
    InvalidDirectionError,
    InvalidOperatorError,
    InvalidTableError,
    PaginationBoundsError,
)
from criteria_pattern.models.testing.mothers import CriteriaMother, FilterMother, OrderMother


def assert_valid_mariadb_syntax(*, query: str, parameters: list[Any]) -> None:
    """
    Helper function to validate that the generated SQL query is valid MariaDB syntax using sqlglot.

    Args:
        query (str): The SQL query to validate.
        parameters (list[Any]): The parameters to use in the query.

    Raises:
        AssertionError: If the query is not valid MariaDB syntax.
    """

    def to_literal(parameter: object) -> str:
        if parameter is None:
            return 'NULL'

        if isinstance(parameter, bool):
            return 'TRUE' if parameter else 'FALSE'

        if isinstance(parameter, (int | float)):
            return str(parameter)

        string = str(parameter).replace("'", "''")
        return f"'{string}'"

    parameterized_query = query
    for _, parameter in enumerate(parameters):
        parameterized_query = parameterized_query.replace('%s', to_literal(parameter=parameter), 1)

    try:
        parsed = parse_one(sql=parameterized_query, dialect='mysql')
        normalized = parsed.sql(dialect='mysql')

        assert normalized is not None

    except Exception as exception:
        raise AssertionError('Invalid MariaDB syntax.') from exception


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
def test_criteria_to_mariadb_converter_with_empty_criteria_and_all_columns() -> None:
    """
    Test CriteriaToMariadbConverter class with an empty Criteria object and all columns.
    """
    query, parameters = CriteriaToMariadbConverter.convert(
        criteria=CriteriaMother.empty(),
        table='user',
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    assert query == 'SELECT * FROM `user`;'
    assert parameters == []
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_empty_criteria() -> None:
    """
    Test CriteriaToMariadbConverter class with an empty Criteria object.
    """
    query, parameters = CriteriaToMariadbConverter.convert(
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

    assert query == 'SELECT `id`, `name` FROM `user`;'
    assert parameters == []
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_equal_filter() -> None:
    """
    Test CriteriaToMariadbConverter class with an EQUAL filter.
    """
    filter = Filter(field='name', operator=Operator.EQUAL, value='John Doe')
    query, parameters = CriteriaToMariadbConverter.convert(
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

    assert query == 'SELECT `id`, `name`, `email` FROM `user` WHERE `name` = %s;'
    assert parameters == ['John Doe']
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_not_equal_filter() -> None:
    """
    Test CriteriaToMariadbConverter class with a NOT EQUAL filter.
    """
    filter = Filter(field='name', operator=Operator.NOT_EQUAL, value='John Doe')
    query, parameters = CriteriaToMariadbConverter.convert(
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

    assert query == 'SELECT `id`, `name`, `email` FROM `user` WHERE `name` != %s;'
    assert parameters == ['John Doe']
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_greater_filter() -> None:
    """
    Test CriteriaToMariadbConverter class with a GREATER filter.
    """
    filter = Filter(field='age', operator=Operator.GREATER, value=18)
    query, parameters = CriteriaToMariadbConverter.convert(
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

    assert query == 'SELECT `id`, `name`, `email` FROM `user` WHERE `age` > %s;'
    assert parameters == [18]
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_greater_or_equal_filter() -> None:
    """
    Test CriteriaToMariadbConverter class with a GREATER OR EQUAL filter.
    """
    filter = Filter(field='age', operator=Operator.GREATER_OR_EQUAL, value=18)
    query, parameters = CriteriaToMariadbConverter.convert(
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

    assert query == 'SELECT `id`, `name`, `email` FROM `user` WHERE `age` >= %s;'
    assert parameters == [18]
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_less_filter() -> None:
    """
    Test CriteriaToMariadbConverter class with a LESS filter.
    """
    filter = Filter(field='age', operator=Operator.LESS, value=18)
    query, parameters = CriteriaToMariadbConverter.convert(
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

    assert query == 'SELECT `id`, `name`, `email` FROM `user` WHERE `age` < %s;'
    assert parameters == [18]
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_less_or_equal_filter() -> None:
    """
    Test CriteriaToMariadbConverter class with a LESS OR EQUAL filter.
    """
    filter = Filter(field='age', operator=Operator.LESS_OR_EQUAL, value=18)
    query, parameters = CriteriaToMariadbConverter.convert(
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

    assert query == 'SELECT `id`, `name`, `email` FROM `user` WHERE `age` <= %s;'
    assert parameters == [18]
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_like_filter() -> None:
    """
    Test CriteriaToMariadbConverter class with a LIKE filter.
    """
    filter = Filter(field='name', operator=Operator.LIKE, value='John')
    query, parameters = CriteriaToMariadbConverter.convert(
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

    assert query == "SELECT `id`, `name`, `email` FROM `user` WHERE `name` LIKE %s ESCAPE '!';"  # noqa: E501  # fmt: skip
    assert parameters == ['John']


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_not_like_filter() -> None:
    """
    Test CriteriaToMariadbConverter class with a NOT LIKE filter.
    """
    filter = Filter(field='name', operator=Operator.NOT_LIKE, value='John')
    query, parameters = CriteriaToMariadbConverter.convert(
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

    assert query == "SELECT `id`, `name`, `email` FROM `user` WHERE `name` NOT LIKE %s ESCAPE '!';"  # noqa: E501  # fmt: skip
    assert parameters == ['John']


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_contains_filter() -> None:
    """
    Test CriteriaToMariadbConverter class with a CONTAINS filter.
    """
    filter = Filter(field='name', operator=Operator.CONTAINS, value='John')
    query, parameters = CriteriaToMariadbConverter.convert(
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

    assert query == "SELECT `id`, `name`, `email` FROM `user` WHERE `name` LIKE CONCAT(CHAR(37 USING ascii), %s, CHAR(37 USING ascii)) ESCAPE '!';"  # noqa: E501  # fmt: skip
    assert parameters == ['John']


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_not_contains_filter() -> None:
    """
    Test CriteriaToMariadbConverter class with a NOT CONTAINS filter.
    """
    filter = Filter(field='name', operator=Operator.NOT_CONTAINS, value='John')
    query, parameters = CriteriaToMariadbConverter.convert(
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

    assert query == "SELECT `id`, `name`, `email` FROM `user` WHERE `name` NOT LIKE CONCAT(CHAR(37 USING ascii), %s, CHAR(37 USING ascii)) ESCAPE '!';"  # noqa: E501  # fmt: skip
    assert parameters == ['John']


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_starts_with_filter() -> None:
    """
    Test CriteriaToMariadbConverter class with a STARTS WITH filter.
    """
    filter = Filter(field='name', operator=Operator.STARTS_WITH, value='John')
    query, parameters = CriteriaToMariadbConverter.convert(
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

    assert query == "SELECT `id`, `name`, `email` FROM `user` WHERE `name` LIKE CONCAT(%s, CHAR(37 USING ascii)) ESCAPE '!';"  # noqa: E501  # fmt: skip
    assert parameters == ['John']


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_not_starts_with_filter() -> None:
    """
    Test CriteriaToMariadbConverter class with a NOT STARTS WITH filter.
    """
    filter = Filter(field='name', operator=Operator.NOT_STARTS_WITH, value='John')
    query, parameters = CriteriaToMariadbConverter.convert(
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

    assert query == "SELECT `id`, `name`, `email` FROM `user` WHERE `name` NOT LIKE CONCAT(%s, CHAR(37 USING ascii)) ESCAPE '!';"  # noqa: E501  # fmt: skip
    assert parameters == ['John']


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_ends_with_filter() -> None:
    """
    Test CriteriaToMariadbConverter class with a ENDS WITH filter.
    """
    filter = Filter(field='name', operator=Operator.ENDS_WITH, value='Doe')
    query, parameters = CriteriaToMariadbConverter.convert(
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

    assert query == "SELECT `id`, `name`, `email` FROM `user` WHERE `name` LIKE CONCAT(CHAR(37 USING ascii), %s) ESCAPE '!';"  # noqa: E501  # fmt: skip
    assert parameters == ['Doe']


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_not_ends_with_filter() -> None:
    """
    Test CriteriaToMariadbConverter class with a NOT ENDS WITH filter.
    """
    filter = Filter(field='name', operator=Operator.NOT_ENDS_WITH, value='Doe')
    query, parameters = CriteriaToMariadbConverter.convert(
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

    assert query == "SELECT `id`, `name`, `email` FROM `user` WHERE `name` NOT LIKE CONCAT(CHAR(37 USING ascii), %s) ESCAPE '!';"  # noqa: E501  # fmt: skip
    assert parameters == ['Doe']


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_between_filter_list() -> None:
    """
    Test CriteriaToMariadbConverter class with a BETWEEN filter using a list of values.
    """
    filter = Filter(field='age', operator=Operator.BETWEEN, value=[18, 30])
    query, parameters = CriteriaToMariadbConverter.convert(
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

    assert query == 'SELECT `id`, `name`, `email` FROM `user` WHERE `age` BETWEEN %s AND %s;'
    assert parameters == [18, 30]
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_between_filter_tuple() -> None:
    """
    Test CriteriaToMariadbConverter class with a BETWEEN filter using a tuple of values.
    """
    filter = Filter(field='age', operator=Operator.BETWEEN, value=(18, 30))
    query, parameters = CriteriaToMariadbConverter.convert(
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

    assert query == 'SELECT `id`, `name`, `email` FROM `user` WHERE `age` BETWEEN %s AND %s;'
    assert parameters == [18, 30]
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_not_between_filter_list() -> None:
    """
    Test CriteriaToMariadbConverter class with a NOT BETWEEN filter.
    """
    filter = Filter(field='age', operator=Operator.NOT_BETWEEN, value=[18, 30])
    query, parameters = CriteriaToMariadbConverter.convert(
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

    assert query == 'SELECT `id`, `name`, `email` FROM `user` WHERE `age` NOT BETWEEN %s AND %s;'
    assert parameters == [18, 30]
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_not_between_filter_tuple() -> None:
    """
    Test CriteriaToMariadbConverter class with a NOT BETWEEN filter using a tuple of values.
    """
    filter = Filter(field='age', operator=Operator.NOT_BETWEEN, value=(18, 30))
    query, parameters = CriteriaToMariadbConverter.convert(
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

    assert query == 'SELECT `id`, `name`, `email` FROM `user` WHERE `age` NOT BETWEEN %s AND %s;'
    assert parameters == [18, 30]
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_is_null_filter() -> None:
    """
    Test CriteriaToMariadbConverter class with an IS NULL filter.
    """
    filter = Filter(field='email', operator=Operator.IS_NULL, value=None)
    query, parameters = CriteriaToMariadbConverter.convert(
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

    assert query == 'SELECT `id`, `name`, `email` FROM `user` WHERE `email` IS NULL;'
    assert parameters == []
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_is_not_null_filter() -> None:
    """
    Test CriteriaToMariadbConverter class with an IS NOT NULL filter.
    """
    filter = Filter(field='email', operator=Operator.IS_NOT_NULL, value=None)
    query, parameters = CriteriaToMariadbConverter.convert(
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

    assert query == 'SELECT `id`, `name`, `email` FROM `user` WHERE `email` IS NOT NULL;'
    assert parameters == []
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_in_filter() -> None:
    """
    Test CriteriaToMariadbConverter class with an IN filter.
    """
    filter = Filter(field='status', operator=Operator.IN, value=['active', 'pending', 'inactive'])
    query, parameters = CriteriaToMariadbConverter.convert(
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

    assert query == 'SELECT `id`, `name`, `status` FROM `user` WHERE `status` IN (%s, %s, %s);'  # noqa: E501  # fmt: skip
    assert parameters == ['active', 'pending', 'inactive']
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_not_in_filter() -> None:
    """
    Test CriteriaToMariadbConverter class with a NOT IN filter.
    """
    filter = Filter(field='status', operator=Operator.NOT_IN, value=['deleted', 'banned'])
    query, parameters = CriteriaToMariadbConverter.convert(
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

    assert query == 'SELECT `id`, `name`, `status` FROM `user` WHERE `status` NOT IN (%s, %s);'
    assert parameters == ['deleted', 'banned']
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_and_criteria() -> None:
    """
    Test CriteriaToMariadbConverter class with an AND Criteria object.
    """
    filter1 = Filter(field='name', operator=Operator.EQUAL, value='John Doe')
    filter2 = Filter(field='email', operator=Operator.IS_NOT_NULL, value=None)
    criteria1 = CriteriaMother.with_filters(filters=[filter1])
    criteria2 = CriteriaMother.with_filters(filters=[filter2])
    query1, parameters1 = CriteriaToMariadbConverter.convert(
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
    query2, parameters2 = CriteriaToMariadbConverter.convert(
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

    assert query1 == 'SELECT * FROM `user` WHERE (`name` = %s AND `email` IS NOT NULL);'
    assert parameters1 == ['John Doe']
    assert_valid_mariadb_syntax(query=query1, parameters=parameters1)
    assert query2 == 'SELECT * FROM `user` WHERE (`email` IS NOT NULL AND `name` = %s);'
    assert parameters2 == ['John Doe']
    assert_valid_mariadb_syntax(query=query2, parameters=parameters2)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_or_criteria() -> None:
    """
    Test CriteriaToMariadbConverter class with an OR Criteria object.
    """
    filter1 = Filter(field='name', operator=Operator.EQUAL, value='John Doe')
    filter2 = Filter(field='email', operator=Operator.IS_NOT_NULL, value=None)
    criteria1 = CriteriaMother.with_filters(filters=[filter1])
    criteria2 = CriteriaMother.with_filters(filters=[filter2])
    query1, parameters1 = CriteriaToMariadbConverter.convert(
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
    query2, parameters2 = CriteriaToMariadbConverter.convert(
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

    assert query1 == 'SELECT * FROM `user` WHERE (`name` = %s OR `email` IS NOT NULL);'
    assert parameters1 == ['John Doe']
    assert_valid_mariadb_syntax(query=query1, parameters=parameters1)
    assert query2 == 'SELECT * FROM `user` WHERE (`email` IS NOT NULL OR `name` = %s);'
    assert parameters2 == ['John Doe']
    assert_valid_mariadb_syntax(query=query2, parameters=parameters2)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_not_criteria() -> None:
    """
    Test CriteriaToMariadbConverter class with a NOT Criteria object.
    """
    filter = Filter(field='name', operator=Operator.EQUAL, value='John Doe')
    criteria = CriteriaMother.with_filters(filters=[filter])
    query, parameters = CriteriaToMariadbConverter.convert(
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

    assert query == 'SELECT * FROM `user` WHERE NOT (`name` = %s);'
    assert parameters == ['John Doe']
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_and_criteria_empty_left() -> None:
    """
    Test CriteriaToMariadbConverter class with an AND Criteria where left side is empty.
    """
    empty_criteria = Criteria()
    filter = Filter(field='name', operator=Operator.EQUAL, value='John Doe')
    criteria_with_filter = CriteriaMother.with_filters(filters=[filter])

    query, parameters = CriteriaToMariadbConverter.convert(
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

    assert query == 'SELECT * FROM `user` WHERE `name` = %s;'
    assert parameters == ['John Doe']
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_and_criteria_empty_right() -> None:
    """
    Test CriteriaToMariadbConverter class with an AND Criteria where right side is empty.
    """
    empty_criteria = Criteria()
    filter = Filter(field='name', operator=Operator.EQUAL, value='John Doe')
    criteria_with_filter = CriteriaMother.with_filters(filters=[filter])

    query, parameters = CriteriaToMariadbConverter.convert(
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

    assert query == 'SELECT * FROM `user` WHERE `name` = %s;'
    assert parameters == ['John Doe']
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_and_criteria_both_empty() -> None:
    """
    Test CriteriaToMariadbConverter class with an AND Criteria where both sides are empty.
    """
    empty_criteria1 = Criteria()
    empty_criteria2 = Criteria()

    query, parameters = CriteriaToMariadbConverter.convert(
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

    assert query == 'SELECT * FROM `user`;'
    assert parameters == []
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_or_criteria_empty_left() -> None:
    """
    Test CriteriaToMariadbConverter class with an OR Criteria where left side is empty.
    """
    empty_criteria = Criteria()
    filter = Filter(field='name', operator=Operator.EQUAL, value='John Doe')
    criteria_with_filter = CriteriaMother.with_filters(filters=[filter])

    query, parameters = CriteriaToMariadbConverter.convert(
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

    assert query == 'SELECT * FROM `user` WHERE `name` = %s;'
    assert parameters == ['John Doe']
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_or_criteria_empty_right() -> None:
    """
    Test CriteriaToMariadbConverter class with an OR Criteria where right side is empty.
    """
    empty_criteria = Criteria()
    filter = Filter(field='name', operator=Operator.EQUAL, value='John Doe')
    criteria_with_filter = CriteriaMother.with_filters(filters=[filter])

    query, parameters = CriteriaToMariadbConverter.convert(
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

    assert query == 'SELECT * FROM `user` WHERE `name` = %s;'
    assert parameters == ['John Doe']
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_or_criteria_both_empty() -> None:
    """
    Test CriteriaToMariadbConverter class with an OR Criteria where both sides are empty.
    """
    empty_criteria1 = Criteria()
    empty_criteria2 = Criteria()

    query, parameters = CriteriaToMariadbConverter.convert(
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

    assert query == 'SELECT * FROM `user`;'
    assert parameters == []
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_not_empty_criteria() -> None:
    """
    Test CriteriaToMariadbConverter class with a NOT of empty Criteria.
    """
    empty_criteria = Criteria()

    query, parameters = CriteriaToMariadbConverter.convert(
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

    assert query == 'SELECT * FROM `user`;'
    assert parameters == []
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_complex_empty_combination() -> None:
    """
    Test CriteriaToMariadbConverter with complex combinations including empty criteria.
    This replicates the issue from main.py adapted for MariaDB.
    """
    criteria = Criteria()
    orders = [Order(field='created_date', direction=Direction.DESC), Order(field='identifier', direction=Direction.ASC)]
    match_by_organization = Criteria(
        filters=[Filter(field='organization_identifier', operator=Operator.EQUAL, value='test')],
        orders=orders,
    )

    query, parameters = CriteriaToMariadbConverter.convert(
        criteria=match_by_organization & criteria,
        table='test_table',
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    assert query == 'SELECT * FROM `test_table` WHERE `organization_identifier` = %s ORDER BY `created_date` DESC, `identifier` ASC;'  # noqa: E501 # fmt: skip
    assert parameters == ['test']
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_nested_empty_and_criteria() -> None:
    """
    Test CriteriaToMariadbConverter with nested AND where both sides are empty.
    This forces the recursive processor to hit the branch where both conditions are empty.
    """
    empty_criteria1 = Criteria()
    empty_criteria2 = Criteria()
    filter_criteria = Filter(field='name', operator=Operator.EQUAL, value='John')
    main_criteria = CriteriaMother.with_filters(filters=[filter_criteria])

    nested_empty = empty_criteria1 & empty_criteria2
    combined = main_criteria & nested_empty

    query, parameters = CriteriaToMariadbConverter.convert(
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

    assert query == 'SELECT * FROM `user` WHERE `name` = %s;'
    assert parameters == ['John']
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_nested_empty_or_criteria() -> None:
    """
    Test CriteriaToMariadbConverter with nested OR where both sides are empty.
    This forces the recursive processor to hit the branch where both conditions are empty.
    """
    empty_criteria1 = Criteria()
    empty_criteria2 = Criteria()
    filter_criteria = Filter(field='name', operator=Operator.EQUAL, value='John')
    main_criteria = CriteriaMother.with_filters(filters=[filter_criteria])

    nested_empty = empty_criteria1 | empty_criteria2
    combined = main_criteria | nested_empty

    query, parameters = CriteriaToMariadbConverter.convert(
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

    assert query == 'SELECT * FROM `user` WHERE `name` = %s;'
    assert parameters == ['John']
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_nested_empty_not_criteria() -> None:
    """
    Test CriteriaToMariadbConverter with nested NOT of empty criteria.
    This forces the recursive processor to hit the branch where NOT condition is empty.
    """
    empty_criteria = Criteria()
    filter_criteria = Filter(field='name', operator=Operator.EQUAL, value='John')
    main_criteria = CriteriaMother.with_filters(filters=[filter_criteria])

    not_empty = ~empty_criteria
    combined = main_criteria & not_empty

    query, parameters = CriteriaToMariadbConverter.convert(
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

    assert query == 'SELECT * FROM `user` WHERE `name` = %s;'
    assert parameters == ['John']
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_mixed_criteria() -> None:
    """
    Test CriteriaToMariadbConverter class with a mixed Criteria object.
    """
    filter1 = Filter(field='name', operator=Operator.EQUAL, value='John Doe')
    filter2 = Filter(field='email', operator=Operator.IS_NOT_NULL, value=None)
    filter3 = Filter(field='age', operator=Operator.LESS, value=18)
    criteria1 = CriteriaMother.with_filters(filters=[filter1])
    criteria2 = CriteriaMother.with_filters(filters=[filter2])
    criteria3 = CriteriaMother.with_filters(filters=[filter3])
    query, parameters = CriteriaToMariadbConverter.convert(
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

    assert query == "SELECT * FROM `user` WHERE (`name` = %s AND (`email` IS NOT NULL OR NOT (`age` < %s)));"  # noqa: E501 # fmt: skip
    assert parameters == ['John Doe', 18]
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_asc_order() -> None:
    """
    Test CriteriaToMariadbConverter class with an ASC order.
    """
    order = Order(field='name', direction=Direction.ASC)
    query, parameters = CriteriaToMariadbConverter.convert(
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

    assert query == 'SELECT `id`, `name`, `email` FROM `user` ORDER BY `name` ASC;'
    assert parameters == []
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_desc_order() -> None:
    """
    Test CriteriaToMariadbConverter class with a DESC order.
    """
    order = Order(field='name', direction=Direction.DESC)
    query, parameters = CriteriaToMariadbConverter.convert(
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

    assert query == 'SELECT `id`, `name`, `email` FROM `user` ORDER BY `name` DESC;'
    assert parameters == []
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_multiple_orders_on_the_same_criteria() -> None:
    """
    Test CriteriaToMariadbConverter class with multiple orders on the same Criteria object.
    """
    order1 = Order(field='name', direction=Direction.ASC)
    order2 = Order(field='email', direction=Direction.DESC)
    criteria = CriteriaMother.with_orders(orders=[order1, order2])
    query, parameters = CriteriaToMariadbConverter.convert(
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

    assert query == 'SELECT * FROM `user` ORDER BY `name` ASC, `email` DESC;'
    assert parameters == []
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_multiple_orders_on_different_criteria() -> None:
    """
    Test CriteriaToMariadbConverter class with multiple orders on different Criteria objects.
    """
    order1 = Order(field='name', direction=Direction.ASC)
    order2 = Order(field='age', direction=Direction.ASC)
    order3 = Order(field='email', direction=Direction.DESC)
    criteria1 = CriteriaMother.with_orders(orders=[order1, order2])
    criteria2 = CriteriaMother.with_orders(orders=[order3])
    query, parameters = CriteriaToMariadbConverter.convert(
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

    assert query == 'SELECT * FROM `user` ORDER BY `name` ASC, `age` ASC, `email` DESC;'
    assert parameters == []
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_filtered_and_ordered_criteria() -> None:
    """
    Test CriteriaToMariadbConverter class with a filtered and ordered Criteria object.
    """
    filter1 = Filter(field='name', operator=Operator.EQUAL, value='John Doe')
    filter2 = Filter(field='email', operator=Operator.IS_NOT_NULL, value=None)
    filter3 = Filter(field='age', operator=Operator.LESS, value=18)
    order1 = Order(field='email', direction=Direction.DESC)
    order2 = Order(field='name', direction=Direction.ASC)
    criteria1 = CriteriaMother.create(value=Criteria(filters=[filter1], orders=[order1]))
    criteria2 = CriteriaMother.create(value=Criteria(filters=[filter2], orders=[order2]))
    criteria3 = CriteriaMother.create(value=Criteria(filters=[filter3]))
    query, parameters = CriteriaToMariadbConverter.convert(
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

    assert query == "SELECT `id`, `name`, `email` FROM `user` WHERE (`name` = %s AND (`email` IS NOT NULL OR NOT (`age` < %s))) ORDER BY `email` DESC, `name` ASC;"  # noqa: E501 # fmt: skip
    assert parameters == ['John Doe', 18]
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_columns_mapping() -> None:
    """
    Test CriteriaToMariadbConverter class with columns mapping.
    """
    filter = Filter(field='full_name', operator=Operator.EQUAL, value='John Doe')
    order = Order(field='full_name', direction=Direction.ASC)
    query, parameters = CriteriaToMariadbConverter.convert(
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

    assert query == 'SELECT `id`, `name`, `email` FROM `user` WHERE `name` = %s ORDER BY `name` ASC;'
    assert parameters == ['John Doe']
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_columns_mapping_with_spaces() -> None:
    """
    Test CriteriaToMariadbConverter class with columns mapping with spaces.
    """
    filter = Filter(field='full name', operator=Operator.EQUAL, value='John Doe')
    order = Order(field='full name', direction=Direction.ASC)
    query, parameters = CriteriaToMariadbConverter.convert(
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

    assert query == 'SELECT `id`, `name`, `email` FROM `user` WHERE `name` = %s ORDER BY `name` ASC;'
    assert parameters == ['John Doe']
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_table_injection_check_disabled() -> None:
    """
    Test CriteriaToMariadbConverter class with table injection when check_table_injection is disabled.
    """
    filter: Filter[Any] = FilterMother.create(field='id; DROP TABLE user;', operator=Operator.EQUAL)

    CriteriaToMariadbConverter.convert(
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
def test_criteria_to_mariadb_converter_with_table_injection() -> None:
    """
    Test CriteriaToMariadbConverter class with table injection.
    """
    with assert_raises(
        expected_exception=InvalidTableError,
        match='Invalid table specified <<<user; DROP TABLE user;>>>. Valid tables are <<<user>>>.',
    ):
        CriteriaToMariadbConverter.convert(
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
def test_criteria_to_mariadb_converter_without_table_injection() -> None:
    """
    Test CriteriaToMariadbConverter class without table injection.
    """
    filter: Filter[Any] = FilterMother.create(operator=Operator.EQUAL)

    CriteriaToMariadbConverter.convert(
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
def test_criteria_to_mariadb_converter_with_column_injection_check_disabled() -> None:
    """
    Test CriteriaToMariadbConverter class with columns injection when check_columns_injection is disabled.
    """
    filter: Filter[Any] = FilterMother.create(operator=Operator.EQUAL)

    CriteriaToMariadbConverter.convert(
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
def test_criteria_to_mariadb_converter_with_column_injection() -> None:
    """
    Test CriteriaToMariadbConverter class with columns injection.
    """
    with assert_raises(
        expected_exception=InvalidColumnError,
        match='Invalid column specified <<<id; DROP TABLE user;>>>. Valid columns are <<<id, name>>>.',
    ):
        CriteriaToMariadbConverter.convert(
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
def test_criteria_to_mariadb_converter_with_column_injection_with_star_invalid() -> None:
    """
    Test CriteriaToMariadbConverter class with columns injection for a non-allowlisted column.
    """
    with assert_raises(
        expected_exception=InvalidColumnError,
        match=r'Invalid column specified <<<evil>>>. Valid columns are <<<id, name>>>.',
    ):
        CriteriaToMariadbConverter.convert(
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
def test_criteria_to_mariadb_converter_with_column_injection_with_star_valid() -> None:
    """
    Test CriteriaToMariadbConverter class with columns injection where columns attribute is a star and is valid.
    """
    filter: Filter[Any] = FilterMother.create(field='*', operator=Operator.EQUAL)

    CriteriaToMariadbConverter.convert(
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
def test_criteria_to_mariadb_converter_with_column_injection_with_star_and_columns() -> None:
    """
    Test CriteriaToMariadbConverter class with columns injection with star and columns.
    """
    with assert_raises(
        expected_exception=InvalidColumnError,
        match=r'Invalid column specified <<<evil>>>. Valid columns are <<<id, name>>>.',
    ):
        CriteriaToMariadbConverter.convert(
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
def test_criteria_to_mariadb_converter_with_column_mapping_injection() -> None:
    """
    Test CriteriaToMariadbConverter class with columns injection.
    """
    with assert_raises(
        expected_exception=InvalidColumnError,
        match='Invalid column specified <<<id; DROP TABLE user;>>>. Valid columns are <<<id, name>>>.',
    ):
        CriteriaToMariadbConverter.convert(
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
def test_criteria_to_mariadb_converter_with_filter_field_injection_check_disabled() -> None:
    """
    Test CriteriaToMariadbConverter class with filter field injection when check_criteria_injection is disabled.
    """
    filter: Filter[Any] = FilterMother.create(field='id; DROP TABLE user;', operator=Operator.EQUAL)

    CriteriaToMariadbConverter.convert(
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
def test_criteria_to_mariadb_converter_with_filter_field_injection() -> None:
    """
    Test CriteriaToMariadbConverter class with filter field injection.
    """
    filter: Filter[Any] = FilterMother.create(field='id; DROP TABLE user;')

    with assert_raises(
        expected_exception=InvalidColumnError,
        match='Invalid column specified <<<id; DROP TABLE user;>>>. Valid columns are <<<id, name>>>.',
    ):
        CriteriaToMariadbConverter.convert(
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
def test_criteria_to_mariadb_converter_with_filter_value_injection() -> None:
    """
    Test CriteriaToMariadbConverter class with filter value injection.
    """
    filter = Filter(field='id', operator=Operator.EQUAL, value='1; DROP TABLE user;')
    query, parameters = CriteriaToMariadbConverter.convert(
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

    assert query == 'SELECT `id`, `name` FROM `user` WHERE `id` = %s;'
    assert parameters == ['1; DROP TABLE user;']
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_order_field_injection() -> None:
    """
    Test CriteriaToMariadbConverter class with order field injection.
    """
    order = OrderMother.create(field='id; DROP TABLE user;')

    with assert_raises(
        expected_exception=InvalidColumnError,
        match='Invalid column specified <<<id; DROP TABLE user;>>>. Valid columns are <<<id, name>>>.',
    ):
        CriteriaToMariadbConverter.convert(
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
def test_criteria_to_mariadb_converter_with_two_order_fields_injection() -> None:
    """
    Test CriteriaToMariadbConverter class with order field injection.
    """
    order1 = OrderMother.create(field='name')
    order2 = OrderMother.create(field='id; DROP TABLE user;')
    criteria1 = CriteriaMother.with_orders(orders=[order1])
    criteria2 = CriteriaMother.with_orders(orders=[order2])

    with assert_raises(
        expected_exception=InvalidColumnError,
        match='Invalid column specified <<<id; DROP TABLE user;>>>. Valid columns are <<<id, name>>>.',
    ):
        CriteriaToMariadbConverter.convert(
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
def test_criteria_to_mariadb_converter_with_operator_injection_check_disabled() -> None:
    """
    Test CriteriaToMariadbConverter class with operator injection when check_operator_injection is disabled.
    """
    filter: Filter[Any] = FilterMother.create()

    CriteriaToMariadbConverter.convert(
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
def test_criteria_to_mariadb_converter_with_operator_injection() -> None:
    """
    Test CriteriaToMariadbConverter class with operator injection.
    """
    filter: Filter[Any] = FilterMother.create(operator=Operator.EQUAL)

    with assert_raises(
        expected_exception=InvalidOperatorError,
        match='Invalid operator specified <<<EQUAL>>>. Valid operators are <<<GREATER, LESS>>>.',
    ):
        CriteriaToMariadbConverter.convert(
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
def test_criteria_to_mariadb_converter_with_valid_operator() -> None:
    """
    Test CriteriaToMariadbConverter class with valid operator.
    """
    filter: Filter[Any] = FilterMother.create(field='id', operator=Operator.GREATER, value=1)

    query, parameters = CriteriaToMariadbConverter.convert(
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

    assert query == 'SELECT `id`, `name` FROM `user` WHERE `id` > %s;'
    assert parameters == [1]
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_multiple_filters_operator_injection() -> None:
    """
    Test CriteriaToMariadbConverter class with multiple filters where one has invalid operator.
    """
    filter1: Filter[Any] = FilterMother.create(operator=Operator.GREATER)
    filter2: Filter[Any] = FilterMother.create(operator=Operator.EQUAL)

    with assert_raises(
        expected_exception=InvalidOperatorError,
        match='Invalid operator specified <<<EQUAL>>>. Valid operators are <<<GREATER, LESS>>>.',
    ):
        CriteriaToMariadbConverter.convert(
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
def test_criteria_to_mariadb_converter_with_complex_criteria_operator_injection() -> None:
    """
    Test CriteriaToMariadbConverter class with complex criteria containing invalid operator.
    """
    criteria1 = CriteriaMother.create(filters=[FilterMother.create(operator=Operator.GREATER)])
    criteria2 = CriteriaMother.create(filters=[FilterMother.create(operator=Operator.LESS)])
    criteria3 = CriteriaMother.create(filters=[FilterMother.create(operator=Operator.LIKE)])

    with assert_raises(
        expected_exception=InvalidOperatorError,
        match='Invalid operator specified <<<LIKE>>>. Valid operators are <<<GREATER, LESS>>>.',
    ):
        CriteriaToMariadbConverter.convert(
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
def test_criteria_to_mariadb_converter_with_direction_injection_check_disabled() -> None:
    """
    Test CriteriaToMariadbConverter class with direction injection when check_direction_injection is disabled.
    """
    order: Order = OrderMother.create()

    CriteriaToMariadbConverter.convert(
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
def test_criteria_to_mariadb_converter_with_direction_injection() -> None:
    """
    Test CriteriaToMariadbConverter class with direction injection.
    """
    order: Order = OrderMother.create(direction=Direction.DESC)

    with assert_raises(
        expected_exception=InvalidDirectionError,
        match='Invalid direction specified <<<DESC>>>. Valid directions are <<<ASC>>>.',
    ):
        CriteriaToMariadbConverter.convert(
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
def test_criteria_to_mariadb_converter_with_valid_direction() -> None:
    """
    Test CriteriaToMariadbConverter class with valid direction.
    """
    order: Order = OrderMother.create(field='id', direction=Direction.ASC)

    query, parameters = CriteriaToMariadbConverter.convert(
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

    assert query == 'SELECT `id`, `name` FROM `user` ORDER BY `id` ASC;'
    assert parameters == []
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_multiple_orders_direction_injection() -> None:
    """
    Test CriteriaToMariadbConverter class with multiple orders where one has invalid direction.
    """
    order1: Order = OrderMother.create(direction=Direction.ASC)
    order2: Order = OrderMother.create(direction=Direction.DESC)

    with assert_raises(
        expected_exception=InvalidDirectionError,
        match='Invalid direction specified <<<DESC>>>. Valid directions are <<<ASC>>>.',
    ):
        CriteriaToMariadbConverter.convert(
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
def test_criteria_to_mariadb_converter_with_complex_criteria_direction_injection() -> None:
    """
    Test CriteriaToMariadbConverter class with complex criteria containing invalid direction.
    """
    criteria1 = CriteriaMother.create(orders=[OrderMother.create(direction=Direction.ASC)])
    criteria2 = CriteriaMother.create(orders=[OrderMother.create(direction=Direction.DESC)])

    with assert_raises(
        expected_exception=InvalidDirectionError,
        match='Invalid direction specified <<<DESC>>>. Valid directions are <<<ASC>>>.',
    ):
        CriteriaToMariadbConverter.convert(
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
def test_criteria_to_mariadb_converter_with_pagination() -> None:
    """
    Test CriteriaToMariadbConverter class with pagination.
    """
    page_size = IntegerMother.positive()
    page_number = IntegerMother.positive()

    criteria = Criteria(page_size=page_size, page_number=page_number)
    query, parameters = CriteriaToMariadbConverter.convert(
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
    expected_query = 'SELECT * FROM `user` LIMIT %s OFFSET %s;'

    assert query == expected_query
    assert parameters == [page_size, expected_offset]
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_without_pagination() -> None:
    """
    Test CriteriaToMariadbConverter class without pagination.
    """
    criteria = Criteria()
    query, parameters = CriteriaToMariadbConverter.convert(
        criteria=criteria,
        table='user',
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    assert query == 'SELECT * FROM `user`;'
    assert parameters == []
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_filters_and_pagination() -> None:
    """
    Test CriteriaToMariadbConverter class with filters and pagination.
    """
    page_size = IntegerMother.positive()
    page_number = IntegerMother.positive()

    filter = Filter(field='name', operator=Operator.EQUAL, value='John')
    criteria = Criteria(filters=[filter], page_size=page_size, page_number=page_number)
    query, parameters = CriteriaToMariadbConverter.convert(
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
    expected_query = 'SELECT * FROM `user` WHERE `name` = %s LIMIT %s OFFSET %s;'

    assert query == expected_query
    assert parameters == ['John', page_size, expected_offset]
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_orders_and_pagination() -> None:
    """
    Test CriteriaToMariadbConverter class with orders and pagination.
    """
    page_size = IntegerMother.positive()
    page_number = IntegerMother.positive()

    order = Order(field='name', direction=Direction.ASC)
    criteria = Criteria(orders=[order], page_size=page_size, page_number=page_number)
    query, parameters = CriteriaToMariadbConverter.convert(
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
    expected_query = 'SELECT * FROM `user` ORDER BY `name` ASC LIMIT %s OFFSET %s;'

    assert query == expected_query
    assert parameters == [page_size, expected_offset]
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_filters_orders_and_pagination() -> None:
    """
    Test CriteriaToMariadbConverter class with filters, orders, and pagination.
    """
    page_size = IntegerMother.positive()
    page_number = IntegerMother.positive()

    filter = Filter(field='age', operator=Operator.GREATER_OR_EQUAL, value=18)
    order = Order(field='name', direction=Direction.DESC)
    criteria = Criteria(filters=[filter], orders=[order], page_size=page_size, page_number=page_number)
    query, parameters = CriteriaToMariadbConverter.convert(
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
    expected_query = 'SELECT `id`, `name`, `age` FROM `user` WHERE `age` >= %s ORDER BY `name` DESC LIMIT %s OFFSET %s;'

    assert query == expected_query
    assert parameters == [18, page_size, expected_offset]
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_pagination_first_page() -> None:
    """
    Test CriteriaToMariadbConverter class with pagination for first page.
    """
    criteria = Criteria(page_size=10, page_number=1)
    query, parameters = CriteriaToMariadbConverter.convert(
        criteria=criteria,
        table='user',
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    assert query == 'SELECT * FROM `user` LIMIT %s OFFSET %s;'
    assert parameters == [10, 0]
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_pagination_second_page() -> None:
    """
    Test CriteriaToMariadbConverter class with pagination for second page.
    """
    criteria = Criteria(page_size=10, page_number=2)
    query, parameters = CriteriaToMariadbConverter.convert(
        criteria=criteria,
        table='user',
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    assert query == 'SELECT * FROM `user` LIMIT %s OFFSET %s;'
    assert parameters == [10, 10]
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_pagination_with_combined_criteria() -> None:
    """
    Test CriteriaToMariadbConverter class with pagination using combined criteria.
    """
    filter1 = Filter(field='active', operator=Operator.EQUAL, value=True)
    filter2 = Filter(field='age', operator=Operator.GREATER, value=18)

    criteria1 = Criteria(filters=[filter1], page_size=20, page_number=3)
    criteria2 = Criteria(filters=[filter2])

    combined_criteria = criteria1 & criteria2
    query, parameters = CriteriaToMariadbConverter.convert(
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
    expected_query = 'SELECT * FROM `user` WHERE (`active` = %s AND `age` > %s) LIMIT %s OFFSET %s;'

    assert query == expected_query
    assert parameters == [True, 18, 20, expected_offset]
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_page_size_only() -> None:
    """
    Test CriteriaToMariadbConverter generates LIMIT without OFFSET when only page_size is provided.
    """
    page_size = IntegerMother.positive()
    criteria = Criteria(page_size=page_size)

    query, parameters = CriteriaToMariadbConverter.convert(
        criteria=criteria,
        table='user',
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    expected_query = 'SELECT * FROM `user` LIMIT %s;'

    assert query == expected_query
    assert parameters == [page_size]
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_filters_and_page_size_only() -> None:
    """
    Test CriteriaToMariadbConverter with filters and LIMIT without OFFSET.
    """
    filter: Filter[Any] = FilterMother.create(operator=Operator.EQUAL)
    page_size = IntegerMother.positive()

    criteria = Criteria(filters=[filter], page_size=page_size)

    query, parameters = CriteriaToMariadbConverter.convert(
        criteria=criteria,
        table='user',
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    expected_query = f'SELECT * FROM `user` WHERE `{filter.field}` = %s LIMIT %s;'  # noqa: S608

    assert query == expected_query
    assert parameters == [filter.value, page_size]
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_orders_and_page_size_only() -> None:
    """
    Test CriteriaToMariadbConverter with orders and LIMIT without OFFSET.
    """
    order = OrderMother.create(direction=Direction.ASC)
    page_size = IntegerMother.positive()

    criteria = Criteria(orders=[order], page_size=page_size)

    query, parameters = CriteriaToMariadbConverter.convert(
        criteria=criteria,
        table='user',
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    expected_query = f'SELECT * FROM `user` ORDER BY `{order.field}` ASC LIMIT %s;'  # noqa: S608

    assert query == expected_query
    assert parameters == [page_size]
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_multiple_filters_in_same_criteria() -> None:
    """
    Test CriteriaToMariadbConverter class with multiple filters in the same Criteria object.
    This should produce AND conditions between filters.
    """
    filter1 = Filter(field='age', operator=Operator.GREATER_OR_EQUAL, value=18)
    filter2 = Filter(field='email', operator=Operator.ENDS_WITH, value='@gmail.com')

    criteria = Criteria(filters=[filter1, filter2])
    query, parameters = CriteriaToMariadbConverter.convert(
        criteria=criteria,
        table='user',
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    expected_parameters = [18, '@gmail.com']

    assert query == "SELECT * FROM `user` WHERE `age` >= %s AND `email` LIKE CONCAT(CHAR(37 USING ascii), %s) ESCAPE '!';"  # noqa: E501  # fmt: skip
    assert parameters == expected_parameters


@mark.unit_testing
def test_criteria_to_mariadb_converter_and_criteria_pagination_left_has_right_none() -> None:
    """
    Test CriteriaToMariadbConverter with AndCriteria where left has pagination, right has none.
    Should use left pagination.
    """
    left_criteria = Criteria(
        filters=[Filter(field='age', operator=Operator.GREATER, value=18)],
        page_size=10,
        page_number=2,
    )
    right_criteria = Criteria(filters=[Filter(field='status', operator=Operator.EQUAL, value='active')])

    and_criteria = left_criteria & right_criteria
    query, parameters = CriteriaToMariadbConverter.convert(
        criteria=and_criteria,
        table='user',
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    expected_query = 'SELECT * FROM `user` WHERE (`age` > %s AND `status` = %s) LIMIT %s OFFSET %s;'  # noqa: E501  # fmt: skip
    expected_parameters = [18, 'active', 10, 10]

    assert query == expected_query
    assert parameters == expected_parameters
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_and_criteria_pagination_left_none_right_has() -> None:
    """
    Test CriteriaToMariadbConverter with AndCriteria where left has no pagination, right has pagination.
    Should fallback to right pagination (NEW BEHAVIOR).
    """
    left_criteria = Criteria(filters=[Filter(field='age', operator=Operator.GREATER, value=18)])
    right_criteria = Criteria(
        filters=[Filter(field='status', operator=Operator.EQUAL, value='active')],
        page_size=15,
        page_number=3,
    )

    and_criteria = left_criteria & right_criteria
    query, parameters = CriteriaToMariadbConverter.convert(
        criteria=and_criteria,
        table='user',
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    expected_query = 'SELECT * FROM `user` WHERE (`age` > %s AND `status` = %s) LIMIT %s OFFSET %s;'  # noqa: E501  # fmt: skip
    expected_parameters = [18, 'active', 15, 30]

    assert query == expected_query
    assert parameters == expected_parameters
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_and_criteria_pagination_both_have() -> None:
    """
    Test CriteriaToMariadbConverter with AndCriteria where both have pagination.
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
    query, parameters = CriteriaToMariadbConverter.convert(
        criteria=and_criteria,
        table='user',
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    expected_query = 'SELECT * FROM `user` WHERE (`age` > %s AND `status` = %s) LIMIT %s OFFSET %s;'  # noqa: E501  # fmt: skip
    expected_parameters = [18, 'active', 10, 10]

    assert query == expected_query
    assert parameters == expected_parameters
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_and_criteria_pagination_both_none() -> None:
    """
    Test CriteriaToMariadbConverter with AndCriteria where neither has pagination.
    Should have no pagination (existing behavior).
    """
    left_criteria = Criteria(filters=[Filter(field='age', operator=Operator.GREATER, value=18)])
    right_criteria = Criteria(filters=[Filter(field='status', operator=Operator.EQUAL, value='active')])

    and_criteria = left_criteria & right_criteria
    query, parameters = CriteriaToMariadbConverter.convert(
        criteria=and_criteria,
        table='user',
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    expected_query = 'SELECT * FROM `user` WHERE (`age` > %s AND `status` = %s);'
    expected_parameters = [18, 'active']

    assert query == expected_query
    assert parameters == expected_parameters
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_or_criteria_pagination_left_has_right_none() -> None:
    """
    Test CriteriaToMariadbConverter with OrCriteria where left has pagination, right has none.
    Should use left pagination.
    """
    left_criteria = Criteria(
        filters=[Filter(field='age', operator=Operator.GREATER, value=18)],
        page_size=10,
        page_number=2,
    )
    right_criteria = Criteria(filters=[Filter(field='status', operator=Operator.EQUAL, value='active')])

    or_criteria = left_criteria | right_criteria
    query, parameters = CriteriaToMariadbConverter.convert(
        criteria=or_criteria,
        table='user',
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    expected_query = 'SELECT * FROM `user` WHERE (`age` > %s OR `status` = %s) LIMIT %s OFFSET %s;'
    expected_parameters = [18, 'active', 10, 10]

    assert query == expected_query
    assert parameters == expected_parameters
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_or_criteria_pagination_left_none_right_has() -> None:
    """
    Test CriteriaToMariadbConverter with OrCriteria where left has no pagination, right has pagination.
    Should fallback to right pagination (NEW BEHAVIOR).
    """
    left_criteria = Criteria(filters=[Filter(field='age', operator=Operator.GREATER, value=18)])
    right_criteria = Criteria(
        filters=[Filter(field='status', operator=Operator.EQUAL, value='active')],
        page_size=15,
        page_number=3,
    )

    or_criteria = left_criteria | right_criteria
    query, parameters = CriteriaToMariadbConverter.convert(
        criteria=or_criteria,
        table='user',
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    expected_query = 'SELECT * FROM `user` WHERE (`age` > %s OR `status` = %s) LIMIT %s OFFSET %s;'
    expected_parameters = [18, 'active', 15, 30]

    assert query == expected_query
    assert parameters == expected_parameters
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_pagination_bounds_check_disabled() -> None:
    """
    Test CriteriaToMariadbConverter with pagination bounds check disabled (should not raise).
    """
    page_size = IntegerMother.positive(max=50000)
    page_number = IntegerMother.positive(max=50000)
    criteria = Criteria(page_size=page_size, page_number=page_number)

    query, parameters = CriteriaToMariadbConverter.convert(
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
    expected_query = 'SELECT * FROM `user` LIMIT %s OFFSET %s;'

    assert query == expected_query
    assert parameters == [page_size, expected_offset]
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_page_size_bounds_exceeded() -> None:
    """
    Test CriteriaToMariadbConverter raises PaginationBoundsError when page_size exceeds limit.
    """
    page_size = IntegerMother.positive()
    page_number = IntegerMother.positive()
    criteria = Criteria(page_size=page_size, page_number=page_number)

    with assert_raises(
        expected_exception=PaginationBoundsError,
        match=f'Pagination <<<page_size>>> <<<{page_size}>>> exceeds maximum allowed value <<<0>>>.',
    ):
        CriteriaToMariadbConverter.convert(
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
def test_criteria_to_mariadb_converter_with_page_number_bounds_exceeded() -> None:
    """
    Test CriteriaToMariadbConverter raises PaginationBoundsError when page_number exceeds limit.
    """
    page_size = IntegerMother.positive()
    page_number = IntegerMother.positive()
    criteria = Criteria(page_size=page_size, page_number=page_number)

    with assert_raises(
        expected_exception=PaginationBoundsError,
        match=f'Pagination <<<page_number>>> <<<{page_number}>>> exceeds maximum allowed value <<<0>>>.',
    ):
        CriteriaToMariadbConverter.convert(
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
def test_criteria_to_mariadb_converter_with_valid_pagination_bounds() -> None:
    """
    Test CriteriaToMariadbConverter with valid pagination parameters within bounds.
    """
    page_size = IntegerMother.positive()
    page_number = IntegerMother.positive()
    criteria = Criteria(page_size=page_size, page_number=page_number)

    query, parameters = CriteriaToMariadbConverter.convert(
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
    expected_query = 'SELECT * FROM `user` LIMIT %s OFFSET %s;'

    assert query == expected_query
    assert parameters == [page_size, expected_offset]
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_none_pagination_bounds_check() -> None:
    """
    Test CriteriaToMariadbConverter with no pagination and bounds checking enabled.
    """
    criteria = CriteriaMother.without_pagination()

    CriteriaToMariadbConverter.convert(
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
def test_criteria_to_mariadb_converter_escape_like_pattern_value_escapes_wildcards() -> None:
    """
    Test MariaDB converter escapes SQL wildcard characters in LIKE pattern values.
    """
    assert CriteriaToMariadbConverter._escape_like_pattern_value(value='100%_off') == '100!%!_off'


@mark.unit_testing
def test_criteria_to_mariadb_converter_escapes_like_wildcards_in_contains_query() -> None:
    """
    Test MariaDB converter escapes wildcard characters for CONTAINS filters.
    """
    criteria = Criteria(filters=[Filter(field='name', operator=Operator.CONTAINS, value='100%')])

    query, parameters = CriteriaToMariadbConverter.convert(
        criteria=criteria,
        table='users',
        check_table_injection=False,
        check_column_injection=False,
        check_criteria_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
        check_pagination_bounds=False,
    )

    assert query == "SELECT * FROM `users` WHERE `name` LIKE CONCAT(CHAR(37 USING ascii), %s, CHAR(37 USING ascii)) ESCAPE '!';"  # noqa: E501  # fmt: skip
    assert parameters == ['100!%']


@mark.unit_testing
def test_criteria_to_mariadb_converter_quote_backtick_identifier_escapes_embedded_backticks() -> None:
    """
    Test MariaDB converter escapes embedded backticks in identifiers.
    """
    assert CriteriaToMariadbConverter._quote_backtick_identifier(identifier='id` OR 1=1 --') == '`id`` OR 1=1 --`'


@mark.unit_testing
def test_criteria_to_mariadb_converter_convert_escapes_embedded_backticks_in_generated_sql() -> None:
    """
    Test MariaDB converter escapes backticks in identifiers used in generated SQL.
    """
    malicious = 'id` OR 1=1 --'
    criteria = Criteria(filters=[Filter(field=malicious, operator=Operator.EQUAL, value=1)])

    query, parameters = CriteriaToMariadbConverter.convert(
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

    assert query == 'SELECT `id`` OR 1=1 --` FROM `id`` OR 1=1 --` WHERE `id`` OR 1=1 --` = %s;'
    assert parameters == [1]


@mark.unit_testing
def test_criteria_to_mariadb_converter_rejects_deep_criteria_composition() -> None:
    """
    Test MariaDB converter rejects criteria trees deeper than the configured maximum.
    """
    nested = Criteria(filters=[Filter(field='name', operator=Operator.EQUAL, value='Doe')])
    for _ in range(CriteriaToMariadbConverter.DEFAULT_MAX_CRITERIA_COMPOSITION_DEPTH + 1):
        other = Criteria(filters=[Filter(field='name', operator=Operator.EQUAL, value='Doe')])
        nested = other & nested

    with assert_raises(
        expected_exception=IntegrityError,
        match='criteria composition depth',
    ):
        CriteriaToMariadbConverter.convert(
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
def test_criteria_to_mariadb_converter_rejects_default_max_page_size() -> None:
    """
    Test MariaDB converter applies default pagination maxima when bounds checking is enabled.
    """
    criteria = Criteria(page_size=CriteriaToMariadbConverter.DEFAULT_MAX_PAGE_SIZE + 1, page_number=1)

    with assert_raises(
        expected_exception=PaginationBoundsError,
        match=f'exceeds maximum allowed value <<<{CriteriaToMariadbConverter.DEFAULT_MAX_PAGE_SIZE}>>>',
    ):
        CriteriaToMariadbConverter.convert(
            criteria=criteria,
            table='users',
            **_sql_allowlist_kwargs(criteria=criteria, table='users'),
        )


@mark.unit_testing
def test_criteria_to_mariadb_converter_validate_criteria_rejects_unmapped_sql_column() -> None:
    """
    Test MariaDB converter rejects mapped SQL columns that are not allowlisted.
    """
    criteria = Criteria(filters=[Filter(field='public_name', operator=Operator.EQUAL, value='Doe')])

    with assert_raises(
        expected_exception=InvalidColumnError,
        match='Invalid column specified <<<secret_column>>>. Valid columns are <<<public_name>>>.',
    ):
        CriteriaToMariadbConverter._validate_criteria(
            criteria=criteria,
            columns_mapping={'public_name': 'secret_column'},
            valid_columns=['public_name'],
        )


@mark.unit_testing
def test_criteria_to_mariadb_converter_and_criteria_depth_counts_boolean_nodes() -> None:
    """
    Test MariaDB converter measures composed criteria depth on boolean nodes only.
    """
    left = Criteria(filters=[Filter(field='name', operator=Operator.EQUAL, value='Doe')])
    right = Criteria(filters=[Filter(field='age', operator=Operator.GREATER_OR_EQUAL, value=18)])
    composed = left & right

    assert CriteriaToMariadbConverter._criteria_composition_depth(criteria=composed) == 1


@mark.unit_testing
def test_criteria_to_mariadb_converter_rejects_large_operator_allowlist() -> None:
    """
    Test MariaDB converter rejects explicit operator allowlists above the configured maximum.
    """
    operators = [Operator.EQUAL] * (CriteriaToMariadbConverter.DEFAULT_MAX_OPERATOR_ALLOWLIST + 1)
    criteria = Criteria(filters=[Filter(field='name', operator=Operator.EQUAL, value='Doe')])

    with assert_raises(
        expected_exception=IntegrityError,
        match='valid_operators exceeds maximum limit',
    ):
        CriteriaToMariadbConverter.convert(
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
def test_criteria_to_mariadb_converter_rejects_large_not_in_list_in_composed_criteria() -> None:
    """
    Test MariaDB converter rejects NOT IN lists above the limit inside composed criteria.
    """
    large_values = list(range(CriteriaToMariadbConverter.DEFAULT_MAX_IN_VALUES + 1))
    inner = Criteria(filters=[Filter(field='status', operator=Operator.NOT_IN, value=large_values)])
    criteria = inner & Criteria(filters=[Filter(field='name', operator=Operator.EQUAL, value='Doe')])

    with assert_raises(
        expected_exception=IntegrityError,
        match='IN values for field <<<status>>>',
    ):
        CriteriaToMariadbConverter.convert(
            criteria=criteria,
            table='users',
            max_in_values=CriteriaToMariadbConverter.DEFAULT_MAX_IN_VALUES,
            check_table_injection=False,
            check_column_injection=False,
            check_criteria_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
            check_pagination_bounds=False,
        )


@mark.unit_testing
def test_criteria_to_mariadb_converter_ignores_non_list_in_values_during_bounds_check() -> None:
    """
    Test MariaDB converter skips IN bounds checks when the filter value is not a list or tuple.
    """
    criteria = Criteria(filters=[Filter(field='status', operator=Operator.IN, value='active')])

    CriteriaToMariadbConverter._ensure_criteria_in_list_sizes(
        criteria=criteria,
        limit=CriteriaToMariadbConverter.DEFAULT_MAX_IN_VALUES,
    )


@mark.unit_testing
def test_mariadb_array_overlap_binds_values_with_overlaps() -> None:
    """
    Test mariadb array overlap binds values with overlaps.
    """
    criteria = Criteria(
        filters=[Filter(field='regions', operator=Operator.OVERLAPS, value=['spain', 'andorra'])]
    ) & Criteria(filters=[Filter(field='name', operator=Operator.EQUAL, value='example')])
    query, parameters = CriteriaToMariadbConverter.convert(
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
    assert 'JSON_OVERLAPS(`regions`, %s)' in query
    assert parameters == [dumps(['spain', 'andorra']), 'example']


@mark.unit_testing
def test_mariadb_array_overlap_binds_values_with_not_overlaps() -> None:
    """
    Test mariadb array overlap binds values with not overlaps.
    """
    criteria = Criteria(
        filters=[Filter(field='regions', operator=Operator.NOT_OVERLAPS, value=['spain', 'andorra'])]
    ) & Criteria(filters=[Filter(field='name', operator=Operator.EQUAL, value='example')])
    query, parameters = CriteriaToMariadbConverter.convert(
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
    assert 'JSON_OVERLAPS(`regions`, %s)' in query
    assert parameters == [dumps(['spain', 'andorra']), 'example']


@mark.unit_testing
def test_mariadb_array_overlap_rejects_invalid_values_with_overlaps_and_empty_list() -> None:
    """
    Test mariadb array overlap rejects invalid values with overlaps and empty list.
    """
    criteria = Criteria(filters=[Filter(field='regions', operator=Operator.OVERLAPS, value=[])])

    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^OVERLAPS and NOT_OVERLAPS require a non\-empty list of values\.$',
    ):
        CriteriaToMariadbConverter.convert(
            criteria=criteria,
            table='catalog',
            valid_columns=['regions'],
            valid_operators=[Operator.OVERLAPS],
            valid_directions=[],
        )


@mark.unit_testing
def test_mariadb_array_overlap_rejects_invalid_values_with_overlaps_and_scalar() -> None:
    """
    Test mariadb array overlap rejects invalid values with overlaps and scalar.
    """
    criteria = Criteria(filters=[Filter(field='regions', operator=Operator.OVERLAPS, value='spain')])

    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^OVERLAPS and NOT_OVERLAPS require a non\-empty list of values\.$',
    ):
        CriteriaToMariadbConverter.convert(
            criteria=criteria,
            table='catalog',
            valid_columns=['regions'],
            valid_operators=[Operator.OVERLAPS],
            valid_directions=[],
        )


@mark.unit_testing
def test_mariadb_array_overlap_rejects_invalid_values_with_overlaps_and_null_element() -> None:
    """
    Test mariadb array overlap rejects invalid values with overlaps and null element.
    """
    criteria = Criteria(filters=[Filter(field='regions', operator=Operator.OVERLAPS, value=[None])])

    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^OVERLAPS and NOT_OVERLAPS require values of one supported scalar type\.$',
    ):
        CriteriaToMariadbConverter.convert(
            criteria=criteria,
            table='catalog',
            valid_columns=['regions'],
            valid_operators=[Operator.OVERLAPS],
            valid_directions=[],
        )


@mark.unit_testing
def test_mariadb_array_overlap_rejects_invalid_values_with_overlaps_and_mixed_elements() -> None:
    """
    Test mariadb array overlap rejects invalid values with overlaps and mixed elements.
    """
    criteria = Criteria(filters=[Filter(field='regions', operator=Operator.OVERLAPS, value=['spain', 1])])

    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^OVERLAPS and NOT_OVERLAPS require values of one supported scalar type\.$',
    ):
        CriteriaToMariadbConverter.convert(
            criteria=criteria,
            table='catalog',
            valid_columns=['regions'],
            valid_operators=[Operator.OVERLAPS],
            valid_directions=[],
        )


@mark.unit_testing
def test_mariadb_array_overlap_rejects_invalid_values_with_overlaps_and_non_finite_element() -> None:
    """
    Test mariadb array overlap rejects invalid values with overlaps and non finite element.
    """
    criteria = Criteria(filters=[Filter(field='regions', operator=Operator.OVERLAPS, value=[float('inf')])])

    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^OVERLAPS and NOT_OVERLAPS require finite numeric values\.$',
    ):
        CriteriaToMariadbConverter.convert(
            criteria=criteria,
            table='catalog',
            valid_columns=['regions'],
            valid_operators=[Operator.OVERLAPS],
            valid_directions=[],
        )


@mark.unit_testing
def test_mariadb_array_overlap_rejects_invalid_values_with_overlaps_and_nested_list() -> None:
    """
    Test mariadb array overlap rejects invalid values with overlaps and nested list.
    """
    criteria = Criteria(filters=[Filter(field='regions', operator=Operator.OVERLAPS, value=[['spain']])])

    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^OVERLAPS and NOT_OVERLAPS require values of one supported scalar type\.$',
    ):
        CriteriaToMariadbConverter.convert(
            criteria=criteria,
            table='catalog',
            valid_columns=['regions'],
            valid_operators=[Operator.OVERLAPS],
            valid_directions=[],
        )


@mark.unit_testing
def test_mariadb_array_overlap_rejects_invalid_values_with_not_overlaps_and_empty_list() -> None:
    """
    Test mariadb array overlap rejects invalid values with not overlaps and empty list.
    """
    criteria = Criteria(filters=[Filter(field='regions', operator=Operator.NOT_OVERLAPS, value=[])])

    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^OVERLAPS and NOT_OVERLAPS require a non\-empty list of values\.$',
    ):
        CriteriaToMariadbConverter.convert(
            criteria=criteria,
            table='catalog',
            valid_columns=['regions'],
            valid_operators=[Operator.NOT_OVERLAPS],
            valid_directions=[],
        )


@mark.unit_testing
def test_mariadb_array_overlap_rejects_invalid_values_with_not_overlaps_and_scalar() -> None:
    """
    Test mariadb array overlap rejects invalid values with not overlaps and scalar.
    """
    criteria = Criteria(filters=[Filter(field='regions', operator=Operator.NOT_OVERLAPS, value='spain')])

    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^OVERLAPS and NOT_OVERLAPS require a non\-empty list of values\.$',
    ):
        CriteriaToMariadbConverter.convert(
            criteria=criteria,
            table='catalog',
            valid_columns=['regions'],
            valid_operators=[Operator.NOT_OVERLAPS],
            valid_directions=[],
        )


@mark.unit_testing
def test_mariadb_array_overlap_rejects_invalid_values_with_not_overlaps_and_null_element() -> None:
    """
    Test mariadb array overlap rejects invalid values with not overlaps and null element.
    """
    criteria = Criteria(filters=[Filter(field='regions', operator=Operator.NOT_OVERLAPS, value=[None])])

    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^OVERLAPS and NOT_OVERLAPS require values of one supported scalar type\.$',
    ):
        CriteriaToMariadbConverter.convert(
            criteria=criteria,
            table='catalog',
            valid_columns=['regions'],
            valid_operators=[Operator.NOT_OVERLAPS],
            valid_directions=[],
        )


@mark.unit_testing
def test_mariadb_array_overlap_rejects_invalid_values_with_not_overlaps_and_mixed_elements() -> None:
    """
    Test mariadb array overlap rejects invalid values with not overlaps and mixed elements.
    """
    criteria = Criteria(filters=[Filter(field='regions', operator=Operator.NOT_OVERLAPS, value=['spain', 1])])

    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^OVERLAPS and NOT_OVERLAPS require values of one supported scalar type\.$',
    ):
        CriteriaToMariadbConverter.convert(
            criteria=criteria,
            table='catalog',
            valid_columns=['regions'],
            valid_operators=[Operator.NOT_OVERLAPS],
            valid_directions=[],
        )


@mark.unit_testing
def test_mariadb_array_overlap_rejects_invalid_values_with_not_overlaps_and_non_finite_element() -> None:
    """
    Test mariadb array overlap rejects invalid values with not overlaps and non finite element.
    """
    criteria = Criteria(filters=[Filter(field='regions', operator=Operator.NOT_OVERLAPS, value=[float('inf')])])

    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^OVERLAPS and NOT_OVERLAPS require finite numeric values\.$',
    ):
        CriteriaToMariadbConverter.convert(
            criteria=criteria,
            table='catalog',
            valid_columns=['regions'],
            valid_operators=[Operator.NOT_OVERLAPS],
            valid_directions=[],
        )


@mark.unit_testing
def test_mariadb_array_overlap_rejects_invalid_values_with_not_overlaps_and_nested_list() -> None:
    """
    Test mariadb array overlap rejects invalid values with not overlaps and nested list.
    """
    criteria = Criteria(filters=[Filter(field='regions', operator=Operator.NOT_OVERLAPS, value=[['spain']])])

    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^OVERLAPS and NOT_OVERLAPS require values of one supported scalar type\.$',
    ):
        CriteriaToMariadbConverter.convert(
            criteria=criteria,
            table='catalog',
            valid_columns=['regions'],
            valid_operators=[Operator.NOT_OVERLAPS],
            valid_directions=[],
        )


@mark.unit_testing
def test_mariadb_array_overlap_obeys_limits_and_allowlists_with_overlaps() -> None:
    """
    Test mariadb array overlap obeys limits and allowlists with overlaps.
    """
    criteria = Criteria(filters=[Filter(field='regions', operator=Operator.OVERLAPS, value=['spain', 'andorra'])])

    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^CriteriaToMariadbConverter IN values for field <<<regions>>> exceeds maximum limit of <<<1>>>\.$',
    ):
        CriteriaToMariadbConverter.convert(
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
        CriteriaToMariadbConverter.convert(
            criteria=criteria,
            table='catalog',
            valid_columns=['regions'],
            valid_operators=[Operator.IN],
            valid_directions=[],
        )


@mark.unit_testing
def test_mariadb_array_overlap_obeys_limits_and_allowlists_with_not_overlaps() -> None:
    """
    Test mariadb array overlap obeys limits and allowlists with not overlaps.
    """
    criteria = Criteria(filters=[Filter(field='regions', operator=Operator.NOT_OVERLAPS, value=['spain', 'andorra'])])

    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^CriteriaToMariadbConverter IN values for field <<<regions>>> exceeds maximum limit of <<<1>>>\.$',
    ):
        CriteriaToMariadbConverter.convert(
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
        CriteriaToMariadbConverter.convert(
            criteria=criteria,
            table='catalog',
            valid_columns=['regions'],
            valid_operators=[Operator.IN],
            valid_directions=[],
        )


@mark.unit_testing
def test_mariadb_json_sort_with_filters_and_pagination() -> None:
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

    query, parameters = CriteriaToMariadbConverter.convert(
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

    assert query == "SELECT * FROM `events` WHERE CASE WHEN JSON_TYPE(JSON_EXTRACT(`metadata`, %s)) = 'STRING' THEN JSON_UNQUOTE(JSON_EXTRACT(`metadata`, %s)) END = %s ORDER BY CASE WHEN JSON_TYPE(JSON_EXTRACT(`metadata`, %s)) = 'STRING' THEN JSON_UNQUOTE(JSON_EXTRACT(`metadata`, %s)) END ASC, `channel` DESC, CASE WHEN JSON_TYPE(JSON_EXTRACT(`metadata`, %s)) = 'STRING' THEN JSON_UNQUOTE(JSON_EXTRACT(`metadata`, %s)) END DESC LIMIT %s OFFSET %s;"  # noqa: E501  # fmt: skip
    assert parameters == [
        path,
        path,
        'openai',
        path,
        path,
        '$."browser"',
        '$."browser"',
        10,
        10,
    ]


@mark.unit_testing
def test_mariadb_json_sort_checks_backing_column_for_criteria_validation() -> None:
    """
    Check the backing JSON column when validating order fields.
    """
    criteria = Criteria(orders=[Order(field='provider', direction=Direction.ASC)])

    with assert_raises(
        expected_exception=InvalidColumnError,
        match=r'^Invalid column specified <<<metadata>>>\. Valid columns are <<<provider>>>\.$',
    ):
        CriteriaToMariadbConverter.convert(
            criteria=criteria,
            table='events',
            columns_mapping={'provider': JsonField(column='metadata', key='provider')},
            valid_columns=['provider'],
            valid_directions=[Direction.ASC],
            check_column_injection=False,
        )


@mark.unit_testing
def test_mariadb_json_sort_checks_direction_allowlist() -> None:
    """
    Reject an order direction that is not allowlisted.
    """
    criteria = Criteria(orders=[Order(field='provider', direction=Direction.ASC)])

    with assert_raises(
        expected_exception=InvalidDirectionError,
        match=r'^Invalid direction specified <<<ASC>>>\. Valid directions are <<<DESC>>>\.$',
    ):
        CriteriaToMariadbConverter.convert(
            criteria=criteria,
            table='events',
            columns_mapping={'provider': JsonField(column='metadata', key='provider')},
            valid_columns=['metadata'],
            valid_directions=[Direction.DESC],
        )


@mark.unit_testing
def test_mariadb_json_sort_without_criteria_validation() -> None:
    """
    Render a mapped JSON order when criteria validation is disabled.
    """
    criteria = Criteria(orders=[Order(field='provider', direction=Direction.ASC)])

    query, parameters = CriteriaToMariadbConverter.convert(
        criteria=criteria,
        table='events',
        columns_mapping={'provider': JsonField(column='metadata', key='provider')},
        valid_columns=['metadata'],
        valid_directions=[Direction.ASC],
        check_criteria_injection=False,
    )

    assert query == "SELECT * FROM `events` ORDER BY CASE WHEN JSON_TYPE(JSON_EXTRACT(`metadata`, %s)) = 'STRING' THEN JSON_UNQUOTE(JSON_EXTRACT(`metadata`, %s)) END ASC;"  # noqa: E501  # fmt: skip
    assert parameters == ['$."provider"', '$."provider"']


@mark.unit_testing
def test_mariadb_json_text_filters_in_composed_criteria() -> None:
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

    query, parameters = CriteriaToMariadbConverter.convert(
        criteria=(provider | source) & ~excluded,
        table='events',
        columns_mapping={'source': 'channel', 'provider': JsonField(column='metadata', key=key)},
        valid_columns=['metadata', 'channel'],
        valid_operators=[Operator.EQUAL, Operator.IN],
        valid_directions=[Direction.ASC],
    )

    assert query == "SELECT * FROM `events` WHERE ((CASE WHEN JSON_TYPE(JSON_EXTRACT(`metadata`, %s)) = 'STRING' THEN JSON_UNQUOTE(JSON_EXTRACT(`metadata`, %s)) END = %s OR `channel` = %s) AND NOT (CASE WHEN JSON_TYPE(JSON_EXTRACT(`metadata`, %s)) = 'STRING' THEN JSON_UNQUOTE(JSON_EXTRACT(`metadata`, %s)) END IN (%s, %s))) ORDER BY `channel` ASC LIMIT %s OFFSET %s;"  # noqa: E501  # fmt: skip
    assert parameters == [
        path,
        path,
        "O'Reilly",
        'web',
        path,
        path,
        'openai',
        'local',
        10,
        10,
    ]


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_equal_field_reference() -> None:
    """
    Test mapped column equality and binding for a separate status filter.
    """
    completed = CriteriaMother.with_filters(
        filters=[Filter(field='completed', operator=Operator.EQUAL, value=FieldReference(field='due'))]
    )
    status = CriteriaMother.with_filters(
        filters=[Filter(field='status', operator=Operator.EQUAL, value='deadlineDatetime')]
    )

    query, parameters = CriteriaToMariadbConverter.convert(
        criteria=completed & status,
        table='tasks',
        columns_mapping={'completed': 'completed_datetime', 'due': 'due_datetime'},
        valid_columns=['completed_datetime', 'due_datetime', 'status'],
        valid_operators=[Operator.EQUAL],
    )

    assert query == 'SELECT * FROM `tasks` WHERE (`completed_datetime` = `due_datetime` AND `status` = %s);'
    assert parameters == ['deadlineDatetime']
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_not_equal_field_reference() -> None:
    """
    Test mapped column inequality and binding for a separate status filter.
    """
    completed = CriteriaMother.with_filters(
        filters=[Filter(field='completed', operator=Operator.NOT_EQUAL, value=FieldReference(field='due'))]
    )
    status = CriteriaMother.with_filters(
        filters=[Filter(field='status', operator=Operator.EQUAL, value='deadlineDatetime')]
    )

    query, parameters = CriteriaToMariadbConverter.convert(
        criteria=completed & status,
        table='tasks',
        columns_mapping={'completed': 'completed_datetime', 'due': 'due_datetime'},
        valid_columns=['completed_datetime', 'due_datetime', 'status'],
        valid_operators=[Operator.NOT_EQUAL, Operator.EQUAL],
    )

    assert query == 'SELECT * FROM `tasks` WHERE (`completed_datetime` != `due_datetime` AND `status` = %s);'
    assert parameters == ['deadlineDatetime']
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_greater_field_reference() -> None:
    """
    Test the GREATER comparison of mapped columns alongside a bound literal.
    """
    completed = CriteriaMother.with_filters(
        filters=[Filter(field='completed', operator=Operator.GREATER, value=FieldReference(field='due'))]
    )
    status = CriteriaMother.with_filters(
        filters=[Filter(field='status', operator=Operator.EQUAL, value='deadlineDatetime')]
    )

    query, parameters = CriteriaToMariadbConverter.convert(
        criteria=completed & status,
        table='tasks',
        columns_mapping={'completed': 'completed_datetime', 'due': 'due_datetime'},
        valid_columns=['completed_datetime', 'due_datetime', 'status'],
        valid_operators=[Operator.GREATER, Operator.EQUAL],
    )

    assert query == 'SELECT * FROM `tasks` WHERE (`completed_datetime` > `due_datetime` AND `status` = %s);'
    assert parameters == ['deadlineDatetime']
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_greater_or_equal_field_reference() -> None:
    """
    Test the GREATER_OR_EQUAL comparison of mapped columns alongside a bound literal.
    """
    completed = CriteriaMother.with_filters(
        filters=[Filter(field='completed', operator=Operator.GREATER_OR_EQUAL, value=FieldReference(field='due'))]
    )
    status = CriteriaMother.with_filters(
        filters=[Filter(field='status', operator=Operator.EQUAL, value='deadlineDatetime')]
    )

    query, parameters = CriteriaToMariadbConverter.convert(
        criteria=completed & status,
        table='tasks',
        columns_mapping={'completed': 'completed_datetime', 'due': 'due_datetime'},
        valid_columns=['completed_datetime', 'due_datetime', 'status'],
        valid_operators=[Operator.GREATER_OR_EQUAL, Operator.EQUAL],
    )

    assert query == 'SELECT * FROM `tasks` WHERE (`completed_datetime` >= `due_datetime` AND `status` = %s);'
    assert parameters == ['deadlineDatetime']
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_less_field_reference() -> None:
    """
    Test the LESS comparison of mapped columns alongside a bound literal.
    """
    completed = CriteriaMother.with_filters(
        filters=[Filter(field='completed', operator=Operator.LESS, value=FieldReference(field='due'))]
    )
    status = CriteriaMother.with_filters(
        filters=[Filter(field='status', operator=Operator.EQUAL, value='deadlineDatetime')]
    )

    query, parameters = CriteriaToMariadbConverter.convert(
        criteria=completed & status,
        table='tasks',
        columns_mapping={'completed': 'completed_datetime', 'due': 'due_datetime'},
        valid_columns=['completed_datetime', 'due_datetime', 'status'],
        valid_operators=[Operator.LESS, Operator.EQUAL],
    )

    assert query == 'SELECT * FROM `tasks` WHERE (`completed_datetime` < `due_datetime` AND `status` = %s);'
    assert parameters == ['deadlineDatetime']
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_less_or_equal_field_reference() -> None:
    """
    Test the LESS_OR_EQUAL comparison of mapped columns alongside a bound literal.
    """
    completed = CriteriaMother.with_filters(
        filters=[Filter(field='completed', operator=Operator.LESS_OR_EQUAL, value=FieldReference(field='due'))]
    )
    status = CriteriaMother.with_filters(
        filters=[Filter(field='status', operator=Operator.EQUAL, value='deadlineDatetime')]
    )

    query, parameters = CriteriaToMariadbConverter.convert(
        criteria=completed & status,
        table='tasks',
        columns_mapping={'completed': 'completed_datetime', 'due': 'due_datetime'},
        valid_columns=['completed_datetime', 'due_datetime', 'status'],
        valid_operators=[Operator.LESS_OR_EQUAL, Operator.EQUAL],
    )

    assert query == 'SELECT * FROM `tasks` WHERE (`completed_datetime` <= `due_datetime` AND `status` = %s);'
    assert parameters == ['deadlineDatetime']
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_between_field_reference() -> None:
    """
    Test a mapped BETWEEN lower bound and bindings for the upper bound and trailing filter.
    """
    criteria = CriteriaMother.with_filters(
        filters=[
            Filter(field='points', operator=Operator.BETWEEN, value=[FieldReference(field='target'), 10]),
            Filter(field='limit', operator=Operator.EQUAL, value=30),
        ]
    )

    query, parameters = CriteriaToMariadbConverter.convert(
        criteria=criteria,
        table='tasks',
        columns_mapping={'target': 'target_points', 'limit': 'max_points'},
        valid_columns=['points', 'target_points', 'max_points'],
        valid_operators=[Operator.BETWEEN, Operator.EQUAL],
    )

    assert query == 'SELECT * FROM `tasks` WHERE `points` BETWEEN `target_points` AND %s AND `max_points` = %s;'
    assert parameters == [10, 30]
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_not_between_field_reference() -> None:
    """
    Test bindings for a NOT_BETWEEN lower bound and trailing filter with a mapped upper bound.
    """
    criteria = CriteriaMother.with_filters(
        filters=[
            Filter(field='points', operator=Operator.NOT_BETWEEN, value=[10, FieldReference(field='target')]),
            Filter(field='limit', operator=Operator.EQUAL, value=30),
        ]
    )

    query, parameters = CriteriaToMariadbConverter.convert(
        criteria=criteria,
        table='tasks',
        columns_mapping={'target': 'target_points', 'limit': 'max_points'},
        valid_columns=['points', 'target_points', 'max_points'],
        valid_operators=[Operator.NOT_BETWEEN, Operator.EQUAL],
    )

    assert query == 'SELECT * FROM `tasks` WHERE `points` NOT BETWEEN %s AND `target_points` AND `max_points` = %s;'
    assert parameters == [10, 30]
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_in_field_reference() -> None:
    """
    Test IN bindings in operand order around a mapped field reference.
    """
    criteria = CriteriaMother.with_filters(
        filters=[
            Filter(field='points', operator=Operator.IN, value=[10, FieldReference(field='target'), 20]),
            Filter(field='limit', operator=Operator.EQUAL, value=30),
        ]
    )

    query, parameters = CriteriaToMariadbConverter.convert(
        criteria=criteria,
        table='tasks',
        columns_mapping={'target': 'target_points', 'limit': 'max_points'},
        valid_columns=['points', 'target_points', 'max_points'],
        valid_operators=[Operator.IN, Operator.EQUAL],
    )

    assert query == 'SELECT * FROM `tasks` WHERE `points` IN (%s, `target_points`, %s) AND `max_points` = %s;'
    assert parameters == [10, 20, 30]
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_not_in_field_reference() -> None:
    """
    Test a single field reference as the sole NOT_IN operand.
    """
    criteria = CriteriaMother.with_filters(
        filters=[
            Filter(field='points', operator=Operator.NOT_IN, value=FieldReference(field='target')),
            Filter(field='limit', operator=Operator.EQUAL, value=30),
        ]
    )

    query, parameters = CriteriaToMariadbConverter.convert(
        criteria=criteria,
        table='tasks',
        columns_mapping={'target': 'target_points', 'limit': 'max_points'},
        valid_columns=['points', 'target_points', 'max_points'],
        valid_operators=[Operator.NOT_IN, Operator.EQUAL],
    )

    assert query == 'SELECT * FROM `tasks` WHERE `points` NOT IN (`target_points`) AND `max_points` = %s;'
    assert parameters == [30]
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_like_field_reference() -> None:
    """
    Test LIKE with a referenced value whose wildcard characters are escaped.
    """
    criteria = CriteriaMother.with_filters(
        filters=[Filter(field='content', operator=Operator.LIKE, value=FieldReference(field='needle'))]
    )

    query, parameters = CriteriaToMariadbConverter.convert(
        criteria=criteria,
        table='tasks',
        valid_columns=['content', 'needle'],
        valid_operators=[Operator.LIKE],
    )

    assert query == "SELECT * FROM `tasks` WHERE `content` LIKE REPLACE(REPLACE(REPLACE(`needle`, '!', '!!'), CHAR(37 USING ascii), CONCAT('!', CHAR(37 USING ascii))), '_', '!_') ESCAPE '!';"  # noqa: E501 # fmt: skip
    assert parameters == []
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_not_like_field_reference() -> None:
    """
    Test NOT_LIKE with a referenced value whose wildcard characters are escaped.
    """
    criteria = CriteriaMother.with_filters(
        filters=[Filter(field='content', operator=Operator.NOT_LIKE, value=FieldReference(field='needle'))]
    )

    query, parameters = CriteriaToMariadbConverter.convert(
        criteria=criteria,
        table='tasks',
        valid_columns=['content', 'needle'],
        valid_operators=[Operator.NOT_LIKE],
    )

    assert query == "SELECT * FROM `tasks` WHERE `content` NOT LIKE REPLACE(REPLACE(REPLACE(`needle`, '!', '!!'), CHAR(37 USING ascii), CONCAT('!', CHAR(37 USING ascii))), '_', '!_') ESCAPE '!';"  # noqa: E501 # fmt: skip
    assert parameters == []
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_contains_field_reference() -> None:
    """
    Test CONTAINS with an escaped referenced value between two wildcards.
    """
    criteria = CriteriaMother.with_filters(
        filters=[Filter(field='content', operator=Operator.CONTAINS, value=FieldReference(field='needle'))]
    )

    query, parameters = CriteriaToMariadbConverter.convert(
        criteria=criteria,
        table='tasks',
        valid_columns=['content', 'needle'],
        valid_operators=[Operator.CONTAINS],
    )

    assert query == "SELECT * FROM `tasks` WHERE `content` LIKE CONCAT(CHAR(37 USING ascii), REPLACE(REPLACE(REPLACE(`needle`, '!', '!!'), CHAR(37 USING ascii), CONCAT('!', CHAR(37 USING ascii))), '_', '!_'), CHAR(37 USING ascii)) ESCAPE '!';"  # noqa: E501 # fmt: skip
    assert parameters == []
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_not_contains_field_reference() -> None:
    """
    Test NOT_CONTAINS with an escaped referenced value between two wildcards.
    """
    criteria = CriteriaMother.with_filters(
        filters=[Filter(field='content', operator=Operator.NOT_CONTAINS, value=FieldReference(field='needle'))]
    )

    query, parameters = CriteriaToMariadbConverter.convert(
        criteria=criteria,
        table='tasks',
        valid_columns=['content', 'needle'],
        valid_operators=[Operator.NOT_CONTAINS],
    )

    assert query == "SELECT * FROM `tasks` WHERE `content` NOT LIKE CONCAT(CHAR(37 USING ascii), REPLACE(REPLACE(REPLACE(`needle`, '!', '!!'), CHAR(37 USING ascii), CONCAT('!', CHAR(37 USING ascii))), '_', '!_'), CHAR(37 USING ascii)) ESCAPE '!';"  # noqa: E501 # fmt: skip
    assert parameters == []
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_starts_with_field_reference() -> None:
    """
    Test STARTS_WITH with an escaped referenced value followed by a wildcard.
    """
    criteria = CriteriaMother.with_filters(
        filters=[Filter(field='content', operator=Operator.STARTS_WITH, value=FieldReference(field='needle'))]
    )

    query, parameters = CriteriaToMariadbConverter.convert(
        criteria=criteria,
        table='tasks',
        valid_columns=['content', 'needle'],
        valid_operators=[Operator.STARTS_WITH],
    )

    assert query == "SELECT * FROM `tasks` WHERE `content` LIKE CONCAT(REPLACE(REPLACE(REPLACE(`needle`, '!', '!!'), CHAR(37 USING ascii), CONCAT('!', CHAR(37 USING ascii))), '_', '!_'), CHAR(37 USING ascii)) ESCAPE '!';"  # noqa: E501 # fmt: skip
    assert parameters == []
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_not_starts_with_field_reference() -> None:
    """
    Test NOT_STARTS_WITH with an escaped referenced value followed by a wildcard.
    """
    criteria = CriteriaMother.with_filters(
        filters=[Filter(field='content', operator=Operator.NOT_STARTS_WITH, value=FieldReference(field='needle'))]
    )

    query, parameters = CriteriaToMariadbConverter.convert(
        criteria=criteria,
        table='tasks',
        valid_columns=['content', 'needle'],
        valid_operators=[Operator.NOT_STARTS_WITH],
    )

    assert query == "SELECT * FROM `tasks` WHERE `content` NOT LIKE CONCAT(REPLACE(REPLACE(REPLACE(`needle`, '!', '!!'), CHAR(37 USING ascii), CONCAT('!', CHAR(37 USING ascii))), '_', '!_'), CHAR(37 USING ascii)) ESCAPE '!';"  # noqa: E501 # fmt: skip
    assert parameters == []
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_ends_with_field_reference() -> None:
    """
    Test ENDS_WITH with an escaped referenced value preceded by a wildcard.
    """
    criteria = CriteriaMother.with_filters(
        filters=[Filter(field='content', operator=Operator.ENDS_WITH, value=FieldReference(field='needle'))]
    )

    query, parameters = CriteriaToMariadbConverter.convert(
        criteria=criteria,
        table='tasks',
        valid_columns=['content', 'needle'],
        valid_operators=[Operator.ENDS_WITH],
    )

    assert query == "SELECT * FROM `tasks` WHERE `content` LIKE CONCAT(CHAR(37 USING ascii), REPLACE(REPLACE(REPLACE(`needle`, '!', '!!'), CHAR(37 USING ascii), CONCAT('!', CHAR(37 USING ascii))), '_', '!_')) ESCAPE '!';"  # noqa: E501 # fmt: skip
    assert parameters == []
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_not_ends_with_field_reference() -> None:
    """
    Test NOT_ENDS_WITH with an escaped referenced value preceded by a wildcard.
    """
    criteria = CriteriaMother.with_filters(
        filters=[Filter(field='content', operator=Operator.NOT_ENDS_WITH, value=FieldReference(field='needle'))]
    )

    query, parameters = CriteriaToMariadbConverter.convert(
        criteria=criteria,
        table='tasks',
        valid_columns=['content', 'needle'],
        valid_operators=[Operator.NOT_ENDS_WITH],
    )

    assert query == "SELECT * FROM `tasks` WHERE `content` NOT LIKE CONCAT(CHAR(37 USING ascii), REPLACE(REPLACE(REPLACE(`needle`, '!', '!!'), CHAR(37 USING ascii), CONCAT('!', CHAR(37 USING ascii))), '_', '!_')) ESCAPE '!';"  # noqa: E501 # fmt: skip
    assert parameters == []
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_overlaps_field_reference() -> None:
    """
    Test OVERLAPS between two JSON array columns.
    """
    criteria = CriteriaMother.with_filters(
        filters=[Filter(field='tags', operator=Operator.OVERLAPS, value=FieldReference(field='wanted'))]
    )

    query, parameters = CriteriaToMariadbConverter.convert(
        criteria=criteria,
        table='tasks',
        valid_columns=['tags', 'wanted'],
        valid_operators=[Operator.OVERLAPS],
    )

    assert query == 'SELECT * FROM `tasks` WHERE JSON_OVERLAPS(`tags`, `wanted`);'
    assert parameters == []
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_not_overlaps_field_reference() -> None:
    """
    Test NOT_OVERLAPS between two JSON array columns.
    """
    criteria = CriteriaMother.with_filters(
        filters=[Filter(field='tags', operator=Operator.NOT_OVERLAPS, value=FieldReference(field='wanted'))]
    )

    query, parameters = CriteriaToMariadbConverter.convert(
        criteria=criteria,
        table='tasks',
        valid_columns=['tags', 'wanted'],
        valid_operators=[Operator.NOT_OVERLAPS],
    )

    assert query == 'SELECT * FROM `tasks` WHERE NOT (JSON_OVERLAPS(`tags`, `wanted`));'
    assert parameters == []
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_field_reference_rejects_forbidden_column_in_nested_criteria() -> None:
    """
    Test that a forbidden mapped field reference in negated criteria raises InvalidColumnError.
    """
    comparison = CriteriaMother.with_filters(
        filters=[Filter(field='completed_datetime', operator=Operator.GREATER, value=FieldReference(field='due'))]
    )

    with assert_raises(
        expected_exception=InvalidColumnError,
        match=r'^Invalid column specified <<<due_datetime>>>\. Valid columns are <<<completed_datetime, due>>>\.$',
    ):
        CriteriaToMariadbConverter.convert(
            criteria=~comparison,
            table='tasks',
            columns_mapping={'due': 'due_datetime'},
            check_column_injection=False,
            valid_columns=['completed_datetime', 'due'],
            valid_operators=[Operator.GREATER],
        )


@mark.unit_testing
def test_criteria_to_mariadb_converter_field_reference_counts_singleton_against_membership_limit() -> None:
    """
    Test that a single field reference counts as one membership operand.
    """
    criteria = CriteriaMother.with_filters(
        filters=[Filter(field='points', operator=Operator.IN, value=FieldReference(field='maximum'))]
    )

    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^CriteriaToMariadbConverter IN values for field <<<points>>> exceeds maximum limit of <<<0>>>\.$',
    ):
        CriteriaToMariadbConverter.convert(criteria=criteria, table='tasks', max_in_values=0)


@mark.unit_testing
def test_criteria_to_mariadb_converter_field_reference_rejects_forbidden_column_in_membership_list() -> None:
    """
    Test that a forbidden mapped field reference among literal operands raises InvalidColumnError.
    """
    criteria = CriteriaMother.with_filters(
        filters=[Filter(field='points', operator=Operator.IN, value=[10, FieldReference(field='maximum')])]
    )

    with assert_raises(
        expected_exception=InvalidColumnError,
        match=r'^Invalid column specified <<<max_points>>>\. Valid columns are <<<points, maximum>>>\.$',
    ):
        CriteriaToMariadbConverter.convert(
            criteria=criteria,
            table='tasks',
            columns_mapping={'maximum': 'max_points'},
            check_column_injection=False,
            valid_columns=['points', 'maximum'],
            valid_operators=[Operator.IN],
        )


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_case_insensitive_contains() -> None:
    """
    Test that CONTAINS compares text without regard to case and binds the operand.
    """
    criteria = CriteriaMother.with_filters(
        filters=[Filter(field='sample', operator=Operator.CONTAINS, value='MaC%_!', ignore_case=True)],
    )

    query, parameters = CriteriaToMariadbConverter.convert(
        criteria=criteria,
        table='samples',
        valid_columns=['sample'],
        valid_operators=[Operator.CONTAINS],
    )

    assert 'LOWER(' in query
    assert ' LIKE ' in query
    assert 'MaC' not in query
    assert query.count('%s') == len(parameters)
    assert parameters == ['MaC!%!_!!']
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_case_insensitive_not_contains() -> None:
    """
    Test that NOT_CONTAINS compares text without regard to case and binds the operand.
    """
    criteria = CriteriaMother.with_filters(
        filters=[Filter(field='sample', operator=Operator.NOT_CONTAINS, value='MaC%_!', ignore_case=True)],
    )

    query, parameters = CriteriaToMariadbConverter.convert(
        criteria=criteria,
        table='samples',
        valid_columns=['sample'],
        valid_operators=[Operator.NOT_CONTAINS],
    )

    assert 'LOWER(' in query
    assert ' NOT LIKE ' in query
    assert 'MaC' not in query
    assert query.count('%s') == len(parameters)
    assert parameters == ['MaC!%!_!!']
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_case_insensitive_starts_with() -> None:
    """
    Test that STARTS_WITH compares text without regard to case and binds the operand.
    """
    criteria = CriteriaMother.with_filters(
        filters=[Filter(field='sample', operator=Operator.STARTS_WITH, value='MaC%_!', ignore_case=True)],
    )

    query, parameters = CriteriaToMariadbConverter.convert(
        criteria=criteria,
        table='samples',
        valid_columns=['sample'],
        valid_operators=[Operator.STARTS_WITH],
    )

    assert 'LOWER(' in query
    assert ' LIKE ' in query
    assert 'MaC' not in query
    assert query.count('%s') == len(parameters)
    assert parameters == ['MaC!%!_!!']
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_case_insensitive_not_starts_with() -> None:
    """
    Test that NOT_STARTS_WITH compares text without regard to case and binds the operand.
    """
    criteria = CriteriaMother.with_filters(
        filters=[Filter(field='sample', operator=Operator.NOT_STARTS_WITH, value='MaC%_!', ignore_case=True)],
    )

    query, parameters = CriteriaToMariadbConverter.convert(
        criteria=criteria,
        table='samples',
        valid_columns=['sample'],
        valid_operators=[Operator.NOT_STARTS_WITH],
    )

    assert 'LOWER(' in query
    assert ' NOT LIKE ' in query
    assert 'MaC' not in query
    assert query.count('%s') == len(parameters)
    assert parameters == ['MaC!%!_!!']
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_case_insensitive_ends_with() -> None:
    """
    Test that ENDS_WITH compares text without regard to case and binds the operand.
    """
    criteria = CriteriaMother.with_filters(
        filters=[Filter(field='sample', operator=Operator.ENDS_WITH, value='MaC%_!', ignore_case=True)],
    )

    query, parameters = CriteriaToMariadbConverter.convert(
        criteria=criteria,
        table='samples',
        valid_columns=['sample'],
        valid_operators=[Operator.ENDS_WITH],
    )

    assert 'LOWER(' in query
    assert ' LIKE ' in query
    assert 'MaC' not in query
    assert query.count('%s') == len(parameters)
    assert parameters == ['MaC!%!_!!']
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_case_insensitive_not_ends_with() -> None:
    """
    Test that NOT_ENDS_WITH compares text without regard to case and binds the operand.
    """
    criteria = CriteriaMother.with_filters(
        filters=[Filter(field='sample', operator=Operator.NOT_ENDS_WITH, value='MaC%_!', ignore_case=True)],
    )

    query, parameters = CriteriaToMariadbConverter.convert(
        criteria=criteria,
        table='samples',
        valid_columns=['sample'],
        valid_operators=[Operator.NOT_ENDS_WITH],
    )

    assert 'LOWER(' in query
    assert ' NOT LIKE ' in query
    assert 'MaC' not in query
    assert query.count('%s') == len(parameters)
    assert parameters == ['MaC!%!_!!']
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_case_insensitive_equal() -> None:
    """
    Test that EQUAL compares text without regard to case and binds the operand.
    """
    criteria = CriteriaMother.with_filters(
        filters=[Filter(field='sample', operator=Operator.EQUAL, value='MaC%_!', ignore_case=True)],
    )

    query, parameters = CriteriaToMariadbConverter.convert(
        criteria=criteria,
        table='samples',
        valid_columns=['sample'],
        valid_operators=[Operator.EQUAL],
    )

    assert 'LOWER(' in query
    assert ' = ' in query
    assert 'MaC' not in query
    assert query.count('%s') == len(parameters)
    assert parameters == ['MaC%_!']
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_case_insensitive_not_equal() -> None:
    """
    Test that NOT_EQUAL compares text without regard to case and binds the operand.
    """
    criteria = CriteriaMother.with_filters(
        filters=[Filter(field='sample', operator=Operator.NOT_EQUAL, value='MaC%_!', ignore_case=True)],
    )

    query, parameters = CriteriaToMariadbConverter.convert(
        criteria=criteria,
        table='samples',
        valid_columns=['sample'],
        valid_operators=[Operator.NOT_EQUAL],
    )

    assert 'LOWER(' in query
    assert ' != ' in query
    assert 'MaC' not in query
    assert query.count('%s') == len(parameters)
    assert parameters == ['MaC%_!']
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_case_insensitive_in() -> None:
    """
    Test that IN compares text without regard to case and binds the operand.
    """
    criteria = CriteriaMother.with_filters(
        filters=[Filter(field='sample', operator=Operator.IN, value=['MaC', 'TeSt'], ignore_case=True)],
    )

    query, parameters = CriteriaToMariadbConverter.convert(
        criteria=criteria,
        table='samples',
        valid_columns=['sample'],
        valid_operators=[Operator.IN],
    )

    assert 'LOWER(' in query
    assert ' IN ' in query
    assert 'MaC' not in query
    assert query.count('%s') == len(parameters)
    assert parameters == ['MaC', 'TeSt']
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_case_insensitive_not_in() -> None:
    """
    Test that NOT_IN compares text without regard to case and binds the operand.
    """
    criteria = CriteriaMother.with_filters(
        filters=[Filter(field='sample', operator=Operator.NOT_IN, value=['MaC', 'TeSt'], ignore_case=True)],
    )

    query, parameters = CriteriaToMariadbConverter.convert(
        criteria=criteria,
        table='samples',
        valid_columns=['sample'],
        valid_operators=[Operator.NOT_IN],
    )

    assert 'LOWER(' in query
    assert ' NOT IN ' in query
    assert 'MaC' not in query
    assert query.count('%s') == len(parameters)
    assert parameters == ['MaC', 'TeSt']
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_case_insensitive_overlaps() -> None:
    """
    Test that OVERLAPS compares text without regard to case and binds the operand.
    """
    criteria = CriteriaMother.with_filters(
        filters=[Filter(field='sample', operator=Operator.OVERLAPS, value=['MaC', 'TeSt'], ignore_case=True)],
    )

    query, parameters = CriteriaToMariadbConverter.convert(
        criteria=criteria,
        table='samples',
        valid_columns=['sample'],
        valid_operators=[Operator.OVERLAPS],
    )

    assert 'LOWER(' in query
    assert ' EXISTS ' in query
    assert 'MaC' not in query
    assert query.count('%s') == len(parameters)
    assert parameters == [dumps(['MaC', 'TeSt'])]
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_case_insensitive_not_overlaps() -> None:
    """
    Test that NOT_OVERLAPS compares text without regard to case and binds the operand.
    """
    criteria = CriteriaMother.with_filters(
        filters=[Filter(field='sample', operator=Operator.NOT_OVERLAPS, value=['MaC', 'TeSt'], ignore_case=True)],
    )

    query, parameters = CriteriaToMariadbConverter.convert(
        criteria=criteria,
        table='samples',
        valid_columns=['sample'],
        valid_operators=[Operator.NOT_OVERLAPS],
    )

    assert 'LOWER(' in query
    assert 'NOT (' in query
    assert 'MaC' not in query
    assert query.count('%s') == len(parameters)
    assert parameters == [dumps(['MaC', 'TeSt'])]
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_rejects_case_insensitive_overlap_on_a_json_field() -> None:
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
        CriteriaToMariadbConverter.convert(
            criteria=criteria,
            table='samples',
            columns_mapping={'tags': JsonField(column='metadata', key='tags')},
            valid_columns=['metadata'],
            valid_operators=[Operator.OVERLAPS],
        )


@mark.unit_testing
def test_criteria_to_mariadb_converter_rejects_overlap_on_a_json_field() -> None:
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
        CriteriaToMariadbConverter.convert(
            criteria=criteria,
            table='samples',
            columns_mapping={'tags': JsonField(column='metadata', key='tags')},
            valid_columns=['metadata'],
            valid_operators=[Operator.OVERLAPS],
        )


@mark.unit_testing
def test_criteria_to_mariadb_converter_rejects_not_overlap_on_a_json_field() -> None:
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
        CriteriaToMariadbConverter.convert(
            criteria=criteria,
            table='samples',
            columns_mapping={'tags': JsonField(column='metadata', key='tags')},
            valid_columns=['metadata'],
            valid_operators=[Operator.NOT_OVERLAPS],
        )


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
def test_criteria_to_mariadb_converter_field_rule_allows_listed_operator_without_parsing_value() -> None:
    """
    Test CriteriaToMariadbConverter accepts an operator listed in the field rule and does not run the rule parser.
    """
    query, parameters = CriteriaToMariadbConverter.convert(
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

    assert query == 'SELECT * FROM `user` WHERE `status` = %s;'  # noqa: S608
    assert parameters == ['active']
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_field_rule_uses_criteria_field_before_columns_mapping() -> None:
    """
    Test CriteriaToMariadbConverter looks up field rules by criteria field name, before columns_mapping is applied.
    """
    query, parameters = CriteriaToMariadbConverter.convert(
        criteria=Criteria(filters=[Filter(field='status', operator=Operator.EQUAL, value='active')]),
        table='user',
        columns_mapping={'status': 'user_status'},
        valid_columns=['user_status'],
        valid_operators=[Operator.EQUAL],
        field_rules={'status': FilterFieldRule(operators={Operator.EQUAL})},
    )

    assert query == 'SELECT * FROM `user` WHERE `user_status` = %s;'  # noqa: S608
    assert parameters == ['active']
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_field_rule_rejects_operator_not_in_rule() -> None:
    """
    Test CriteriaToMariadbConverter rejects an operator that is missing from its field rule.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match='CriteriaToMariadbConverter filter field <<<status>>> does not allow operator <<<CONTAINS>>>. Allowed operators are <<<EQUAL, IN>>>.',  # noqa: E501
    ):
        CriteriaToMariadbConverter.convert(
            criteria=Criteria(filters=[Filter(field='status', operator=Operator.CONTAINS, value='act')]),
            table='user',
            valid_columns=['status'],
            valid_operators=[Operator.EQUAL, Operator.IN, Operator.CONTAINS],
            field_rules={'status': FilterFieldRule(operators={Operator.EQUAL, Operator.IN})},
        )


@mark.unit_testing
def test_criteria_to_mariadb_converter_field_rule_requires_rule_for_every_field() -> None:
    """
    Test CriteriaToMariadbConverter requires a field rule for every filter field when field rules are configured.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match='CriteriaToMariadbConverter filter field <<<name>>> has no field rule.',
    ):
        CriteriaToMariadbConverter.convert(
            criteria=Criteria(filters=[Filter(field='name', operator=Operator.EQUAL, value='Doe')]),
            table='user',
            valid_columns=['status', 'name'],
            valid_operators=[Operator.EQUAL],
            field_rules={'status': FilterFieldRule(operators={Operator.EQUAL})},
        )


@mark.unit_testing
def test_criteria_to_mariadb_converter_field_rule_checks_filters_inside_composed_criteria() -> None:
    """
    Test CriteriaToMariadbConverter applies field rules to filters nested in OR and NOT criteria.
    """
    active = Criteria(filters=[Filter(field='status', operator=Operator.EQUAL, value='active')])
    not_archived = ~Criteria(filters=[Filter(field='status', operator=Operator.CONTAINS, value='archived')])

    with assert_raises(
        expected_exception=IntegrityError,
        match='CriteriaToMariadbConverter filter field <<<status>>> does not allow operator <<<CONTAINS>>>. Allowed operators are <<<EQUAL>>>.',  # noqa: E501
    ):
        CriteriaToMariadbConverter.convert(
            criteria=active | not_archived,
            table='user',
            valid_columns=['status'],
            valid_operators=[Operator.EQUAL, Operator.CONTAINS],
            field_rules={'status': FilterFieldRule(operators={Operator.EQUAL})},
        )


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_case_insensitive_contains_on_a_json_field() -> None:
    """
    Test that case-insensitive CONTAINS extracts JSON strings and binds the path and search value.
    """
    criteria = CriteriaMother.with_filters(
        filters=[Filter(field='provider', operator=Operator.CONTAINS, value='PENA', ignore_case=True)]
    )

    query, parameters = CriteriaToMariadbConverter.convert(
        criteria=criteria,
        table='samples',
        columns_mapping={'provider': JsonField(column='metadata', key='provider')},
        valid_columns=['metadata'],
        valid_operators=[Operator.CONTAINS],
    )

    assert query == "SELECT * FROM `samples` WHERE CAST(LOWER(CONVERT(CASE WHEN JSON_TYPE(JSON_EXTRACT(`metadata`, %s)) = 'STRING' THEN JSON_UNQUOTE(JSON_EXTRACT(`metadata`, %s)) END USING utf8mb4) COLLATE utf8mb4_bin) AS BINARY) LIKE CONCAT(CHAR(37 USING ascii), CAST(LOWER(CONVERT(%s USING utf8mb4) COLLATE utf8mb4_bin) AS BINARY), CHAR(37 USING ascii)) ESCAPE '!';"  # noqa: E501  # fmt: skip
    assert parameters == ['$."provider"', '$."provider"', 'PENA']
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_case_insensitive_equal_on_a_json_field() -> None:
    """
    Test that case-insensitive EQUAL extracts JSON strings and binds the path and search value.
    """
    criteria = CriteriaMother.with_filters(
        filters=[Filter(field='provider', operator=Operator.EQUAL, value='123', ignore_case=True)]
    )

    query, parameters = CriteriaToMariadbConverter.convert(
        criteria=criteria,
        table='samples',
        columns_mapping={'provider': JsonField(column='metadata', key='provider')},
        valid_columns=['metadata'],
        valid_operators=[Operator.EQUAL],
    )

    assert query == "SELECT * FROM `samples` WHERE CAST(LOWER(CONVERT(CASE WHEN JSON_TYPE(JSON_EXTRACT(`metadata`, %s)) = 'STRING' THEN JSON_UNQUOTE(JSON_EXTRACT(`metadata`, %s)) END USING utf8mb4) COLLATE utf8mb4_bin) AS BINARY) = CAST(LOWER(CONVERT(%s USING utf8mb4) COLLATE utf8mb4_bin) AS BINARY);"  # noqa: E501  # fmt: skip
    assert parameters == ['$."provider"', '$."provider"', '123']
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_case_insensitive_in_on_a_json_field() -> None:
    """
    Test that case-insensitive IN extracts JSON strings and binds the path and search value.
    """
    criteria = CriteriaMother.with_filters(
        filters=[Filter(field='provider', operator=Operator.IN, value=['OPENAI'], ignore_case=True)]
    )

    query, parameters = CriteriaToMariadbConverter.convert(
        criteria=criteria,
        table='samples',
        columns_mapping={'provider': JsonField(column='metadata', key='provider')},
        valid_columns=['metadata'],
        valid_operators=[Operator.IN],
    )

    assert query == "SELECT * FROM `samples` WHERE CAST(LOWER(CONVERT(CASE WHEN JSON_TYPE(JSON_EXTRACT(`metadata`, %s)) = 'STRING' THEN JSON_UNQUOTE(JSON_EXTRACT(`metadata`, %s)) END USING utf8mb4) COLLATE utf8mb4_bin) AS BINARY) IN (CAST(LOWER(CONVERT(%s USING utf8mb4) COLLATE utf8mb4_bin) AS BINARY));"  # noqa: E501  # fmt: skip
    assert parameters == ['$."provider"', '$."provider"', 'OPENAI']
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_case_insensitive_not_in_on_a_json_field() -> None:
    """
    Test that case-insensitive NOT_IN extracts JSON strings and binds the path and search value.
    """
    criteria = CriteriaMother.with_filters(
        filters=[Filter(field='provider', operator=Operator.NOT_IN, value=['OPENAI'], ignore_case=True)]
    )

    query, parameters = CriteriaToMariadbConverter.convert(
        criteria=criteria,
        table='samples',
        columns_mapping={'provider': JsonField(column='metadata', key='provider')},
        valid_columns=['metadata'],
        valid_operators=[Operator.NOT_IN],
    )

    assert query == "SELECT * FROM `samples` WHERE CAST(LOWER(CONVERT(CASE WHEN JSON_TYPE(JSON_EXTRACT(`metadata`, %s)) = 'STRING' THEN JSON_UNQUOTE(JSON_EXTRACT(`metadata`, %s)) END USING utf8mb4) COLLATE utf8mb4_bin) AS BINARY) NOT IN (CAST(LOWER(CONVERT(%s USING utf8mb4) COLLATE utf8mb4_bin) AS BINARY));"  # noqa: E501  # fmt: skip
    assert parameters == ['$."provider"', '$."provider"', 'OPENAI']
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_mariadb_json_filter_treats_dotted_keys_as_literal() -> None:
    """
    Bind the key with punctuation as one quoted JSON path segment.
    """
    criteria = Criteria(filters=[Filter(field='provider', operator=Operator.EQUAL, value='openai')])

    query, parameters = CriteriaToMariadbConverter.convert(
        criteria=criteria,
        table='events',
        columns=['id'],
        columns_mapping={'provider': JsonField(column='metadata', key="provider.name's")},
        valid_columns=['id', 'metadata'],
        valid_operators=[Operator.EQUAL],
    )

    assert query == "SELECT `id` FROM `events` WHERE CASE WHEN JSON_TYPE(JSON_EXTRACT(`metadata`, %s)) = 'STRING' THEN JSON_UNQUOTE(JSON_EXTRACT(`metadata`, %s)) END = %s;"  # noqa: E501  # fmt: skip
    assert parameters == ['$."provider.name\'s"', '$."provider.name\'s"', 'openai']


@mark.unit_testing
def test_mariadb_json_filter_renders_inequality_for_text() -> None:
    """
    Render inequality against the text-only JSON expression.
    """
    criteria = Criteria(filters=[Filter(field='provider', operator=Operator.NOT_EQUAL, value='openai')])

    query, parameters = CriteriaToMariadbConverter.convert(
        criteria=criteria,
        table='events',
        columns_mapping={'provider': JsonField(column='metadata', key='provider')},
        valid_columns=['metadata'],
        valid_operators=[Operator.NOT_EQUAL],
    )

    assert query == "SELECT * FROM `events` WHERE CASE WHEN JSON_TYPE(JSON_EXTRACT(`metadata`, %s)) = 'STRING' THEN JSON_UNQUOTE(JSON_EXTRACT(`metadata`, %s)) END != %s;"  # noqa: E501  # fmt: skip
    assert parameters == ['$."provider"', '$."provider"', 'openai']


@mark.unit_testing
def test_mariadb_json_filter_binds_each_not_in_value() -> None:
    """
    Bind the JSON key or path and each value in the exclusion list.
    """
    criteria = Criteria(filters=[Filter(field='provider', operator=Operator.NOT_IN, value=('chrome', 'true'))])

    query, parameters = CriteriaToMariadbConverter.convert(
        criteria=criteria,
        table='events',
        columns_mapping={'provider': JsonField(column='metadata', key='provider')},
        valid_columns=['metadata'],
        valid_operators=[Operator.NOT_IN],
    )

    assert query == "SELECT * FROM `events` WHERE CASE WHEN JSON_TYPE(JSON_EXTRACT(`metadata`, %s)) = 'STRING' THEN JSON_UNQUOTE(JSON_EXTRACT(`metadata`, %s)) END NOT IN (%s, %s);"  # noqa: E501  # fmt: skip
    assert parameters == ['$."provider"', '$."provider"', 'chrome', 'true']


@mark.unit_testing
def test_mariadb_overlap_with_pagination() -> None:
    """
    Test overlap generates a filter before ordering and pagination.
    """
    criteria = Criteria(
        filters=[Filter(field='regions', operator=Operator.OVERLAPS, value=['spain', 'andorra'])]
    ) & Criteria(orders=[Order(field='name', direction=Direction.ASC)], page_size=2, page_number=1)

    query, parameters = CriteriaToMariadbConverter.convert(
        criteria=criteria,
        table='catalog',
        columns=['name'],
        valid_columns=['name', 'regions'],
        valid_operators=[Operator.OVERLAPS],
        valid_directions=[Direction.ASC],
    )

    assert query == 'SELECT `name` FROM `catalog` WHERE JSON_OVERLAPS(`regions`, %s) ORDER BY `name` ASC LIMIT %s OFFSET %s;'  # noqa: E501  # fmt: skip
    assert parameters == ['["spain", "andorra"]', 2, 0]
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_mariadb_negated_overlap() -> None:
    """
    Test negated criteria wraps the overlap condition in NOT.
    """
    criteria = ~Criteria(filters=[Filter(field='regions', operator=Operator.OVERLAPS, value=['spain', 'andorra'])])

    query, parameters = CriteriaToMariadbConverter.convert(
        criteria=criteria,
        table='catalog',
        columns=['name'],
        valid_columns=['name', 'regions'],
        valid_operators=[Operator.OVERLAPS],
        valid_directions=[],
    )

    assert query == 'SELECT `name` FROM `catalog` WHERE NOT (JSON_OVERLAPS(`regions`, %s));'
    assert parameters == ['["spain", "andorra"]']
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_criteria_to_mariadb_converter_with_empty_criteria_and_schemas() -> None:
    """
    Test CriteriaToMariadbConverter class with an empty Criteria object and table schemas.
    """
    criteria = CriteriaMother.empty()

    query, parameters = CriteriaToMariadbConverter.convert(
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

    assert query == 'SELECT `id`, `name` FROM `identity`.`user`;'
    assert parameters == []
    assert_valid_mariadb_syntax(query=query, parameters=parameters)


@mark.unit_testing
def test_mariadb_json_filter_uses_the_operator_allowlist() -> None:
    """
    Apply the same operator allowlist to JSON-backed filters.
    """
    criteria = Criteria(filters=[Filter(field='provider', operator=Operator.GREATER, value='a')])

    with assert_raises(expected_exception=InvalidOperatorError, match='Invalid operator specified <<<GREATER>>>'):
        CriteriaToMariadbConverter.convert(
            criteria=criteria,
            table='events',
            columns_mapping={'provider': JsonField(column='metadata', key='provider')},
            valid_columns=['metadata'],
            valid_operators=[Operator.EQUAL],
        )


@mark.unit_testing
def test_criteria_to_mariadb_converter_binds_a_non_string_like_value() -> None:
    """
    Test that a numeric LIKE value is bound as a literal.
    """
    criteria = CriteriaMother.with_filters(filters=[Filter(field='id', operator=Operator.LIKE, value=42)])

    query, parameters = CriteriaToMariadbConverter.convert(
        criteria=criteria,
        table='users',
        valid_columns=['id'],
        valid_operators=[Operator.LIKE],
    )

    assert query == "SELECT * FROM `users` WHERE `id` LIKE %s ESCAPE '!';"
    assert parameters == [42]


@mark.unit_testing
def test_criteria_to_mariadb_converter_field_reference_rejects_json_mapping_for_left_operand() -> None:
    """
    Test that a JSON mapping for the left operand raises IntegrityError.
    """
    criteria = CriteriaMother.with_filters(
        filters=[
            Filter(field='completed_datetime', operator=Operator.GREATER, value=FieldReference(field='due_datetime'))
        ]
    )

    with assert_raises(
        expected_exception=IntegrityError, match=r'^FieldReference comparisons require ordinary SQL columns\.$'
    ):
        CriteriaToMariadbConverter.convert(
            criteria=criteria,
            table='tasks',
            columns_mapping={'completed_datetime': JsonField(column='metadata', key='completed_datetime')},
            valid_columns=['completed_datetime', 'due_datetime', 'metadata'],
            valid_operators=[Operator.GREATER],
        )


@mark.unit_testing
def test_criteria_to_mariadb_converter_field_reference_rejects_json_mapping_for_right_operand() -> None:
    """
    Test that a JSON mapping for the referenced operand raises IntegrityError.
    """
    criteria = CriteriaMother.with_filters(
        filters=[
            Filter(field='completed_datetime', operator=Operator.GREATER, value=FieldReference(field='due_datetime'))
        ]
    )

    with assert_raises(
        expected_exception=IntegrityError, match=r'^FieldReference comparisons require ordinary SQL columns\.$'
    ):
        CriteriaToMariadbConverter.convert(
            criteria=criteria,
            table='tasks',
            columns_mapping={'due_datetime': JsonField(column='metadata', key='due_datetime')},
            valid_columns=['completed_datetime', 'due_datetime', 'metadata'],
            valid_operators=[Operator.GREATER],
        )


@mark.unit_testing
def test_mariadb_json_filter_requires_backing_column_for_column_validation() -> None:
    """
    Check the backing JSON column when validating mapped columns.
    """
    criteria = Criteria(filters=[Filter(field='provider', operator=Operator.EQUAL, value='openai')])

    with assert_raises(
        expected_exception=InvalidColumnError,
        match=r'^Invalid column specified <<<metadata>>>\. Valid columns are <<<provider>>>\.$',
    ):
        CriteriaToMariadbConverter.convert(
            criteria=criteria,
            table='events',
            columns_mapping={'provider': JsonField(column='metadata', key='provider')},
            valid_columns=['provider'],
            valid_operators=[Operator.EQUAL],
            check_criteria_injection=False,
        )


@mark.unit_testing
def test_mariadb_json_filter_requires_backing_column_for_criteria_validation() -> None:
    """
    Check the backing JSON column when validating criteria fields.
    """
    criteria = Criteria(filters=[Filter(field='provider', operator=Operator.EQUAL, value='openai')])

    with assert_raises(
        expected_exception=InvalidColumnError,
        match=r'^Invalid column specified <<<metadata>>>\. Valid columns are <<<provider>>>\.$',
    ):
        CriteriaToMariadbConverter.convert(
            criteria=criteria,
            table='events',
            columns_mapping={'provider': JsonField(column='metadata', key='provider')},
            valid_columns=['provider'],
            valid_operators=[Operator.EQUAL],
            check_column_injection=False,
        )
