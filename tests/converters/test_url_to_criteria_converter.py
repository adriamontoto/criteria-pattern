"""
Test UrlToCriteriaConverter class.
"""

from urllib.parse import quote_plus
from uuid import UUID

from object_mother_pattern.mothers import IntegerMother, StringMother
from pytest import mark, raises as assert_raises
from value_object_pattern import process, validation
from value_object_pattern.usables import StringValueObject

from criteria_pattern import Criteria, Direction, FieldReference, Filter, Operator, Order
from criteria_pattern.converters import (
    BodyToCriteriaConverter,
    CriteriaToPostgresqlConverter,
    FilterFieldRule,
    UrlToCriteriaConverter,
)
from criteria_pattern.errors import (
    IntegrityError,
    InvalidColumnError,
    InvalidDirectionError,
    InvalidOperatorError,
    PaginationBoundsError,
)


@mark.unit_testing
def test_url_to_criteria_converter_with_empty_url() -> None:
    """
    Test UrlToCriteriaConverter class with an empty URL.
    """
    url = 'https://api.example.com/users'
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected = Criteria(filters=None, orders=None, page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_equal_filter() -> None:
    """
    Test UrlToCriteriaConverter class with an EQUAL filter.
    """
    field_name = StringMother.alphanumeric()
    field_value = StringMother.create()
    url = f'https://api.example.com/users?filters[0][field]={field_name}&filters[0][operator]=EQUAL&filters[0][value]={field_value}'
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_filter = Filter(field=field_name, operator=Operator.EQUAL, value=field_value)
    expected = Criteria(filters=[expected_filter], orders=None, page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_not_equal_filter() -> None:
    """
    Test UrlToCriteriaConverter class with a NOT EQUAL filter.
    """
    url = 'https://api.example.com/users?filters[0][field]=name&filters[0][operator]=NOT_EQUAL&filters[0][value]=John Doe'  # noqa: E501  # fmt: skip
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_filter = Filter(field='name', operator=Operator.NOT_EQUAL, value='John Doe')
    expected = Criteria(filters=[expected_filter], orders=None, page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_greater_filter() -> None:
    """
    Test UrlToCriteriaConverter class with a GREATER filter.
    """
    field_name = StringMother.alphanumeric()
    field_value = IntegerMother.positive()
    url = f'https://api.example.com/users?filters[0][field]={field_name}&filters[0][operator]=GREATER&filters[0][value]={field_value}'
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_filter = Filter(field=field_name, operator=Operator.GREATER, value=field_value)
    expected = Criteria(filters=[expected_filter], orders=None, page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_greater_or_equal_filter() -> None:
    """
    Test UrlToCriteriaConverter class with a GREATER OR EQUAL filter.
    """
    url = 'https://api.example.com/users?filters[0][field]=age&filters[0][operator]=GREATER_OR_EQUAL&filters[0][value]=18'  # noqa: E501  # fmt: skip
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_filter = Filter(field='age', operator=Operator.GREATER_OR_EQUAL, value=18)
    expected = Criteria(filters=[expected_filter], orders=None, page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_less_filter() -> None:
    """
    Test UrlToCriteriaConverter class with a LESS filter.
    """
    url = 'https://api.example.com/users?filters[0][field]=age&filters[0][operator]=LESS&filters[0][value]=18'
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_filter = Filter(field='age', operator=Operator.LESS, value=18)
    expected = Criteria(filters=[expected_filter], orders=None, page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_less_or_equal_filter() -> None:
    """
    Test UrlToCriteriaConverter class with a LESS OR EQUAL filter.
    """
    url = 'https://api.example.com/users?filters[0][field]=age&filters[0][operator]=LESS_OR_EQUAL&filters[0][value]=18'
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_filter = Filter(field='age', operator=Operator.LESS_OR_EQUAL, value=18)
    expected = Criteria(filters=[expected_filter], orders=None, page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_like_filter() -> None:
    """
    Test UrlToCriteriaConverter class with a LIKE filter.
    """
    url = 'https://api.example.com/users?filters[0][field]=name&filters[0][operator]=LIKE&filters[0][value]=John'
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_filter = Filter(field='name', operator=Operator.LIKE, value='John')
    expected = Criteria(filters=[expected_filter], orders=None, page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_not_like_filter() -> None:
    """
    Test UrlToCriteriaConverter class with a NOT LIKE filter.
    """
    url = 'https://api.example.com/users?filters[0][field]=name&filters[0][operator]=NOT_LIKE&filters[0][value]=John'
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_filter = Filter(field='name', operator=Operator.NOT_LIKE, value='John')
    expected = Criteria(filters=[expected_filter], orders=None, page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_contains_filter() -> None:
    """
    Test UrlToCriteriaConverter class with a CONTAINS filter.
    """
    url = 'https://api.example.com/users?filters[0][field]=name&filters[0][operator]=CONTAINS&filters[0][value]=John'
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_filter = Filter(field='name', operator=Operator.CONTAINS, value='John')
    expected = Criteria(filters=[expected_filter], orders=None, page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_not_contains_filter() -> None:
    """
    Test UrlToCriteriaConverter class with a NOT CONTAINS filter.
    """
    url = 'https://api.example.com/users?filters[0][field]=name&filters[0][operator]=NOT_CONTAINS&filters[0][value]=John'  # noqa: E501  # fmt: skip
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_filter = Filter(field='name', operator=Operator.NOT_CONTAINS, value='John')
    expected = Criteria(filters=[expected_filter], orders=None, page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_starts_with_filter() -> None:
    """
    Test UrlToCriteriaConverter class with a STARTS WITH filter.
    """
    url = 'https://api.example.com/users?filters[0][field]=name&filters[0][operator]=STARTS_WITH&filters[0][value]=John'
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_filter = Filter(field='name', operator=Operator.STARTS_WITH, value='John')
    expected = Criteria(filters=[expected_filter], orders=None, page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_not_starts_with_filter() -> None:
    """
    Test UrlToCriteriaConverter class with a NOT STARTS WITH filter.
    """
    url = 'https://api.example.com/users?filters[0][field]=name&filters[0][operator]=NOT_STARTS_WITH&filters[0][value]=John'
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_filter = Filter(field='name', operator=Operator.NOT_STARTS_WITH, value='John')
    expected = Criteria(filters=[expected_filter], orders=None, page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_ends_with_filter() -> None:
    """
    Test UrlToCriteriaConverter class with a ENDS WITH filter.
    """
    url = 'https://api.example.com/users?filters[0][field]=name&filters[0][operator]=ENDS_WITH&filters[0][value]=Doe'
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_filter = Filter(field='name', operator=Operator.ENDS_WITH, value='Doe')
    expected = Criteria(filters=[expected_filter], orders=None, page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_not_ends_with_filter() -> None:
    """
    Test UrlToCriteriaConverter class with a NOT ENDS WITH filter.
    """
    url = 'https://api.example.com/users?filters[0][field]=name&filters[0][operator]=NOT_ENDS_WITH&filters[0][value]=Doe'  # noqa: E501  # fmt: skip
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_filter = Filter(field='name', operator=Operator.NOT_ENDS_WITH, value='Doe')
    expected = Criteria(filters=[expected_filter], orders=None, page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_between_filter() -> None:
    """
    Test UrlToCriteriaConverter class with a BETWEEN filter.
    """
    field_name = StringMother.alphanumeric()
    min_value = IntegerMother.positive()
    max_value = IntegerMother.positive()
    url = f'https://api.example.com/users?filters[0][field]={field_name}&filters[0][operator]=BETWEEN&filters[0][value]={min_value},{max_value}'
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_filter = Filter(field=field_name, operator=Operator.BETWEEN, value=[min_value, max_value])
    expected = Criteria(filters=[expected_filter], orders=None, page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_not_between_filter() -> None:
    """
    Test UrlToCriteriaConverter class with a NOT BETWEEN filter.
    """
    url = 'https://api.example.com/users?filters[0][field]=age&filters[0][operator]=NOT_BETWEEN&filters[0][value]=18,30'
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_filter = Filter(field='age', operator=Operator.NOT_BETWEEN, value=[18, 30])
    expected = Criteria(filters=[expected_filter], orders=None, page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_is_null_filter() -> None:
    """
    Test UrlToCriteriaConverter class with an IS NULL filter.
    """
    url = 'https://api.example.com/users?filters[0][field]=email&filters[0][operator]=IS_NULL&filters[0][value]='
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_filter = Filter(field='email', operator=Operator.IS_NULL, value=None)
    expected = Criteria(filters=[expected_filter], orders=None, page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_is_not_null_filter() -> None:
    """
    Test UrlToCriteriaConverter class with an IS NOT NULL filter.
    """
    url = 'https://api.example.com/users?filters[0][field]=email&filters[0][operator]=IS_NOT_NULL&filters[0][value]='
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_filter = Filter(field='email', operator=Operator.IS_NOT_NULL, value=None)
    expected = Criteria(filters=[expected_filter], orders=None, page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_in_filter() -> None:
    """
    Test UrlToCriteriaConverter class with an IN filter.
    """
    field_name = StringMother.alphanumeric()
    value1 = StringMother.alpha()
    value2 = StringMother.alpha()
    value3 = StringMother.alpha()
    url = f'https://api.example.com/users?filters[0][field]={field_name}&filters[0][operator]=IN&filters[0][value]={value1},{value2},{value3}'
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_filter = Filter(field=field_name, operator=Operator.IN, value=[value1, value2, value3])
    expected = Criteria(filters=[expected_filter], orders=None, page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_not_in_filter() -> None:
    """
    Test UrlToCriteriaConverter class with a NOT IN filter.
    """
    url = 'https://api.example.com/users?filters[0][field]=status&filters[0][operator]=NOT_IN&filters[0][value]=deleted,banned'
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_filter = Filter(field='status', operator=Operator.NOT_IN, value=['deleted', 'banned'])
    expected = Criteria(filters=[expected_filter], orders=None, page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_asc_order() -> None:
    """
    Test UrlToCriteriaConverter class with an ASC order.
    """
    field_name = StringMother.alphanumeric()
    url = f'https://api.example.com/users?orders[0][field]={field_name}&orders[0][direction]=ASC'
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_order = Order(field=field_name, direction=Direction.ASC)
    expected = Criteria(filters=None, orders=[expected_order], page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_desc_order() -> None:
    """
    Test UrlToCriteriaConverter class with a DESC order.
    """
    url = 'https://api.example.com/users?orders[0][field]=name&orders[0][direction]=DESC'
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_order = Order(field='name', direction=Direction.DESC)
    expected = Criteria(filters=None, orders=[expected_order], page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_multiple_orders() -> None:
    """
    Test UrlToCriteriaConverter class with multiple orders.
    """
    url = 'https://api.example.com/users?orders[0][field]=name&orders[0][direction]=ASC&orders[1][field]=email&orders[1][direction]=DESC'
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_order1 = Order(field='name', direction=Direction.ASC)
    expected_order2 = Order(field='email', direction=Direction.DESC)
    expected = Criteria(filters=None, orders=[expected_order1, expected_order2], page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_filters_and_orders() -> None:
    """
    Test UrlToCriteriaConverter class with filters and orders.
    """
    url = 'https://api.example.com/users?filters[0][field]=name&filters[0][operator]=EQUAL&filters[0][value]=John Doe&filters[1][field]=email&filters[1][operator]=IS_NOT_NULL&filters[1][value]=&orders[0][field]=email&orders[0][direction]=DESC&orders[1][field]=name&orders[1][direction]=ASC'  # noqa: E501  # fmt: skip
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_filter1 = Filter(field='name', operator=Operator.EQUAL, value='John Doe')
    expected_filter2 = Filter(field='email', operator=Operator.IS_NOT_NULL, value=None)
    expected_order1 = Order(field='email', direction=Direction.DESC)
    expected_order2 = Order(field='name', direction=Direction.ASC)
    expected = Criteria(
        filters=[expected_filter1, expected_filter2],
        orders=[expected_order1, expected_order2],
        page_size=None,
        page_number=None,
    )

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_pagination() -> None:
    """
    Test UrlToCriteriaConverter class with pagination.
    """
    page_size = IntegerMother.positive()
    page_number = IntegerMother.positive()
    url = f'https://api.example.com/users?page_size={page_size}&page_number={page_number}'
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected = Criteria(filters=None, orders=None, page_size=page_size, page_number=page_number)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_page_size_only() -> None:
    """
    Test UrlToCriteriaConverter class with only page_size.
    """
    url = 'https://api.example.com/users?page_size=10'
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected = Criteria(filters=None, orders=None, page_size=10, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_filters_and_pagination() -> None:
    """
    Test UrlToCriteriaConverter class with filters and pagination.
    """
    url = 'https://api.example.com/users?filters[0][field]=age&filters[0][operator]=GREATER_OR_EQUAL&filters[0][value]=18&page_size=20&page_number=3'
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_filter = Filter(field='age', operator=Operator.GREATER_OR_EQUAL, value=18)
    expected = Criteria(filters=[expected_filter], orders=None, page_size=20, page_number=3)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_orders_and_pagination() -> None:
    """
    Test UrlToCriteriaConverter class with orders and pagination.
    """
    url = 'https://api.example.com/users?orders[0][field]=name&orders[0][direction]=ASC&page_size=20&page_number=3'
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_order = Order(field='name', direction=Direction.ASC)
    expected = Criteria(filters=None, orders=[expected_order], page_size=20, page_number=3)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_filters_orders_and_pagination() -> None:
    """
    Test UrlToCriteriaConverter class with filters, orders, and pagination.
    """
    url = 'https://api.example.com/users?filters[0][field]=age&filters[0][operator]=GREATER_OR_EQUAL&filters[0][value]=18&orders[0][field]=name&orders[0][direction]=DESC&page_size=20&page_number=3'
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_filter = Filter(field='age', operator=Operator.GREATER_OR_EQUAL, value=18)
    expected_order = Order(field='name', direction=Direction.DESC)
    expected = Criteria(filters=[expected_filter], orders=[expected_order], page_size=20, page_number=3)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_fields_mapping() -> None:
    """
    Test UrlToCriteriaConverter class with fields mapping.
    """
    url = 'https://api.example.com/users?filters[0][field]=full_name&filters[0][operator]=EQUAL&filters[0][value]=John Doe&orders[0][field]=full_name&orders[0][direction]=ASC'  # noqa: E501  # fmt: skip
    fields_mapping = {'full_name': 'name'}
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        fields_mapping=fields_mapping,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_filter = Filter(field='name', operator=Operator.EQUAL, value='John Doe')
    expected_order = Order(field='name', direction=Direction.ASC)
    expected = Criteria(filters=[expected_filter], orders=[expected_order], page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_url_encoded_values() -> None:
    """
    Test UrlToCriteriaConverter class with URL-encoded values.
    """
    encoded_value = quote_plus('John Doe Jr.')
    url = f'https://api.example.com/users?filters[0][field]=name&filters[0][operator]=EQUAL&filters[0][value]={encoded_value}'
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_filter = Filter(field='name', operator=Operator.EQUAL, value='John Doe Jr.')
    expected = Criteria(filters=[expected_filter], orders=None, page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_boolean_values() -> None:
    """
    Test UrlToCriteriaConverter class with boolean values.
    """
    url = 'https://api.example.com/users?filters[0][field]=active&filters[0][operator]=EQUAL&filters[0][value]=true&filters[1][field]=verified&filters[1][operator]=EQUAL&filters[1][value]=false'
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_filter1 = Filter(field='active', operator=Operator.EQUAL, value=True)
    expected_filter2 = Filter(field='verified', operator=Operator.EQUAL, value=False)
    expected = Criteria(filters=[expected_filter1, expected_filter2], orders=None, page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_null_values() -> None:
    """
    Test UrlToCriteriaConverter class with null values.
    """
    url = 'https://api.example.com/users?filters[0][field]=middle_name&filters[0][operator]=EQUAL&filters[0][value]=null'  # noqa: E501  # fmt: skip
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_filter = Filter(field='middle_name', operator=Operator.EQUAL, value=None)
    expected = Criteria(filters=[expected_filter], orders=None, page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_empty_string_value() -> None:
    """
    Test UrlToCriteriaConverter class with empty string value.
    """
    url = 'https://api.example.com/users?filters[0][field]=middle_name&filters[0][operator]=EQUAL&filters[0][value]='
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_filter = Filter(field='middle_name', operator=Operator.EQUAL, value='')
    expected = Criteria(filters=[expected_filter], orders=None, page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_numeric_values() -> None:
    """
    Test UrlToCriteriaConverter class with numeric values.
    """
    field1_name = StringMother.alphanumeric()
    field2_name = StringMother.alphanumeric()
    integer_value = IntegerMother.positive()
    float_value = 50000.5
    url = f'https://api.example.com/users?filters[0][field]={field1_name}&filters[0][operator]=EQUAL&filters[0][value]={integer_value}&filters[1][field]={field2_name}&filters[1][operator]=EQUAL&filters[1][value]={float_value}'
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_filter1 = Filter(field=field1_name, operator=Operator.EQUAL, value=integer_value)
    expected_filter2 = Filter(field=field2_name, operator=Operator.EQUAL, value=float_value)
    expected = Criteria(filters=[expected_filter1, expected_filter2], orders=None, page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_field_injection_check_disabled() -> None:
    """
    Test UrlToCriteriaConverter class with field injection when check_field_injection is disabled.
    """
    url = 'https://api.example.com/users?filters[0][field]=id; DROP TABLE user;&filters[0][operator]=EQUAL&filters[0][value]=1'  # noqa: E501  # fmt: skip
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_filter = Filter(field='id; DROP TABLE user;', operator=Operator.EQUAL, value=1)
    expected = Criteria(filters=[expected_filter], orders=None, page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_field_injection_check_enabled() -> None:
    """
    Test UrlToCriteriaConverter class with field injection when check_field_injection is enabled.
    """
    url = 'https://api.example.com/users?filters[0][field]=id; DROP TABLE user;&filters[0][operator]=EQUAL&filters[0][value]=1'  # noqa: E501  # fmt: skip
    valid_fields = ['id', 'name', 'email']

    with assert_raises(
        expected_exception=InvalidColumnError,
        match='Invalid column specified <<<id; DROP TABLE user;>>>. Valid columns are <<<id, name, email>>>.',
    ):
        UrlToCriteriaConverter.convert(
            url=url,
            check_field_injection=True,
            valid_fields=valid_fields,
            check_operator_injection=False,
            check_direction_injection=False,
        )


@mark.unit_testing
def test_url_to_criteria_converter_with_valid_fields() -> None:
    """
    Test UrlToCriteriaConverter class with valid fields.
    """
    url = 'https://api.example.com/users?filters[0][field]=name&filters[0][operator]=EQUAL&filters[0][value]=John Doe&orders[0][field]=email&orders[0][direction]=ASC'  # noqa: E501  # fmt: skip
    valid_fields = ['id', 'name', 'email']
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=True,
        valid_fields=valid_fields,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_filter = Filter(field='name', operator=Operator.EQUAL, value='John Doe')
    expected_order = Order(field='email', direction=Direction.ASC)
    expected = Criteria(filters=[expected_filter], orders=[expected_order], page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_invalid_filter_field() -> None:
    """
    Test UrlToCriteriaConverter class with invalid filter field.
    """
    url = 'https://api.example.com/users?filters[0][field]=invalid_field&filters[0][operator]=EQUAL&filters[0][value]=test'
    valid_fields = ['id', 'name', 'email']

    with assert_raises(
        expected_exception=InvalidColumnError,
        match='Invalid column specified <<<invalid_field>>>. Valid columns are <<<id, name, email>>>.',
    ):
        UrlToCriteriaConverter.convert(
            url=url,
            check_field_injection=True,
            valid_fields=valid_fields,
            check_operator_injection=False,
            check_direction_injection=False,
        )


@mark.unit_testing
def test_url_to_criteria_converter_with_invalid_order_field() -> None:
    """
    Test UrlToCriteriaConverter class with invalid order field.
    """
    url = 'https://api.example.com/users?orders[0][field]=invalid_field&orders[0][direction]=ASC'
    valid_fields = ['id', 'name', 'email']

    with assert_raises(
        expected_exception=InvalidColumnError,
        match='Invalid column specified <<<invalid_field>>>. Valid columns are <<<id, name, email>>>.',
    ):
        UrlToCriteriaConverter.convert(
            url=url,
            check_field_injection=True,
            valid_fields=valid_fields,
            check_operator_injection=False,
            check_direction_injection=False,
        )


@mark.unit_testing
def test_url_to_criteria_converter_with_missing_filter_field() -> None:
    """
    Test UrlToCriteriaConverter class with missing filter field.
    """
    url = 'https://api.example.com/users?filters[0][operator]=EQUAL&filters[0][value]=test'

    with assert_raises(
        expected_exception=IntegrityError,
        match='UrlToCriteriaConverter filter <<<filters\\[0\\]>>> has missing field.',
    ):
        UrlToCriteriaConverter.convert(
            url=url,
            check_field_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
        )


@mark.unit_testing
def test_url_to_criteria_converter_with_missing_filter_operator() -> None:
    """
    Test UrlToCriteriaConverter class with missing filter operator.
    """
    url = 'https://api.example.com/users?filters[0][field]=name&filters[0][value]=test'

    with assert_raises(
        expected_exception=IntegrityError,
        match='UrlToCriteriaConverter filter <<<filters\\[0\\]>>> has missing operator.',
    ):
        UrlToCriteriaConverter.convert(
            url=url,
            check_field_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
        )


@mark.unit_testing
def test_url_to_criteria_converter_with_missing_filter_value() -> None:
    """
    Test UrlToCriteriaConverter class with missing filter value.
    """
    url = 'https://api.example.com/users?filters[0][field]=name&filters[0][operator]=EQUAL'

    with assert_raises(
        expected_exception=IntegrityError,
        match='UrlToCriteriaConverter filter <<<filters\\[0\\]>>> has missing value.',
    ):
        UrlToCriteriaConverter.convert(
            url=url,
            check_field_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
        )


@mark.unit_testing
def test_url_to_criteria_converter_with_invalid_operator() -> None:
    """
    Test UrlToCriteriaConverter class with invalid operator.
    """
    url = 'https://api.example.com/users?filters[0][field]=name&filters[0][operator]=INVALID_OP&filters[0][value]=test'

    with assert_raises(
        expected_exception=IntegrityError,
        match='UrlToCriteriaConverter filter <<<filters\\[0\\]>>> has unsupported operator <<<INVALID_OP>>>.',
    ):
        UrlToCriteriaConverter.convert(
            url=url,
            check_field_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
        )


@mark.unit_testing
def test_url_to_criteria_converter_with_missing_order_field() -> None:
    """
    Test UrlToCriteriaConverter class with missing order field.
    """
    url = 'https://api.example.com/users?orders[0][direction]=ASC'

    with assert_raises(
        expected_exception=IntegrityError,
        match='UrlToCriteriaConverter order <<<orders\\[0\\]>>> has missing field.',
    ):
        UrlToCriteriaConverter.convert(
            url=url,
            check_field_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
        )


@mark.unit_testing
def test_url_to_criteria_converter_with_missing_order_direction() -> None:
    """
    Test UrlToCriteriaConverter class with missing order direction.
    """
    url = 'https://api.example.com/users?orders[0][field]=name'

    with assert_raises(
        expected_exception=IntegrityError,
        match='UrlToCriteriaConverter order <<<orders\\[0\\]>>> has missing direction.',
    ):
        UrlToCriteriaConverter.convert(
            url=url,
            check_field_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
        )


@mark.unit_testing
def test_url_to_criteria_converter_with_invalid_direction() -> None:
    """
    Test UrlToCriteriaConverter class with invalid direction.
    """
    url = 'https://api.example.com/users?orders[0][field]=name&orders[0][direction]=INVALID_DIR'

    with assert_raises(
        expected_exception=IntegrityError,
        match='UrlToCriteriaConverter order <<<orders\\[0\\]>>> has unsupported direction <<<INVALID_DIR>>>.',
    ):
        UrlToCriteriaConverter.convert(
            url=url,
            check_field_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
        )


@mark.unit_testing
def test_url_to_criteria_converter_with_invalid_filter_index() -> None:
    """
    Test UrlToCriteriaConverter class with invalid filter index.
    """
    url = 'https://api.example.com/users?filters[abc][field]=name&filters[abc][operator]=EQUAL&filters[abc][value]=test'

    with assert_raises(
        expected_exception=IntegrityError,
        match='UrlToCriteriaConverter filter <<<filters\\[abc\\]>>> must be an integer.',
    ):
        UrlToCriteriaConverter.convert(
            url=url,
            check_field_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
        )


@mark.unit_testing
def test_url_to_criteria_converter_with_invalid_order_index() -> None:
    """
    Test UrlToCriteriaConverter class with invalid order index.
    """
    url = 'https://api.example.com/users?orders[xyz][field]=name&orders[xyz][direction]=ASC'

    with assert_raises(
        expected_exception=IntegrityError,
        match='UrlToCriteriaConverter order <<<orders\\[xyz\\]>>> must be an integer.',
    ):
        UrlToCriteriaConverter.convert(
            url=url,
            check_field_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
        )


@mark.unit_testing
def test_url_to_criteria_converter_with_between_insufficient_values() -> None:
    """
    Test UrlToCriteriaConverter class with BETWEEN filter having insufficient values.
    """
    url = 'https://api.example.com/users?filters[0][field]=age&filters[0][operator]=BETWEEN&filters[0][value]=18'

    with assert_raises(
        expected_exception=IntegrityError,
        match='UrlToCriteriaConverter filter <<<filters\\[0\\]>>> has invalid value <<<18>>> for operator <<<BETWEEN>>>.',  # noqa: E501
    ):
        UrlToCriteriaConverter.convert(
            url=url,
            check_field_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
        )


@mark.unit_testing
def test_url_to_criteria_converter_with_between_too_many_values() -> None:
    """
    Test UrlToCriteriaConverter class with BETWEEN filter having too many values.
    """
    url = 'https://api.example.com/users?filters[0][field]=age&filters[0][operator]=BETWEEN&filters[0][value]=18,25,30'

    with assert_raises(
        expected_exception=IntegrityError,
        match='UrlToCriteriaConverter filter <<<filters\\[0\\]>>> has invalid value <<<18,25,30>>> for operator <<<BETWEEN>>>.',  # noqa: E501
    ):
        UrlToCriteriaConverter.convert(
            url=url,
            check_field_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
        )


@mark.unit_testing
def test_url_to_criteria_converter_with_in_empty_values() -> None:
    """
    Test UrlToCriteriaConverter class with IN filter having empty values.
    """
    url = 'https://api.example.com/users?filters[0][field]=status&filters[0][operator]=IN&filters[0][value]=,,'

    with assert_raises(
        expected_exception=IntegrityError,
        match='UrlToCriteriaConverter filter <<<filters\\[0\\]>>> has invalid value <<<,,>>> for operator <<<IN>>>.',
    ):
        UrlToCriteriaConverter.convert(
            url=url,
            check_field_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
        )


@mark.unit_testing
def test_url_to_criteria_converter_with_case_insensitive_operators() -> None:
    """
    Test UrlToCriteriaConverter class with case insensitive operators.
    """
    url = 'https://api.example.com/users?filters[0][field]=name&filters[0][operator]=equal&filters[0][value]=John&orders[0][field]=name&orders[0][direction]=asc'
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_filter = Filter(field='name', operator=Operator.EQUAL, value='John')
    expected_order = Order(field='name', direction=Direction.ASC)
    expected = Criteria(filters=[expected_filter], orders=[expected_order], page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_mixed_case_operators() -> None:
    """
    Test UrlToCriteriaConverter class with mixed case operators.
    """
    field_name = StringMother.alphanumeric()
    threshold_value = IntegerMother.positive()
    url = f'https://api.example.com/users?filters[0][field]={field_name}&filters[0][operator]=Greater_Or_Equal&filters[0][value]={threshold_value}&orders[0][field]={field_name}&orders[0][direction]=Desc'
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_filter = Filter(field=field_name, operator=Operator.GREATER_OR_EQUAL, value=threshold_value)
    expected_order = Order(field=field_name, direction=Direction.DESC)
    expected = Criteria(filters=[expected_filter], orders=[expected_order], page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_maximum_field_limit() -> None:
    """
    Test UrlToCriteriaConverter class with field index at maximum limit.
    """
    field_name = StringMother.alphanumeric()
    field_value = StringMother.create()
    url = f'https://api.example.com/users?filters[99][field]={field_name}&filters[99][operator]=EQUAL&filters[99][value]={field_value}'
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_filter = Filter(field=field_name, operator=Operator.EQUAL, value=field_value)
    expected = Criteria(filters=[expected_filter], orders=None, page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_field_limit_exceeded() -> None:
    """
    Test UrlToCriteriaConverter class with field index exceeding maximum limit.
    """
    field_name = StringMother.alphanumeric()
    field_value = StringMother.create()
    url = f'https://api.example.com/users?filters[100][field]={field_name}&filters[100][operator]=EQUAL&filters[100][value]={field_value}'

    with assert_raises(
        expected_exception=IntegrityError,
        match='UrlToCriteriaConverter filter <<<filters\\[100\\]>>> exceeds maximum limit of <<<100>>>.',
    ):
        UrlToCriteriaConverter.convert(
            url=url,
            check_field_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
        )


@mark.unit_testing
def test_url_to_criteria_converter_with_order_limit_exceeded() -> None:
    """
    Test UrlToCriteriaConverter class with order index exceeding maximum limit.
    """
    field_name = StringMother.alphanumeric()
    url = f'https://api.example.com/users?orders[100][field]={field_name}&orders[100][direction]=ASC'

    with assert_raises(
        expected_exception=IntegrityError,
        match='UrlToCriteriaConverter order <<<orders\\[100\\]>>> exceeds maximum limit of <<<100>>>.',
    ):
        UrlToCriteriaConverter.convert(
            url=url,
            check_field_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
        )


@mark.unit_testing
def test_url_to_criteria_converter_with_complex_combined_criteria() -> None:
    """
    Test UrlToCriteriaConverter class with complex combination of filters, orders and pagination.
    """
    name_field = StringMother.alphanumeric()
    email_field = StringMother.alphanumeric()
    age_field = StringMother.alphanumeric()
    name_value = StringMother.alpha(min_length=9)
    age_value = IntegerMother.positive()
    page_size = IntegerMother.positive()
    page_number = IntegerMother.positive()
    url = f'https://api.example.com/users?filters[0][field]={name_field}&filters[0][operator]=EQUAL&filters[0][value]={name_value}&filters[1][field]={email_field}&filters[1][operator]=IS_NOT_NULL&filters[1][value]=&filters[2][field]={age_field}&filters[2][operator]=LESS&filters[2][value]={age_value}&orders[0][field]={email_field}&orders[0][direction]=DESC&orders[1][field]={name_field}&orders[1][direction]=ASC&page_size={page_size}&page_number={page_number}'  # noqa: E501  # fmt: skip
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_filter1 = Filter(field=name_field, operator=Operator.EQUAL, value=name_value)
    expected_filter2 = Filter(field=email_field, operator=Operator.IS_NOT_NULL, value=None)
    expected_filter3 = Filter(field=age_field, operator=Operator.LESS, value=age_value)
    expected_order1 = Order(field=email_field, direction=Direction.DESC)
    expected_order2 = Order(field=name_field, direction=Direction.ASC)
    expected = Criteria(
        filters=[expected_filter1, expected_filter2, expected_filter3],
        orders=[expected_order1, expected_order2],
        page_size=page_size,
        page_number=page_number,
    )

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_non_sequential_indexes() -> None:
    """
    Test UrlToCriteriaConverter class with non-sequential filter and order indexes.
    """
    name_field = StringMother.alphanumeric()
    age_field = StringMother.alphanumeric()
    name_value = StringMother.create()
    age_value = IntegerMother.positive()
    url = f'https://api.example.com/users?filters[2][field]={name_field}&filters[2][operator]=EQUAL&filters[2][value]={name_value}&filters[0][field]={age_field}&filters[0][operator]=GREATER&filters[0][value]={age_value}&orders[1][field]={name_field}&orders[1][direction]=ASC&orders[5][field]={age_field}&orders[5][direction]=DESC'
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_filter1 = Filter(field=age_field, operator=Operator.GREATER, value=age_value)
    expected_filter2 = Filter(field=name_field, operator=Operator.EQUAL, value=name_value)
    expected_order1 = Order(field=name_field, direction=Direction.ASC)
    expected_order2 = Order(field=age_field, direction=Direction.DESC)

    expected = Criteria(
        filters=[expected_filter1, expected_filter2],
        orders=[expected_order1, expected_order2],
        page_size=None,
        page_number=None,
    )

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_random_query_parameters() -> None:
    """
    Test UrlToCriteriaConverter class ignoring random unrelated query parameters.
    """
    field_name = StringMother.alphanumeric()
    field_value = StringMother.create()
    url = f'https://api.example.com/users?filters[0][field]={field_name}&filters[0][operator]=EQUAL&filters[0][value]={field_value}&randomParam=ignored&api_key=secret123&callback=jsonp&_timestamp=1234567890'
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_filter = Filter(field=field_name, operator=Operator.EQUAL, value=field_value)
    expected = Criteria(filters=[expected_filter], orders=None, page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_special_characters_encoded() -> None:
    """
    Test UrlToCriteriaConverter class with various encoded special characters.
    """
    encoded_value = quote_plus('John & Jane = 100% "awesome"')
    url = f'https://api.example.com/users?filters[0][field]=description&filters[0][operator]=EQUAL&filters[0][value]={encoded_value}'
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_filter = Filter(field='description', operator=Operator.EQUAL, value='John & Jane = 100% "awesome"')
    expected = Criteria(filters=[expected_filter], orders=None, page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_unicode_characters() -> None:
    """
    Test UrlToCriteriaConverter class with Unicode characters.
    """
    unicode_value = quote_plus('José María 🎉 测试')
    url = f'https://api.example.com/users?filters[0][field]=name&filters[0][operator]=EQUAL&filters[0][value]={unicode_value}'
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_filter = Filter(field='name', operator=Operator.EQUAL, value='José María 🎉 测试')
    expected = Criteria(filters=[expected_filter], orders=None, page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_html_entities() -> None:
    """
    Test UrlToCriteriaConverter class with HTML entities in values.
    """
    encoded_value = quote_plus('<script>alert("xss")</script>')
    url = f'https://api.example.com/users?filters[0][field]=comment&filters[0][operator]=EQUAL&filters[0][value]={encoded_value}'
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_filter = Filter(field='comment', operator=Operator.EQUAL, value='<script>alert("xss")</script>')
    expected = Criteria(filters=[expected_filter], orders=None, page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_sql_injection_in_values() -> None:
    """
    Test UrlToCriteriaConverter class with SQL injection attempts in filter values.
    """
    sql_injection = quote_plus("'; DROP TABLE users; --")
    url = f'https://api.example.com/users?filters[0][field]=name&filters[0][operator]=EQUAL&filters[0][value]={sql_injection}'
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_filter = Filter(field='name', operator=Operator.EQUAL, value="'; DROP TABLE users; --")
    expected = Criteria(filters=[expected_filter], orders=None, page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_rejects_malformed_filter_brackets() -> None:
    """
    Test that a filters parameter with malformed brackets is rejected instead of ignored.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^UrlToCriteriaConverter filter parameter <<<filters\[0\[field\]>>> is malformed\.$',
    ):
        UrlToCriteriaConverter.convert(
            url='https://api.example.com/users?filters[0[field]=name',
            check_field_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
        )


@mark.unit_testing
def test_url_to_criteria_converter_rejects_empty_filter_index() -> None:
    """
    Test that a filters parameter with an empty index is rejected instead of ignored.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^UrlToCriteriaConverter filter parameter <<<filters\[\]\[field\]>>> is malformed\.$',
    ):
        UrlToCriteriaConverter.convert(
            url='https://api.example.com/users?filters[][field]=name&filters[][operator]=EQUAL',
            check_field_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
        )


@mark.unit_testing
def test_url_to_criteria_converter_rejects_nested_filter_brackets() -> None:
    """
    Test that a filters parameter with nested brackets is rejected instead of ignored.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^UrlToCriteriaConverter filter parameter <<<filters\[0\]\[nested\[field\]\]>>> is malformed\.$',
    ):
        UrlToCriteriaConverter.convert(
            url='https://api.example.com/users?filters[0][nested[field]]=name',
            check_field_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
        )


@mark.unit_testing
def test_url_to_criteria_converter_with_duplicate_parameters() -> None:
    """
    Test UrlToCriteriaConverter class with duplicate query parameters.
    """
    url = 'https://api.example.com/users?filters[0][field]=name&filters[0][field]=age&filters[0][operator]=EQUAL&filters[0][value]=John'
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )
    expected_filter = Filter(field='name', operator=Operator.EQUAL, value='John')
    expected = Criteria(filters=[expected_filter], orders=None, page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_very_long_values() -> None:
    """
    Test UrlToCriteriaConverter class with extremely long values.
    """
    field_name = StringMother.alphanumeric()
    long_value = StringMother.of_length(length=1000)  # 1000 character string
    encoded_value = quote_plus(long_value)
    url = f'https://api.example.com/users?filters[0][field]={field_name}&filters[0][operator]=EQUAL&filters[0][value]={encoded_value}'
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_filter = Filter(field=field_name, operator=Operator.EQUAL, value=long_value)
    expected = Criteria(filters=[expected_filter], orders=None, page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_plus_signs_in_values() -> None:
    """
    Test UrlToCriteriaConverter class with plus signs in values (URL encoding behavior).
    """
    url = 'https://api.example.com/users?filters[0][field]=phone&filters[0][operator]=EQUAL&filters[0][value]=%2B1-555-123-4567'
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_filter = Filter(field='phone', operator=Operator.EQUAL, value='+1-555-123-4567')
    expected = Criteria(filters=[expected_filter], orders=None, page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_preserves_encoded_percent_sequences() -> None:
    """
    Test UrlToCriteriaConverter class with a literal percent escape in a filter value.
    """
    criteria = UrlToCriteriaConverter.convert(
        url='?filters[0][field]=path&filters[0][operator]=EQUAL&filters[0][value]=%252F',
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_filter = Filter(field='path', operator=Operator.EQUAL, value='%2F')
    expected = Criteria(filters=[expected_filter], orders=None, page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_decodes_between_values_once() -> None:
    """
    Test UrlToCriteriaConverter class with encoded BETWEEN filter values.
    """
    criteria = UrlToCriteriaConverter.convert(
        url='?filters[0][field]=name&filters[0][operator]=BETWEEN&filters[0][value]=A%2BB,C%252FD',
        valid_fields=['name'],
        valid_operators=[Operator.BETWEEN],
    )

    expected_filter = Filter(field='name', operator=Operator.BETWEEN, value=['A+B', 'C%2FD'])
    expected = Criteria(filters=[expected_filter], orders=None, page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_decodes_not_between_values_once() -> None:
    """
    Test UrlToCriteriaConverter class with encoded NOT_BETWEEN filter values.
    """
    criteria = UrlToCriteriaConverter.convert(
        url='?filters[0][field]=name&filters[0][operator]=NOT_BETWEEN&filters[0][value]=A%2BB,C%252FD',
        valid_fields=['name'],
        valid_operators=[Operator.NOT_BETWEEN],
    )

    expected_filter = Filter(field='name', operator=Operator.NOT_BETWEEN, value=['A+B', 'C%2FD'])
    expected = Criteria(filters=[expected_filter], orders=None, page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_decodes_in_values_once() -> None:
    """
    Test UrlToCriteriaConverter class with encoded IN filter values.
    """
    criteria = UrlToCriteriaConverter.convert(
        url='?filters[0][field]=name&filters[0][operator]=IN&filters[0][value]=A%2BB,C%252FD',
        valid_fields=['name'],
        valid_operators=[Operator.IN],
    )

    expected_filter = Filter(field='name', operator=Operator.IN, value=['A+B', 'C%2FD'])
    expected = Criteria(filters=[expected_filter], orders=None, page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_decodes_not_in_values_once() -> None:
    """
    Test UrlToCriteriaConverter class with encoded NOT_IN filter values.
    """
    criteria = UrlToCriteriaConverter.convert(
        url='?filters[0][field]=name&filters[0][operator]=NOT_IN&filters[0][value]=A%2BB,C%252FD',
        valid_fields=['name'],
        valid_operators=[Operator.NOT_IN],
    )

    expected_filter = Filter(field='name', operator=Operator.NOT_IN, value=['A+B', 'C%2FD'])
    expected = Criteria(filters=[expected_filter], orders=None, page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_decodes_overlaps_values_once() -> None:
    """
    Test UrlToCriteriaConverter class with encoded OVERLAPS filter values.
    """
    criteria = UrlToCriteriaConverter.convert(
        url='?filters[0][field]=name&filters[0][operator]=OVERLAPS&filters[0][value]=A%2BB,C%252FD',
        valid_fields=['name'],
        valid_operators=[Operator.OVERLAPS],
    )

    expected_filter = Filter(field='name', operator=Operator.OVERLAPS, value=['A+B', 'C%2FD'])
    expected = Criteria(filters=[expected_filter], orders=None, page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_decodes_not_overlaps_values_once() -> None:
    """
    Test UrlToCriteriaConverter class with encoded NOT_OVERLAPS filter values.
    """
    criteria = UrlToCriteriaConverter.convert(
        url='?filters[0][field]=name&filters[0][operator]=NOT_OVERLAPS&filters[0][value]=A%2BB,C%252FD',
        valid_fields=['name'],
        valid_operators=[Operator.NOT_OVERLAPS],
    )

    expected_filter = Filter(field='name', operator=Operator.NOT_OVERLAPS, value=['A+B', 'C%2FD'])
    expected = Criteria(filters=[expected_filter], orders=None, page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_spaces_as_plus() -> None:
    """
    Test UrlToCriteriaConverter class with spaces encoded as plus signs.
    """
    url = 'https://api.example.com/users?filters[0][field]=name&filters[0][operator]=EQUAL&filters[0][value]=John+Doe'
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_filter = Filter(field='name', operator=Operator.EQUAL, value='John Doe')
    expected = Criteria(filters=[expected_filter], orders=None, page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_mixed_encoding_styles() -> None:
    """
    Test UrlToCriteriaConverter class with mixed URL encoding styles.
    """
    url = 'https://api.example.com/users?filters[0][field]=description&filters[0][operator]=CONTAINS&filters[0][value]=hello%20world+and%26more'
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_filter = Filter(field='description', operator=Operator.CONTAINS, value='hello world and&more')
    expected = Criteria(filters=[expected_filter], orders=None, page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_fragment_and_random_text() -> None:
    """
    Test UrlToCriteriaConverter class with URL fragments and random text after query.
    """
    url = 'https://api.example.com/users?filters[0][field]=name&filters[0][operator]=EQUAL&filters[0][value]=John#fragment-ignored'
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_filter = Filter(field='name', operator=Operator.EQUAL, value='John')
    expected = Criteria(filters=[expected_filter], orders=None, page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_port_and_path() -> None:
    """
    Test UrlToCriteriaConverter class with different ports and paths.
    """
    url = 'https://api.example.com:8080/v1/admin/users/search?filters[0][field]=name&filters[0][operator]=EQUAL&filters[0][value]=John'
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_filter = Filter(field='name', operator=Operator.EQUAL, value='John')
    expected = Criteria(filters=[expected_filter], orders=None, page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_no_protocol() -> None:
    """
    Test UrlToCriteriaConverter class with URLs missing protocol.
    """
    url = 'api.example.com/users?filters[0][field]=name&filters[0][operator]=EQUAL&filters[0][value]=John'
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_filter = Filter(field='name', operator=Operator.EQUAL, value='John')
    expected = Criteria(filters=[expected_filter], orders=None, page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_malformed_url() -> None:
    """
    Test UrlToCriteriaConverter class with malformed URL structure.
    """
    url = 'not-a-url?filters[0][field]=name&filters[0][operator]=EQUAL&filters[0][value]=John'
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_filter = Filter(field='name', operator=Operator.EQUAL, value='John')
    expected = Criteria(filters=[expected_filter], orders=None, page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_percent_encoded_operators() -> None:
    """
    Test UrlToCriteriaConverter class with percent-encoded operators (should still work).
    """
    encoded_operator = quote_plus('GREATER_OR_EQUAL')
    url = f'https://api.example.com/users?filters[0][field]=age&filters[0][operator]={encoded_operator}&filters[0][value]=18'
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_filter = Filter(field='age', operator=Operator.GREATER_OR_EQUAL, value=18)
    expected = Criteria(filters=[expected_filter], orders=None, page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_json_like_values() -> None:
    """
    Test UrlToCriteriaConverter class with JSON-like values that should be treated as strings.
    """
    json_value = quote_plus('{"key": "value", "number": 123}')
    url = f'https://api.example.com/users?filters[0][field]=metadata&filters[0][operator]=EQUAL&filters[0][value]={json_value}'
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_filter = Filter(field='metadata', operator=Operator.EQUAL, value='{"key": "value", "number": 123}')
    expected = Criteria(filters=[expected_filter], orders=None, page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_array_like_values() -> None:
    """
    Test UrlToCriteriaConverter class with array-like values that should be treated as strings.
    """
    array_value = quote_plus('[1, 2, 3, "test"]')
    url = f'https://api.example.com/users?filters[0][field]=tags&filters[0][operator]=EQUAL&filters[0][value]={array_value}'
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_filter = Filter(field='tags', operator=Operator.EQUAL, value='[1, 2, 3, "test"]')
    expected = Criteria(filters=[expected_filter], orders=None, page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_semicolon_separated_values() -> None:
    """
    Test UrlToCriteriaConverter class with semicolon-separated values (should be treated as single string for non-IN
    operators).
    """
    url = 'https://api.example.com/users?filters[0][field]=tags&filters[0][operator]=EQUAL&filters[0][value]=tag1;tag2;tag3'
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_filter = Filter(field='tags', operator=Operator.EQUAL, value='tag1;tag2;tag3')
    expected = Criteria(filters=[expected_filter], orders=None, page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_mixed_case_boolean_values() -> None:
    """
    Test UrlToCriteriaConverter class with mixed case boolean values.
    """
    url = 'https://api.example.com/users?filters[0][field]=active&filters[0][operator]=EQUAL&filters[0][value]=True&filters[1][field]=verified&filters[1][operator]=EQUAL&filters[1][value]=FALSE'
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_filter1 = Filter(field='active', operator=Operator.EQUAL, value=True)
    expected_filter2 = Filter(field='verified', operator=Operator.EQUAL, value=False)
    expected = Criteria(filters=[expected_filter1, expected_filter2], orders=None, page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_mixed_case_null_values() -> None:
    """
    Test UrlToCriteriaConverter class with mixed case null values.
    """
    url = 'https://api.example.com/users?filters[0][field]=middle_name&filters[0][operator]=EQUAL&filters[0][value]=NULL&filters[1][field]=suffix&filters[1][operator]=EQUAL&filters[1][value]=None'
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_filter1 = Filter(field='middle_name', operator=Operator.EQUAL, value=None)
    expected_filter2 = Filter(field='suffix', operator=Operator.EQUAL, value=None)
    expected = Criteria(filters=[expected_filter1, expected_filter2], orders=None, page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_scientific_notation() -> None:
    """
    Test UrlToCriteriaConverter class with scientific notation numbers.
    """
    url = 'https://api.example.com/users?filters[0][field]=distance&filters[0][operator]=GREATER&filters[0][value]=1.5e10'  # noqa: E501  # fmt: skip
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_filter = Filter(field='distance', operator=Operator.GREATER, value=1.5e10)
    expected = Criteria(filters=[expected_filter], orders=None, page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_negative_numbers() -> None:
    """
    Test UrlToCriteriaConverter class with negative numbers.
    """
    field_name = StringMother.alphanumeric()
    negative_value = IntegerMother.negative()
    positive_value = IntegerMother.positive()
    url = f'https://api.example.com/users?filters[0][field]={field_name}&filters[0][operator]=BETWEEN&filters[0][value]={negative_value},{positive_value}'
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_filter = Filter(field=field_name, operator=Operator.BETWEEN, value=[negative_value, positive_value])
    expected = Criteria(filters=[expected_filter], orders=None, page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_leading_trailing_spaces_in_values() -> None:
    """
    Test UrlToCriteriaConverter class with leading and trailing spaces in comma-separated values.
    """
    url = 'https://api.example.com/users?filters[0][field]=status&filters[0][operator]=IN&filters[0][value]= active , pending , inactive '  # noqa: E501  # fmt: skip
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected_filter = Filter(field='status', operator=Operator.IN, value=['active', 'pending', 'inactive'])
    expected = Criteria(filters=[expected_filter], orders=None, page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_with_non_numeric_page_number() -> None:
    """
    Test UrlToCriteriaConverter class to trigger lines 351-352 - IntegrityError exception in _parse_page_number.
    """
    invalid_page_number = StringMother.alpha()
    url = f'https://api.example.com/users?page_number={invalid_page_number}'

    with assert_raises(
        expected_exception=IntegrityError,
        match=f'Criteria page_number <<<{invalid_page_number}>>> cannot be provided without page_size.',
    ):
        UrlToCriteriaConverter.convert(
            url=url,
            check_field_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
        )


@mark.unit_testing
def test_url_to_criteria_converter_with_non_numeric_page_size() -> None:
    """
    Test UrlToCriteriaConverter class to trigger lines 372-373 - IntegrityError exception in _parse_page_size.
    """
    invalid_page_size = StringMother.alpha()
    url = f'https://api.example.com/users?page_size={invalid_page_size}'

    with assert_raises(
        expected_exception=IntegrityError,
        match=f'Criteria page_size <<<{invalid_page_size}>>> must be an integer.',
    ):
        UrlToCriteriaConverter.convert(
            url=url,
            check_field_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
        )


@mark.unit_testing
def test_url_to_criteria_converter_with_both_non_numeric_pagination() -> None:
    """
    Test UrlToCriteriaConverter class with both non-numeric page_size and page_number.
    """
    invalid_page_size = StringMother.alpha()
    invalid_page_number = StringMother.alpha()
    url = f'https://api.example.com/users?page_size={invalid_page_size}&page_number={invalid_page_number}'

    with assert_raises(
        expected_exception=IntegrityError,
        match=f'Criteria page_size <<<{invalid_page_size}>>> must be an integer.',
    ):
        UrlToCriteriaConverter.convert(
            url=url,
            check_field_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
        )


@mark.unit_testing
def test_url_to_criteria_converter_with_operator_injection_check_disabled() -> None:
    """
    Test UrlToCriteriaConverter class with operator injection when check_operator_injection is disabled.
    """
    url = 'https://api.example.com/users?filters[0][field]=age&filters[0][operator]=EQUAL&filters[0][value]=25'

    UrlToCriteriaConverter.convert(
        check_operator_injection=False,
        url=url,
        valid_operators=[Operator.GREATER, Operator.LESS],
        check_field_injection=False,
        check_direction_injection=False,
    )


@mark.unit_testing
def test_url_to_criteria_converter_with_operator_injection() -> None:
    """
    Test UrlToCriteriaConverter class with operator injection.
    """
    url = 'https://api.example.com/users?filters[0][field]=age&filters[0][operator]=EQUAL&filters[0][value]=25'

    with assert_raises(
        expected_exception=InvalidOperatorError,
        match='Invalid operator specified <<<EQUAL>>>. Valid operators are <<<GREATER, LESS>>>.',
    ):
        UrlToCriteriaConverter.convert(
            url=url,
            check_operator_injection=True,
            valid_operators=[Operator.GREATER, Operator.LESS],
            check_field_injection=False,
            check_direction_injection=False,
        )


@mark.unit_testing
def test_url_to_criteria_converter_with_valid_operator() -> None:
    """
    Test UrlToCriteriaConverter class with valid operator.
    """
    url = 'https://api.example.com/users?filters[0][field]=age&filters[0][operator]=GREATER&filters[0][value]=25'

    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_operator_injection=True,
        valid_operators=[Operator.GREATER, Operator.LESS],
        check_field_injection=False,
        check_direction_injection=False,
    )

    assert len(criteria.filters) == 1
    assert criteria.filters[0].field == 'age'
    assert criteria.filters[0].operator == Operator.GREATER
    assert criteria.filters[0].value == 25


@mark.unit_testing
def test_url_to_criteria_converter_with_multiple_filters_operator_injection() -> None:
    """
    Test UrlToCriteriaConverter class with multiple filters where one has invalid operator.
    """
    url = 'https://api.example.com/users?filters[0][field]=age&filters[0][operator]=GREATER&filters[0][value]=25&filters[1][field]=name&filters[1][operator]=EQUAL&filters[1][value]=John'

    with assert_raises(
        expected_exception=InvalidOperatorError,
        match='Invalid operator specified <<<EQUAL>>>. Valid operators are <<<GREATER, LESS>>>.',
    ):
        UrlToCriteriaConverter.convert(
            url=url,
            check_operator_injection=True,
            valid_operators=[Operator.GREATER, Operator.LESS],
            check_field_injection=False,
            check_direction_injection=False,
        )


@mark.unit_testing
def test_url_to_criteria_converter_with_complex_url_operator_injection() -> None:
    """
    Test UrlToCriteriaConverter class with complex URL containing invalid operator.
    """
    url = 'https://api.example.com/users?filters[0][field]=age&filters[0][operator]=GREATER&filters[0][value]=18&filters[1][field]=name&filters[1][operator]=LIKE&filters[1][value]=John&orders[0][field]=created_datetime&orders[0][direction]=DESC'

    with assert_raises(
        expected_exception=InvalidOperatorError,
        match='Invalid operator specified <<<LIKE>>>. Valid operators are <<<GREATER, LESS>>>.',
    ):
        UrlToCriteriaConverter.convert(
            url=url,
            check_operator_injection=True,
            valid_operators=[Operator.GREATER, Operator.LESS],
            check_field_injection=False,
            check_direction_injection=False,
        )


@mark.unit_testing
def test_url_to_criteria_converter_with_direction_injection_check_disabled() -> None:
    """
    Test UrlToCriteriaConverter class with direction injection when check_direction_injection is disabled.
    """
    url = 'https://api.example.com/users?orders[0][field]=name&orders[0][direction]=DESC'

    UrlToCriteriaConverter.convert(
        check_direction_injection=False,
        url=url,
        valid_directions=[Direction.ASC],
        check_field_injection=False,
        check_operator_injection=False,
    )


@mark.unit_testing
def test_url_to_criteria_converter_with_direction_injection() -> None:
    """
    Test UrlToCriteriaConverter class with direction injection.
    """
    url = 'https://api.example.com/users?orders[0][field]=name&orders[0][direction]=DESC'

    with assert_raises(
        expected_exception=InvalidDirectionError,
        match='Invalid direction specified <<<DESC>>>. Valid directions are <<<ASC>>>.',
    ):
        UrlToCriteriaConverter.convert(
            url=url,
            check_direction_injection=True,
            valid_directions=[Direction.ASC],
            check_field_injection=False,
            check_operator_injection=False,
        )


@mark.unit_testing
def test_url_to_criteria_converter_with_valid_direction() -> None:
    """
    Test UrlToCriteriaConverter class with valid direction.
    """
    url = 'https://api.example.com/users?orders[0][field]=name&orders[0][direction]=ASC'

    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_direction_injection=True,
        valid_directions=[Direction.ASC, Direction.DESC],
        check_field_injection=False,
        check_operator_injection=False,
    )

    assert len(criteria.orders) == 1
    assert criteria.orders[0].field == 'name'
    assert criteria.orders[0].direction == Direction.ASC


@mark.unit_testing
def test_url_to_criteria_converter_with_multiple_orders_direction_injection() -> None:
    """
    Test UrlToCriteriaConverter class with multiple orders where one has invalid direction.
    """
    url = 'https://api.example.com/users?orders[0][field]=name&orders[0][direction]=ASC&orders[1][field]=age&orders[1][direction]=DESC'

    with assert_raises(
        expected_exception=InvalidDirectionError,
        match='Invalid direction specified <<<DESC>>>. Valid directions are <<<ASC>>>.',
    ):
        UrlToCriteriaConverter.convert(
            url=url,
            check_direction_injection=True,
            valid_directions=[Direction.ASC],
            check_field_injection=False,
            check_operator_injection=False,
        )


@mark.unit_testing
def test_url_to_criteria_converter_with_complex_url_direction_injection() -> None:
    """
    Test UrlToCriteriaConverter class with complex URL containing invalid direction.
    """
    url = 'https://api.example.com/users?filters[0][field]=age&filters[0][operator]=GREATER&filters[0][value]=18&orders[0][field]=name&orders[0][direction]=ASC&orders[1][field]=created_datetime&orders[1][direction]=DESC'

    with assert_raises(
        expected_exception=InvalidDirectionError,
        match='Invalid direction specified <<<DESC>>>. Valid directions are <<<ASC>>>.',
    ):
        UrlToCriteriaConverter.convert(
            url=url,
            check_direction_injection=True,
            valid_directions=[Direction.ASC],
            check_field_injection=False,
            check_operator_injection=False,
        )


@mark.unit_testing
def test_url_to_criteria_converter_with_pagination_bounds_check_disabled() -> None:
    """
    Test UrlToCriteriaConverter with pagination bounds check disabled (should not raise).
    """
    url = 'https://api.example.com/users?page_size=50000&page_number=2000000'

    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_pagination_bounds=False,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    assert criteria.page_size == 50000
    assert criteria.page_number == 2000000
    assert criteria.filters == []
    assert criteria.orders == []


@mark.unit_testing
def test_url_to_criteria_converter_with_page_size_bounds_exceeded() -> None:
    """
    Test UrlToCriteriaConverter raises PaginationBoundsError when page_size exceeds limit.
    """
    url = 'https://api.example.com/users?page_size=50000&page_number=1'

    with assert_raises(
        expected_exception=PaginationBoundsError,
        match='Pagination <<<page_size>>> <<<50000>>> exceeds maximum allowed value <<<10000>>>.',
    ):
        UrlToCriteriaConverter.convert(
            url=url,
            check_pagination_bounds=True,
            max_page_size=10000,
            check_field_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
        )


@mark.unit_testing
def test_url_to_criteria_converter_with_page_number_bounds_exceeded() -> None:
    """
    Test UrlToCriteriaConverter raises PaginationBoundsError when page_number exceeds limit.
    """
    url = 'https://api.example.com/users?page_size=100&page_number=2000000'

    with assert_raises(
        expected_exception=PaginationBoundsError,
        match='Pagination <<<page_number>>> <<<2000000>>> exceeds maximum allowed value <<<1000000>>>.',
    ):
        UrlToCriteriaConverter.convert(
            url=url,
            check_pagination_bounds=True,
            max_page_number=1000000,
            check_field_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
        )


@mark.unit_testing
def test_url_to_criteria_converter_with_valid_pagination_bounds() -> None:
    """
    Test UrlToCriteriaConverter with valid pagination parameters within bounds.
    """
    url = 'https://api.example.com/users?page_size=100&page_number=1000'

    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_pagination_bounds=True,
        max_page_size=10000,
        max_page_number=1000000,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    assert criteria.page_size == 100
    assert criteria.page_number == 1000
    assert criteria.filters == []
    assert criteria.orders == []


@mark.unit_testing
def test_url_to_criteria_converter_with_custom_pagination_bounds() -> None:
    """
    Test UrlToCriteriaConverter with custom pagination bounds.
    """
    url = 'https://api.example.com/users?page_size=500&page_number=50000'

    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_pagination_bounds=True,
        max_page_size=1000,
        max_page_number=100000,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    assert criteria.page_size == 500
    assert criteria.page_number == 50000
    assert criteria.filters == []
    assert criteria.orders == []


@mark.unit_testing
def test_url_to_criteria_converter_with_none_pagination_bounds_check() -> None:
    """
    Test UrlToCriteriaConverter with no pagination and bounds checking enabled.
    """
    url = 'https://api.example.com/users'

    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_pagination_bounds=True,
        max_page_size=10000,
        max_page_number=1000000,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    assert criteria.page_size is None
    assert criteria.page_number is None
    assert criteria.filters == []
    assert criteria.orders == []


@mark.unit_testing
def test_url_to_criteria_converter_with_pagination_and_filters_bounds_check() -> None:
    """
    Test UrlToCriteriaConverter with pagination and filters together with bounds checking.
    """
    url = 'https://api.example.com/users?filters[0][field]=name&filters[0][operator]=EQUAL&filters[0][value]=John&page_size=100&page_number=5'

    criteria = UrlToCriteriaConverter.convert(
        url=url,
        check_pagination_bounds=True,
        max_page_size=1000,
        max_page_number=100,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    assert criteria.page_size == 100
    assert criteria.page_number == 5
    assert len(criteria.filters) == 1
    assert criteria.filters[0].field == 'name'
    assert criteria.filters[0].operator == Operator.EQUAL
    assert criteria.filters[0].value == 'John'


@mark.unit_testing
def test_url_to_criteria_converter_with_pagination_bounds_both_exceeded() -> None:
    """
    Test UrlToCriteriaConverter raises PaginationBoundsError for page_size when both exceed limits.
    """
    url = 'https://api.example.com/users?page_size=50000&page_number=2000000'

    with assert_raises(
        expected_exception=PaginationBoundsError,
        match='Pagination <<<page_size>>> <<<50000>>> exceeds maximum allowed value <<<10000>>>.',
    ):
        UrlToCriteriaConverter.convert(
            url=url,
            check_pagination_bounds=True,
            max_page_size=10000,
            max_page_number=1000000,
            check_field_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
        )


@mark.unit_testing
def test_url_to_criteria_converter_rejects_large_in_list() -> None:
    """
    Test URL converter rejects IN lists above the configured maximum.
    """
    values = ','.join(str(index) for index in range(UrlToCriteriaConverter.DEFAULT_MAX_IN_VALUES + 1))
    url = f'https://api.example.com/users?filters[0][field]=status&filters[0][operator]=IN&filters[0][value]={values}'

    with assert_raises(
        expected_exception=IntegrityError,
        match='exceeds maximum limit',
    ):
        UrlToCriteriaConverter.convert(url=url, valid_fields=['status'], valid_operators=[Operator.IN])


@mark.unit_testing
def test_url_to_criteria_converter_rejects_large_operator_allowlist() -> None:
    """
    Test URL converter rejects explicit operator allowlists above the configured maximum.
    """
    operators = [Operator.EQUAL] * (UrlToCriteriaConverter.DEFAULT_MAX_OPERATOR_ALLOWLIST + 1)

    with assert_raises(
        expected_exception=IntegrityError,
        match='valid_operators exceeds maximum limit',
    ):
        UrlToCriteriaConverter.convert(
            url='https://api.example.com/users?filters[0][field]=name&filters[0][operator]=EQUAL&filters[0][value]=Doe',
            valid_fields=['name'],
            valid_operators=operators,
        )


@mark.unit_testing
def test_url_to_criteria_array_overlap_filters_with_overlaps() -> None:
    """
    Test url to criteria array overlap filters with overlaps.
    """
    criteria = UrlToCriteriaConverter.convert(
        url=f'?filters[0][field]=regions&filters[0][operator]={Operator.OVERLAPS.value}&filters[0][value]=spain,andorra',
        valid_fields=['regions'],
        valid_operators=[Operator.OVERLAPS],
    )

    assert criteria.filters[0].field == 'regions'
    assert criteria.filters[0].operator == Operator.OVERLAPS
    assert criteria.filters[0].value == ['spain', 'andorra']


@mark.unit_testing
def test_url_to_criteria_array_overlap_filters_with_not_overlaps() -> None:
    """
    Test url to criteria array overlap filters with not overlaps.
    """
    criteria = UrlToCriteriaConverter.convert(
        url=f'?filters[0][field]=regions&filters[0][operator]={Operator.NOT_OVERLAPS.value}&filters[0][value]=spain,andorra',
        valid_fields=['regions'],
        valid_operators=[Operator.NOT_OVERLAPS],
    )

    assert criteria.filters[0].field == 'regions'
    assert criteria.filters[0].operator == Operator.NOT_OVERLAPS
    assert criteria.filters[0].value == ['spain', 'andorra']


@mark.unit_testing
def test_url_to_criteria_array_overlap_rejects_mixed_values_and_limits_with_overlaps() -> None:
    """
    Test url to criteria array overlap rejects mixed values and limits with overlaps.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^UrlToCriteriaConverter filter <<<filters\[0\]>>> has invalid value <<<spain,1>>> for operator <<<OVERLAPS>>>\.$',  # noqa: E501
    ):
        UrlToCriteriaConverter.convert(
            url=f'?filters[0][field]=regions&filters[0][operator]={Operator.OVERLAPS.value}&filters[0][value]=spain,1',
            valid_fields=['regions'],
            valid_operators=[Operator.OVERLAPS],
        )

    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^UrlToCriteriaConverter IN values for filter <<<spain,andorra>>> exceeds maximum limit of <<<1>>>\.$',
    ):
        UrlToCriteriaConverter.convert(
            url=f'?filters[0][field]=regions&filters[0][operator]={Operator.OVERLAPS.value}&filters[0][value]=spain,andorra',
            valid_fields=['regions'],
            valid_operators=[Operator.OVERLAPS],
            max_in_values=1,
        )


@mark.unit_testing
def test_url_to_criteria_array_overlap_rejects_mixed_values_and_limits_with_not_overlaps() -> None:
    """
    Test url to criteria array overlap rejects mixed values and limits with not overlaps.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^UrlToCriteriaConverter filter <<<filters\[0\]>>> has invalid value <<<spain,1>>> for operator <<<NOT_OVERLAPS>>>\.$',  # noqa: E501
    ):
        UrlToCriteriaConverter.convert(
            url=f'?filters[0][field]=regions&filters[0][operator]={Operator.NOT_OVERLAPS.value}&filters[0][value]=spain,1',
            valid_fields=['regions'],
            valid_operators=[Operator.NOT_OVERLAPS],
        )

    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^UrlToCriteriaConverter IN values for filter <<<spain,andorra>>> exceeds maximum limit of <<<1>>>\.$',
    ):
        UrlToCriteriaConverter.convert(
            url=f'?filters[0][field]=regions&filters[0][operator]={Operator.NOT_OVERLAPS.value}&filters[0][value]=spain,andorra',
            valid_fields=['regions'],
            valid_operators=[Operator.NOT_OVERLAPS],
            max_in_values=1,
        )


@mark.unit_testing
def test_url_overlap_validation_rejects_empty_list() -> None:
    """
    Test UrlToCriteriaConverter overlap validation rejects a empty list.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^OVERLAPS and NOT_OVERLAPS require a non-empty list of values\.$',
    ):
        UrlToCriteriaConverter._validate_overlap_values(value=[])


@mark.unit_testing
def test_url_overlap_validation_rejects_non_list() -> None:
    """
    Test UrlToCriteriaConverter overlap validation rejects a non list.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^OVERLAPS and NOT_OVERLAPS require a non-empty list of values\.$',
    ):
        UrlToCriteriaConverter._validate_overlap_values(value='spain')


@mark.unit_testing
def test_url_overlap_rejects_non_finite_values() -> None:
    """
    Test UrlToCriteriaConverter rejects non-finite overlap values.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^UrlToCriteriaConverter filter <<<filters\[0\]>>> has invalid value <<<1e9999>>> for operator <<<OVERLAPS>>>\.$',  # noqa: E501
    ) as exception:
        UrlToCriteriaConverter.convert(
            url='?filters[0][field]=regions&filters[0][operator]=OVERLAPS&filters[0][value]=1e9999',
            valid_fields=['regions'],
            valid_operators=[Operator.OVERLAPS],
        )

    assert isinstance(exception.value.__cause__, IntegrityError)
    assert str(exception.value.__cause__) == 'OVERLAPS and NOT_OVERLAPS require finite numeric values.'


@mark.unit_testing
def test_url_to_criteria_converter_with_case_insensitive_filter_generates_parameterized_sql() -> None:
    """
    Test that case-insensitive URL filters produce parameterized SQL alongside case-sensitive filters.
    """
    criteria = UrlToCriteriaConverter.convert(
        url=(
            '?filters[1][field]=name&filters[1][operator]=CONTAINS&filters[1][value]=AbC%25'
            '&filters[1][ignore_case]=true&filters[3][field]=status&filters[3][operator]=EQUAL'
            '&filters[3][value]=enabled'
        ),
        allow_ignore_case=True,
        ignore_case_fields=['name'],
        valid_fields=['name', 'status'],
        valid_operators=[Operator.CONTAINS, Operator.EQUAL],
    )
    expected = Criteria(
        filters=[
            Filter(field='name', operator=Operator.CONTAINS, value='AbC%', ignore_case=True),
            Filter(field='status', operator=Operator.EQUAL, value='enabled'),
        ],
    )
    query, parameters = CriteriaToPostgresqlConverter.convert(
        criteria=criteria,
        table='example',
        valid_columns=['name', 'status'],
        valid_operators=[Operator.CONTAINS, Operator.EQUAL],
    )

    assert criteria == expected
    assert query == 'SELECT * FROM "example" WHERE LOWER(CAST("name" AS text) COLLATE "C") LIKE \'%%\' || LOWER(CAST(%(parameter_0)s AS text) COLLATE "C") || \'%%\' ESCAPE \'!\' AND "status" = %(parameter_1)s;'  # noqa: E501  # fmt: skip
    assert parameters == {'parameter_0': 'AbC!%', 'parameter_1': 'enabled'}


@mark.unit_testing
def test_url_to_criteria_converter_rejects_ignore_case_without_opt_in() -> None:
    """
    Test that an endpoint must explicitly enable the ignore_case flag.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^UrlToCriteriaConverter filter <<<filters\[0\]>>> cannot specify ignore_case unless allow_ignore_case is enabled\.$',  # noqa: E501
    ):
        UrlToCriteriaConverter.convert(
            url='?filters[0][field]=name&filters[0][operator]=EQUAL&filters[0][value]=a&filters[0][ignore_case]=true',
            valid_fields=['name'],
            valid_operators=[Operator.EQUAL],
        )


@mark.unit_testing
def test_url_to_criteria_converter_preserves_numeric_text_with_ignore_case() -> None:
    """
    Test that case-insensitive comparison retains numeric-looking values as literal strings.
    """
    criteria = UrlToCriteriaConverter.convert(
        url='?filters[0][field]=name&filters[0][operator]=EQUAL&filters[0][value]=00123&filters[0][ignore_case]=true',
        allow_ignore_case=True,
        valid_fields=['name'],
        valid_operators=[Operator.EQUAL],
    )
    expected = Criteria(filters=[Filter(field='name', operator=Operator.EQUAL, value='00123', ignore_case=True)])

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_preserves_membership_text_with_ignore_case() -> None:
    """
    Test that case-insensitive membership retains numeric-looking values as literal strings.
    """
    criteria = UrlToCriteriaConverter.convert(
        url='?filters[0][field]=name&filters[0][operator]=IN&filters[0][value]=00123,Abc&filters[0][ignore_case]=true',
        allow_ignore_case=True,
        valid_fields=['name'],
        valid_operators=[Operator.IN],
    )
    expected = Criteria(filters=[Filter(field='name', operator=Operator.IN, value=['00123', 'Abc'], ignore_case=True)])

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_rejects_ignore_case_for_unallowlisted_field() -> None:
    """
    Test that case-insensitive comparison is limited to the configured fields.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^UrlToCriteriaConverter filter <<<filters\[0\]>>> field <<<status>>> does not allow ignore_case\.$',
    ):
        UrlToCriteriaConverter.convert(
            url=(
                '?filters[0][field]=status&filters[0][operator]=EQUAL&filters[0][value]=enabled'
                '&filters[0][ignore_case]=true'
            ),
            allow_ignore_case=True,
            ignore_case_fields=['name'],
            valid_fields=['status'],
            valid_operators=[Operator.EQUAL],
        )


@mark.unit_testing
def test_url_to_criteria_converter_rejects_invalid_ignore_case_flag() -> None:
    """
    Test that the ignore_case URL flag accepts only true or false.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^UrlToCriteriaConverter filter <<<filters\[3\]>>> has invalid ignore_case value <<<yes>>>; expected <<<true>>> or <<<false>>>\.$',  # noqa: E501
    ):
        UrlToCriteriaConverter.convert(
            url='?filters[3][field]=name&filters[3][operator]=EQUAL&filters[3][value]=a&filters[3][ignore_case]=yes',
            allow_ignore_case=True,
            valid_fields=['name'],
            valid_operators=[Operator.EQUAL],
        )


@mark.unit_testing
def test_url_to_criteria_converter_rejects_unsupported_operator_with_ignore_case() -> None:
    """
    Test that operators without case-insensitive support are rejected.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^UrlToCriteriaConverter filter <<<filters\[0\]>>>: Operator <<<GREATER>>> does not support ignore_case\.$',  # noqa: E501
    ):
        UrlToCriteriaConverter.convert(
            url='?filters[0][field]=name&filters[0][operator]=GREATER&filters[0][value]=a&filters[0][ignore_case]=true',
            allow_ignore_case=True,
            valid_fields=['name'],
            valid_operators=[Operator.GREATER],
        )


@mark.unit_testing
def test_url_to_criteria_converter_enforces_membership_limit_with_ignore_case() -> None:
    """
    Test that case-insensitive membership filters respect the configured value limit.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^UrlToCriteriaConverter IN values for filter <<<a,b>>> exceeds maximum limit of <<<1>>>\.$',
    ):
        UrlToCriteriaConverter.convert(
            url='?filters[0][field]=name&filters[0][operator]=IN&filters[0][value]=a,b&filters[0][ignore_case]=true',
            allow_ignore_case=True,
            valid_fields=['name'],
            valid_operators=[Operator.IN],
            max_in_values=1,
        )


@mark.unit_testing
def test_url_to_criteria_converter_without_ignore_case_is_case_sensitive() -> None:
    """
    Test that URL filters remain case-sensitive when the ignore_case flag is absent.
    """
    criteria = UrlToCriteriaConverter.convert(
        url='?filters[0][field]=name&filters[0][operator]=EQUAL&filters[0][value]=Example',
        valid_fields=['name'],
        valid_operators=[Operator.EQUAL],
    )
    expected = Criteria(filters=[Filter(field='name', operator=Operator.EQUAL, value='Example')])

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_propagates_filter_error_without_ignore_case() -> None:
    """
    Test that a Filter validation error is raised unchanged when the filter does not use ignore_case.

    value_object_pattern renames validator classes in its messages in a non-deterministic order, so the same error can
    start with `Filter` or `TrimmedFilter`. The pattern accepts both and checks the rest of the message exactly.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^(Trimmed)?Filter field <<< name>>> contains leading or trailing whitespaces\. Only trimmed values are allowed\.$',  # noqa: E501
    ):
        UrlToCriteriaConverter.convert(
            url='?filters[0][field]=%20name&filters[0][operator]=EQUAL&filters[0][value]=a',
            valid_fields=[' name'],
            valid_operators=[Operator.EQUAL],
        )


class _UppercaseCountryValueObject(StringValueObject):
    """
    String value object that uppercases its value, used to test field rule value objects.
    """

    @process(order=0)
    def _uppercase(self, value: str) -> str:
        """
        Uppercase the value.

        Args:
            value (str): The value to normalize.

        Returns:
            str: The uppercased value.
        """
        return value.upper()


class _CountryCodeValueObject(StringValueObject):
    """
    String value object that only accepts two letters, used to test field rule value object error messages.
    """

    @validation(order=0)
    def _ensure_two_letters(self, value: str) -> None:
        """
        Ensure the value has exactly two letters.

        Args:
            value (str): The value to validate.

        Raises:
            ValueError: If the value is not two letters.
        """
        if len(value) != 2 or not value.isalpha():
            raise ValueError(f'_CountryCodeValueObject value <<<{value}>>> must be two letters.')


class _ValueOnlyCountryCodeValueObject(_CountryCodeValueObject):
    """
    Two letter value object whose constructor only accepts value, used to test the title and parameter fallback.
    """

    def __init__(self, *, value: str) -> None:
        """
        Build the value object without title or parameter.

        Args:
            value (str): The value.
        """
        super().__init__(value=value)


def _parser_must_not_be_called(value: object) -> object:
    """
    Fail the test when a field rule parser runs.

    Args:
        value (object): The value passed to the parser.

    Raises:
        AssertionError: Always.
    """
    raise AssertionError(f'Parser must not be called for <<<{value}>>>.')


@mark.unit_testing
def test_url_to_criteria_converter_field_rule_keeps_raw_text_instead_of_inferring_type() -> None:
    """
    Test a field rule receives the raw query string, so numeric-looking text stays text.
    """
    criteria = UrlToCriteriaConverter.convert(
        url='?filters[0][field]=postal_code&filters[0][operator]=EQUAL&filters[0][value]=00123',
        valid_fields=['postal_code'],
        valid_operators=[Operator.EQUAL],
        field_rules={'postal_code': FilterFieldRule(operators={Operator.EQUAL}, parse_value=str)},
    )

    assert criteria.filters == [Filter(field='postal_code', operator=Operator.EQUAL, value='00123')]


@mark.unit_testing
def test_url_to_criteria_converter_field_rule_parses_value() -> None:
    """
    Test a field rule converts a scalar value with parse_value.
    """
    criteria = UrlToCriteriaConverter.convert(
        url='?filters[0][field]=identifier&filters[0][operator]=EQUAL&filters[0][value]=3fa85f64-5717-4562-b3fc-2c963f66afa6',
        valid_fields=['identifier'],
        valid_operators=[Operator.EQUAL],
        field_rules={'identifier': FilterFieldRule(operators={Operator.EQUAL}, parse_value=UUID)},
    )

    assert criteria.filters == [
        Filter(field='identifier', operator=Operator.EQUAL, value=UUID('3fa85f64-5717-4562-b3fc-2c963f66afa6'))
    ]


@mark.unit_testing
def test_url_to_criteria_converter_field_rule_parses_each_in_value() -> None:
    """
    Test a field rule parses every element of an IN value.
    """
    criteria = UrlToCriteriaConverter.convert(
        url='?filters[0][field]=identifier&filters[0][operator]=IN&filters[0][value]=3fa85f64-5717-4562-b3fc-2c963f66afa6,6fa459ea-ee8a-3ca4-894e-db77e160355e',
        valid_fields=['identifier'],
        valid_operators=[Operator.IN],
        field_rules={'identifier': FilterFieldRule(operators={Operator.IN}, parse_value=UUID)},
    )

    assert criteria.filters == [
        Filter(
            field='identifier',
            operator=Operator.IN,
            value=[UUID('3fa85f64-5717-4562-b3fc-2c963f66afa6'), UUID('6fa459ea-ee8a-3ca4-894e-db77e160355e')],
        ),
    ]


@mark.unit_testing
def test_url_to_criteria_converter_field_rule_parses_each_between_value() -> None:
    """
    Test a field rule parses both bounds of a BETWEEN value.
    """
    criteria = UrlToCriteriaConverter.convert(
        url='?filters[0][field]=age&filters[0][operator]=BETWEEN&filters[0][value]=18,65',
        valid_fields=['age'],
        valid_operators=[Operator.BETWEEN],
        field_rules={'age': FilterFieldRule(operators={Operator.BETWEEN}, parse_value=int)},
    )

    assert criteria.filters == [Filter(field='age', operator=Operator.BETWEEN, value=[18, 65])]


@mark.unit_testing
def test_url_to_criteria_converter_field_rule_skips_parser_for_null_check() -> None:
    """
    Test a field rule does not call its parser for IS_NULL.
    """
    criteria = UrlToCriteriaConverter.convert(
        url='?filters[0][field]=deleted_at&filters[0][operator]=IS_NULL&filters[0][value]=',
        valid_fields=['deleted_at'],
        valid_operators=[Operator.IS_NULL],
        field_rules={
            'deleted_at': FilterFieldRule(operators={Operator.IS_NULL}, parse_value=_parser_must_not_be_called)
        },
    )

    assert criteria.filters == [Filter(field='deleted_at', operator=Operator.IS_NULL, value=None)]


@mark.unit_testing
def test_url_to_criteria_converter_field_rule_parses_each_not_in_value() -> None:
    """
    Test a field rule parses every element of a NOT_IN value.
    """
    criteria = UrlToCriteriaConverter.convert(
        url='?filters[0][field]=age&filters[0][operator]=NOT_IN&filters[0][value]=18,65',
        valid_fields=['age'],
        valid_operators=[Operator.NOT_IN],
        field_rules={'age': FilterFieldRule(operators={Operator.NOT_IN}, parse_value=int)},
    )

    assert criteria.filters == [Filter(field='age', operator=Operator.NOT_IN, value=[18, 65])]


@mark.unit_testing
def test_url_to_criteria_converter_field_rule_parses_each_not_between_value() -> None:
    """
    Test a field rule parses both bounds of a NOT_BETWEEN value.
    """
    criteria = UrlToCriteriaConverter.convert(
        url='?filters[0][field]=age&filters[0][operator]=NOT_BETWEEN&filters[0][value]=18,65',
        valid_fields=['age'],
        valid_operators=[Operator.NOT_BETWEEN],
        field_rules={'age': FilterFieldRule(operators={Operator.NOT_BETWEEN}, parse_value=int)},
    )

    assert criteria.filters == [Filter(field='age', operator=Operator.NOT_BETWEEN, value=[18, 65])]


@mark.unit_testing
def test_url_to_criteria_converter_field_rule_parses_each_overlap_value() -> None:
    """
    Test a field rule parses every element of an OVERLAPS value.
    """
    criteria = UrlToCriteriaConverter.convert(
        url='?filters[0][field]=tags&filters[0][operator]=OVERLAPS&filters[0][value]=red,blue',
        valid_fields=['tags'],
        valid_operators=[Operator.OVERLAPS],
        field_rules={'tags': FilterFieldRule(operators={Operator.OVERLAPS}, parse_value=str.upper)},
    )

    assert criteria.filters == [Filter(field='tags', operator=Operator.OVERLAPS, value=['RED', 'BLUE'])]


@mark.unit_testing
def test_url_to_criteria_converter_field_rule_parses_each_not_overlap_value() -> None:
    """
    Test a field rule parses every element of a NOT_OVERLAPS value.
    """
    criteria = UrlToCriteriaConverter.convert(
        url='?filters[0][field]=tags&filters[0][operator]=NOT_OVERLAPS&filters[0][value]=red,blue',
        valid_fields=['tags'],
        valid_operators=[Operator.NOT_OVERLAPS],
        field_rules={'tags': FilterFieldRule(operators={Operator.NOT_OVERLAPS}, parse_value=str.upper)},
    )

    assert criteria.filters == [Filter(field='tags', operator=Operator.NOT_OVERLAPS, value=['RED', 'BLUE'])]


@mark.unit_testing
def test_url_to_criteria_converter_field_rule_skips_parser_for_not_null_check() -> None:
    """
    Test a field rule does not call its parser for IS_NOT_NULL.
    """
    criteria = UrlToCriteriaConverter.convert(
        url='?filters[0][field]=deleted_at&filters[0][operator]=IS_NOT_NULL&filters[0][value]=',
        valid_fields=['deleted_at'],
        valid_operators=[Operator.IS_NOT_NULL],
        field_rules={
            'deleted_at': FilterFieldRule(operators={Operator.IS_NOT_NULL}, parse_value=_parser_must_not_be_called)
        },
    )

    assert criteria.filters == [Filter(field='deleted_at', operator=Operator.IS_NOT_NULL, value=None)]


@mark.unit_testing
def test_url_to_criteria_converter_field_rule_parses_value_with_ignore_case() -> None:
    """
    Test a field rule parses the value of a case-insensitive filter and keeps ignore_case.
    """
    criteria = UrlToCriteriaConverter.convert(
        url='?filters[0][field]=name&filters[0][operator]=EQUAL&filters[0][value]=abc&filters[0][ignore_case]=true',
        allow_ignore_case=True,
        valid_fields=['name'],
        valid_operators=[Operator.EQUAL],
        field_rules={'name': FilterFieldRule(operators={Operator.EQUAL}, parse_value=str.upper)},
    )

    assert criteria.filters == [Filter(field='name', operator=Operator.EQUAL, value='ABC', ignore_case=True)]


@mark.unit_testing
def test_url_to_criteria_converter_field_rule_rejects_operator_not_in_rule() -> None:
    """
    Test a field rule rejects an operator it does not list, even when the endpoint allows it.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match='UrlToCriteriaConverter filter field <<<postal_code>>> does not allow operator <<<IN>>>. Allowed operators are <<<EQUAL>>>.',  # noqa: E501
    ):
        UrlToCriteriaConverter.convert(
            url='?filters[0][field]=postal_code&filters[0][operator]=IN&filters[0][value]=00123,00124',
            valid_fields=['postal_code'],
            valid_operators=[Operator.EQUAL, Operator.IN],
            field_rules={'postal_code': FilterFieldRule(operators={Operator.EQUAL}, parse_value=str)},
        )


@mark.unit_testing
def test_url_to_criteria_converter_field_rule_requires_rule_for_every_field() -> None:
    """
    Test that configured field rules require a rule for every filter field.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match='UrlToCriteriaConverter filter field <<<hostname>>> has no field rule.',
    ):
        UrlToCriteriaConverter.convert(
            url='?filters[0][field]=hostname&filters[0][operator]=EQUAL&filters[0][value]=example.com',
            valid_fields=['hostname', 'postal_code'],
            valid_operators=[Operator.EQUAL],
            field_rules={'postal_code': FilterFieldRule(operators={Operator.EQUAL})},
        )


@mark.unit_testing
def test_url_to_criteria_converter_field_rule_reports_invalid_value() -> None:
    """
    Test a value the field rule cannot parse raises IntegrityError with the field name.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match='UrlToCriteriaConverter filter field <<<identifier>>> has invalid value <<<abc>>>: badly formed hexadecimal UUID string',  # noqa: E501
    ):
        UrlToCriteriaConverter.convert(
            url='?filters[0][field]=identifier&filters[0][operator]=EQUAL&filters[0][value]=abc',
            valid_fields=['identifier'],
            valid_operators=[Operator.EQUAL],
            field_rules={'identifier': FilterFieldRule(operators={Operator.EQUAL}, parse_value=UUID)},
        )


@mark.unit_testing
def test_url_to_criteria_converter_field_rule_resolves_field_alias_before_lookup() -> None:
    """
    Test field rules are looked up by the mapped field name.
    """
    criteria = UrlToCriteriaConverter.convert(
        url='?filters[0][field]=zip&filters[0][operator]=EQUAL&filters[0][value]=00123',
        fields_mapping={'zip': 'postal_code'},
        valid_fields=['postal_code'],
        valid_operators=[Operator.EQUAL],
        field_rules={'postal_code': FilterFieldRule(operators={Operator.EQUAL}, parse_value=str)},
    )

    assert criteria.filters == [Filter(field='postal_code', operator=Operator.EQUAL, value='00123')]


@mark.unit_testing
def test_url_to_criteria_converter_field_rule_uses_value_object() -> None:
    """
    Test a value object class given as parse_value validates and normalizes each value.
    """
    criteria = UrlToCriteriaConverter.convert(
        url='?filters[0][field]=country&filters[0][operator]=IN&filters[0][value]=es,fr',
        valid_fields=['country'],
        valid_operators=[Operator.IN],
        field_rules={'country': FilterFieldRule(operators={Operator.IN}, parse_value=_UppercaseCountryValueObject)},
    )

    assert criteria.filters == [Filter(field='country', operator=Operator.IN, value=['ES', 'FR'])]


@mark.unit_testing
def test_url_to_criteria_converter_field_rule_reports_value_object_error_with_converter_and_field() -> None:
    """
    Test a value object error names the converter and the field instead of the value object class.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match='UrlToCriteriaConverter filter field <<<country>>> has invalid value <<<e1>>>: UrlToCriteriaConverter country <<<e1>>> must be two letters.',  # noqa: E501
    ):
        UrlToCriteriaConverter.convert(
            url='?filters[0][field]=country&filters[0][operator]=EQUAL&filters[0][value]=e1',
            valid_fields=['country'],
            valid_operators=[Operator.EQUAL],
            field_rules={'country': FilterFieldRule(operators={Operator.EQUAL}, parse_value=_CountryCodeValueObject)},
        )


@mark.unit_testing
def test_url_to_criteria_converter_field_rule_reports_value_object_error_for_list_element() -> None:
    """
    Test a value object error in an IN list names the invalid element.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match='UrlToCriteriaConverter filter field <<<country>>> has invalid value <<<e1>>>: UrlToCriteriaConverter country <<<e1>>> must be two letters.',  # noqa: E501
    ):
        UrlToCriteriaConverter.convert(
            url='?filters[0][field]=country&filters[0][operator]=IN&filters[0][value]=es,e1',
            valid_fields=['country'],
            valid_operators=[Operator.IN],
            field_rules={'country': FilterFieldRule(operators={Operator.IN}, parse_value=_CountryCodeValueObject)},
        )


@mark.unit_testing
def test_url_to_criteria_converter_field_rule_keeps_value_object_name_when_it_does_not_accept_title() -> None:
    """
    Test a value object whose constructor does not accept title and parameter keeps its own name in the error.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match='UrlToCriteriaConverter filter field <<<country>>> has invalid value <<<e1>>>: _ValueOnlyCountryCodeValueObject value <<<e1>>> must be two letters.',  # noqa: E501
    ):
        UrlToCriteriaConverter.convert(
            url='?filters[0][field]=country&filters[0][operator]=EQUAL&filters[0][value]=e1',
            valid_fields=['country'],
            valid_operators=[Operator.EQUAL],
            field_rules={
                'country': FilterFieldRule(operators={Operator.EQUAL}, parse_value=_ValueOnlyCountryCodeValueObject)
            },
        )


@mark.unit_testing
def test_url_to_criteria_converter_field_rule_keeps_endpoint_allowlists() -> None:
    """
    Test the endpoint operator allowlist still applies when a field rule allows the operator.
    """
    with assert_raises(
        expected_exception=InvalidOperatorError,
        match='Invalid operator specified <<<IN>>>. Valid operators are <<<EQUAL>>>.',
    ):
        UrlToCriteriaConverter.convert(
            url='?filters[0][field]=postal_code&filters[0][operator]=IN&filters[0][value]=00123,00124',
            valid_fields=['postal_code'],
            valid_operators=[Operator.EQUAL],
            field_rules={'postal_code': FilterFieldRule(operators={Operator.EQUAL, Operator.IN}, parse_value=str)},
        )


@mark.unit_testing
def test_url_to_criteria_converter_field_rule_without_value_parsing_keeps_type_inference() -> None:
    """
    Test a field rule without parse_value keeps the generic type inference.
    """
    criteria = UrlToCriteriaConverter.convert(
        url='?filters[0][field]=age&filters[0][operator]=EQUAL&filters[0][value]=18',
        valid_fields=['age'],
        valid_operators=[Operator.EQUAL],
        field_rules={'age': FilterFieldRule(operators={Operator.EQUAL})},
    )

    assert criteria.filters == [Filter(field='age', operator=Operator.EQUAL, value=18)]


@mark.unit_testing
def test_url_to_criteria_converter_accepts_built_in_operator_alias() -> None:
    """
    Test that the URL converter accepts the built-in operator aliases shared with the body converter.
    """
    criteria = UrlToCriteriaConverter.convert(
        url='?filters[0][field]=age&filters[0][operator]=GTE&filters[0][value]=18',
        valid_fields=['age'],
        valid_operators=[Operator.GREATER_OR_EQUAL],
    )

    assert criteria.filters == [Filter(field='age', operator=Operator.GREATER_OR_EQUAL, value=18)]


@mark.unit_testing
def test_url_to_criteria_converter_normalizes_operator_case_spaces_and_hyphens() -> None:
    """
    Test that URL operator names are matched without regard to case, spaces, or hyphens.
    """
    criteria = UrlToCriteriaConverter.convert(
        url='?filters[0][field]=age&filters[0][operator]=greater-than&filters[0][value]=18&filters[1][field]=age&filters[1][operator]=less+or+equal&filters[1][value]=65',  # noqa: E501
        valid_fields=['age'],
        valid_operators=[Operator.GREATER, Operator.LESS_OR_EQUAL],
    )

    assert criteria.filters == [
        Filter(field='age', operator=Operator.GREATER, value=18),
        Filter(field='age', operator=Operator.LESS_OR_EQUAL, value=65),
    ]


@mark.unit_testing
def test_url_to_criteria_converter_accepts_custom_operator_mapping() -> None:
    """
    Test that a custom operator alias is resolved before validation.
    """
    criteria = UrlToCriteriaConverter.convert(
        url='?filters[0][field]=age&filters[0][operator]=min&filters[0][value]=18',
        operator_mapping={'MIN': Operator.GREATER_OR_EQUAL},
        valid_fields=['age'],
        valid_operators=[Operator.GREATER_OR_EQUAL],
    )

    assert criteria.filters == [Filter(field='age', operator=Operator.GREATER_OR_EQUAL, value=18)]


@mark.unit_testing
def test_url_to_criteria_converter_validates_operator_alias_against_allowlist() -> None:
    """
    Test that an operator alias is validated against valid_operators by the operator it resolves to.
    """
    with assert_raises(
        expected_exception=InvalidOperatorError,
        match=r'^Invalid operator specified <<<GREATER_OR_EQUAL>>>\. Valid operators are <<<EQUAL>>>\.$',
    ):
        UrlToCriteriaConverter.convert(
            url='?filters[0][field]=age&filters[0][operator]=min&filters[0][value]=18',
            operator_mapping={'MIN': Operator.GREATER_OR_EQUAL},
            valid_fields=['age'],
            valid_operators=[Operator.EQUAL],
        )


@mark.unit_testing
def test_url_to_criteria_converter_rejects_unmapped_operator_alias() -> None:
    """
    Test that an alias outside the built-in and custom mappings is rejected.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^UrlToCriteriaConverter filter <<<filters\[0\]>>> has unsupported operator <<<AT_LEAST>>>\.$',
    ):
        UrlToCriteriaConverter.convert(
            url='?filters[0][field]=age&filters[0][operator]=AT_LEAST&filters[0][value]=18',
            operator_mapping={'MIN': Operator.GREATER_OR_EQUAL},
            valid_fields=['age'],
            valid_operators=[Operator.GREATER_OR_EQUAL],
        )


@mark.unit_testing
def test_url_to_criteria_converter_parses_value_field_as_mapped_field_reference() -> None:
    """
    Test that value_field becomes a field reference after applying the fields mapping.
    """
    criteria = UrlToCriteriaConverter.convert(
        url='?filters[0][field]=updated&filters[0][operator]=GREATER&filters[0][value_field]=created',
        fields_mapping={'updated': 'updated_at', 'created': 'created_at'},
        allow_field_references=True,
        valid_fields=['updated_at', 'created_at'],
        valid_operators=[Operator.GREATER],
    )

    assert criteria.filters == [
        Filter(field='updated_at', operator=Operator.GREATER, value=FieldReference(field='created_at')),
    ]


@mark.unit_testing
def test_url_to_criteria_converter_value_field_generates_column_comparison_sql() -> None:
    """
    Test that a URL field reference renders as a column comparison without bound parameters.
    """
    criteria = UrlToCriteriaConverter.convert(
        url='?filters[0][field]=updated_at&filters[0][operator]=GREATER&filters[0][value_field]=created_at',
        allow_field_references=True,
        valid_fields=['updated_at', 'created_at'],
        valid_operators=[Operator.GREATER],
    )
    query, parameters = CriteriaToPostgresqlConverter.convert(
        criteria=criteria,
        table='task',
        valid_columns=['updated_at', 'created_at'],
        valid_operators=[Operator.GREATER],
    )

    assert query == 'SELECT * FROM "task" WHERE "updated_at" > "created_at";'
    assert parameters == {}


@mark.unit_testing
def test_url_to_criteria_converter_parses_between_value_field_as_two_references() -> None:
    """
    Test that a range operator reads two comma-separated referenced fields.
    """
    criteria = UrlToCriteriaConverter.convert(
        url='?filters[0][field]=price&filters[0][operator]=BETWEEN&filters[0][value_field]=min_price,max_price',
        allow_field_references=True,
        valid_fields=['price', 'min_price', 'max_price'],
        valid_operators=[Operator.BETWEEN],
    )

    assert criteria.filters == [
        Filter(
            field='price',
            operator=Operator.BETWEEN,
            value=[FieldReference(field='min_price'), FieldReference(field='max_price')],
        ),
    ]


@mark.unit_testing
def test_url_to_criteria_converter_parses_in_value_field_as_reference_list() -> None:
    """
    Test that a membership operator reads comma-separated referenced fields and trims each name.
    """
    criteria = UrlToCriteriaConverter.convert(
        url='?filters[0][field]=email&filters[0][operator]=IN&filters[0][value_field]=work_email,%20home_email',
        allow_field_references=True,
        valid_fields=['email', 'work_email', 'home_email'],
        valid_operators=[Operator.IN],
    )

    assert criteria.filters == [
        Filter(
            field='email',
            operator=Operator.IN,
            value=[FieldReference(field='work_email'), FieldReference(field='home_email')],
        ),
    ]


@mark.unit_testing
def test_url_to_criteria_converter_rejects_value_field_without_opt_in() -> None:
    """
    Test that an endpoint must explicitly enable field references.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^UrlToCriteriaConverter filter <<<filters\[0\]>>> cannot specify value_field unless allow_field_references is enabled\.$',  # noqa: E501
    ):
        UrlToCriteriaConverter.convert(
            url='?filters[0][field]=updated_at&filters[0][operator]=GREATER&filters[0][value_field]=created_at',
            valid_fields=['updated_at', 'created_at'],
            valid_operators=[Operator.GREATER],
        )


@mark.unit_testing
def test_url_to_criteria_converter_rejects_value_and_value_field_together() -> None:
    """
    Test that a filter cannot send both a literal value and a field reference.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^UrlToCriteriaConverter filter <<<filters\[0\]>>> cannot specify both value and value_field\.$',
    ):
        UrlToCriteriaConverter.convert(
            url='?filters[0][field]=updated_at&filters[0][operator]=GREATER&filters[0][value]=1&filters[0][value_field]=created_at',  # noqa: E501
            allow_field_references=True,
            valid_fields=['updated_at', 'created_at'],
            valid_operators=[Operator.GREATER],
        )


@mark.unit_testing
def test_url_to_criteria_converter_rejects_value_field_outside_valid_fields() -> None:
    """
    Test that a referenced field is validated against valid_fields like the filter field.
    """
    with assert_raises(
        expected_exception=InvalidColumnError,
        match=r'^Invalid column specified <<<password_hash>>>\. Valid columns are <<<updated_at, created_at>>>\.$',
    ):
        UrlToCriteriaConverter.convert(
            url='?filters[0][field]=updated_at&filters[0][operator]=EQUAL&filters[0][value_field]=password_hash',
            allow_field_references=True,
            valid_fields=['updated_at', 'created_at'],
            valid_operators=[Operator.EQUAL],
        )


@mark.unit_testing
def test_url_to_criteria_converter_rejects_between_value_field_with_one_reference() -> None:
    """
    Test that a range field reference requires exactly two referenced fields.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^UrlToCriteriaConverter filter <<<filters\[0\]>>>: Operator <<<BETWEEN>>> requires exactly two operands\.$',  # noqa: E501
    ):
        UrlToCriteriaConverter.convert(
            url='?filters[0][field]=price&filters[0][operator]=BETWEEN&filters[0][value_field]=min_price',
            allow_field_references=True,
            valid_fields=['price', 'min_price'],
            valid_operators=[Operator.BETWEEN],
        )


@mark.unit_testing
def test_url_to_criteria_converter_rejects_value_field_for_null_check() -> None:
    """
    Test that null check operators reject a field reference operand.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^UrlToCriteriaConverter filter <<<filters\[0\]>>>: Operator <<<IS_NULL>>> does not support a FieldReference value\.$',  # noqa: E501
    ):
        UrlToCriteriaConverter.convert(
            url='?filters[0][field]=deleted_at&filters[0][operator]=IS_NULL&filters[0][value_field]=created_at',
            allow_field_references=True,
            valid_fields=['deleted_at', 'created_at'],
            valid_operators=[Operator.IS_NULL],
        )


@mark.unit_testing
def test_url_to_criteria_converter_rejects_empty_value_field() -> None:
    """
    Test that an empty referenced field name is rejected with the filter index.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^UrlToCriteriaConverter filter <<<filters\[0\]>>> reference field must be a string that is non-empty, trimmed, and printable\.$',  # noqa: E501
    ):
        UrlToCriteriaConverter.convert(
            url='?filters[0][field]=updated_at&filters[0][operator]=GREATER&filters[0][value_field]=',
            allow_field_references=True,
            valid_fields=['updated_at'],
            valid_operators=[Operator.GREATER],
        )


@mark.unit_testing
def test_url_to_criteria_converter_rejects_in_value_field_above_max_in_values() -> None:
    """
    Test that a membership reference list is limited by max_in_values.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^UrlToCriteriaConverter IN values for filter <<<filters\[0\]>>> exceeds maximum limit of <<<2>>>\.$',
    ):
        UrlToCriteriaConverter.convert(
            url='?filters[0][field]=email&filters[0][operator]=IN&filters[0][value_field]=work_email,home_email,other_email',  # noqa: E501
            allow_field_references=True,
            max_in_values=2,
            valid_fields=['email', 'work_email', 'home_email', 'other_email'],
            valid_operators=[Operator.IN],
        )


@mark.unit_testing
def test_url_to_criteria_converter_rejects_value_field_with_ignore_case() -> None:
    """
    Test that a case-insensitive filter requires a literal string rather than a field reference.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^UrlToCriteriaConverter filter <<<filters\[0\]>>>: Operator <<<EQUAL>>> with ignore_case requires a string\.$',  # noqa: E501
    ):
        UrlToCriteriaConverter.convert(
            url='?filters[0][field]=name&filters[0][operator]=EQUAL&filters[0][value_field]=nickname&filters[0][ignore_case]=true',  # noqa: E501
            allow_field_references=True,
            allow_ignore_case=True,
            valid_fields=['name', 'nickname'],
            valid_operators=[Operator.EQUAL],
        )


@mark.unit_testing
def test_url_to_criteria_converter_parses_where_or_with_not() -> None:
    """
    Test that a bracketed where expression builds an OR whose second child is negated.
    """
    criteria = UrlToCriteriaConverter.convert(
        url='?where[or][0][field]=role&where[or][0][operator]=EQUAL&where[or][0][value]=ADMIN&where[or][1][not][field]=status&where[or][1][not][operator]=EQUAL&where[or][1][not][value]=disabled',  # noqa: E501
        valid_fields=['role', 'status'],
        valid_operators=[Operator.EQUAL],
    )
    expected = Criteria(filters=[Filter(field='role', operator=Operator.EQUAL, value='ADMIN')]) | ~Criteria(
        filters=[Filter(field='status', operator=Operator.EQUAL, value='disabled')]
    )

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_where_and_containing_or_generates_parenthesized_sql() -> None:
    """
    Test that an OR nested inside an AND renders as (a OR b) AND c.
    """
    criteria = UrlToCriteriaConverter.convert(
        url='?where[and][0][or][0][field]=role&where[and][0][or][0][operator]=EQUAL&where[and][0][or][0][value]=ADMIN&where[and][0][or][1][field]=role&where[and][0][or][1][operator]=EQUAL&where[and][0][or][1][value]=OWNER&where[and][1][field]=status&where[and][1][operator]=EQUAL&where[and][1][value]=active',  # noqa: E501
        valid_fields=['role', 'status'],
        valid_operators=[Operator.EQUAL],
    )
    query, parameters = CriteriaToPostgresqlConverter.convert(
        criteria=criteria,
        table='user',
        valid_columns=['role', 'status'],
        valid_operators=[Operator.EQUAL],
    )

    assert query == 'SELECT * FROM "user" WHERE (("role" = %(parameter_0)s OR "role" = %(parameter_1)s) AND "status" = %(parameter_2)s);'  # noqa: E501  # fmt: skip
    assert parameters == {'parameter_0': 'ADMIN', 'parameter_1': 'OWNER', 'parameter_2': 'active'}


@mark.unit_testing
def test_url_to_criteria_converter_where_or_containing_and_generates_parenthesized_sql() -> None:
    """
    Test that an AND nested inside an OR renders as a OR (b AND c).
    """
    criteria = UrlToCriteriaConverter.convert(
        url='?where[or][0][field]=role&where[or][0][operator]=EQUAL&where[or][0][value]=ADMIN&where[or][1][and][0][field]=role&where[or][1][and][0][operator]=EQUAL&where[or][1][and][0][value]=OWNER&where[or][1][and][1][field]=status&where[or][1][and][1][operator]=EQUAL&where[or][1][and][1][value]=active',  # noqa: E501
        valid_fields=['role', 'status'],
        valid_operators=[Operator.EQUAL],
    )
    query, parameters = CriteriaToPostgresqlConverter.convert(
        criteria=criteria,
        table='user',
        valid_columns=['role', 'status'],
        valid_operators=[Operator.EQUAL],
    )

    assert query == 'SELECT * FROM "user" WHERE ("role" = %(parameter_0)s OR ("role" = %(parameter_1)s AND "status" = %(parameter_2)s));'  # noqa: E501  # fmt: skip
    assert parameters == {'parameter_0': 'ADMIN', 'parameter_1': 'OWNER', 'parameter_2': 'active'}


@mark.unit_testing
def test_url_to_criteria_converter_where_matches_body_where_with_orders_and_pagination() -> None:
    """
    Test that the same expression through the URL and body converters produces equal criteria.
    """
    url_criteria = UrlToCriteriaConverter.convert(
        url='?where[and][0][field]=role&where[and][0][operator]=EQUAL&where[and][0][value]=ADMIN&where[and][1][field]=status&where[and][1][operator]=EQUAL&where[and][1][value]=active&where[and][2][not][field]=status&where[and][2][not][operator]=EQUAL&where[and][2][not][value]=deleted&orders[0][field]=role&orders[0][direction]=ASC&page_size=10&page_number=2',  # noqa: E501
        valid_fields=['role', 'status'],
        valid_operators=[Operator.EQUAL],
        valid_directions=[Direction.ASC],
    )
    body_criteria = BodyToCriteriaConverter.convert(
        body={
            'where': {
                'and': [
                    {'field': 'role', 'operator': 'EQUAL', 'value': 'ADMIN'},
                    {'field': 'status', 'operator': 'EQUAL', 'value': 'active'},
                    {'not': {'field': 'status', 'operator': 'EQUAL', 'value': 'deleted'}},
                ],
            },
            'orders': [{'field': 'role', 'direction': 'ASC'}],
            'page_size': 10,
            'page_number': 2,
        },
        valid_fields=['role', 'status'],
        valid_operators=[Operator.EQUAL],
        valid_directions=[Direction.ASC],
    )

    assert url_criteria == body_criteria


@mark.unit_testing
def test_url_to_criteria_converter_where_sorts_children_with_gaps_in_numbering() -> None:
    """
    Test that where group children are ordered by index and gaps are allowed.
    """
    criteria = UrlToCriteriaConverter.convert(
        url='?where[or][5][field]=role&where[or][5][operator]=EQUAL&where[or][5][value]=OWNER&where[or][0][field]=role&where[or][0][operator]=EQUAL&where[or][0][value]=ADMIN',  # noqa: E501
        valid_fields=['role'],
        valid_operators=[Operator.EQUAL],
    )
    expected = Criteria(filters=[Filter(field='role', operator=Operator.EQUAL, value='ADMIN')]) | Criteria(
        filters=[Filter(field='role', operator=Operator.EQUAL, value='OWNER')]
    )

    assert criteria == expected


@mark.unit_testing
def test_url_to_criteria_converter_where_leaf_accepts_operator_alias() -> None:
    """
    Test that where leaves resolve built-in operator aliases like flat filters.
    """
    criteria = UrlToCriteriaConverter.convert(
        url='?where[not][field]=age&where[not][operator]=GTE&where[not][value]=18',
        valid_fields=['age'],
        valid_operators=[Operator.GREATER_OR_EQUAL],
    )

    assert criteria == ~Criteria(filters=[Filter(field='age', operator=Operator.GREATER_OR_EQUAL, value=18)])


@mark.unit_testing
def test_url_to_criteria_converter_where_leaf_accepts_value_field() -> None:
    """
    Test that where leaves accept field references when the endpoint opts in.
    """
    criteria = UrlToCriteriaConverter.convert(
        url='?where[not][field]=updated_at&where[not][operator]=GREATER&where[not][value_field]=created_at',
        allow_field_references=True,
        valid_fields=['updated_at', 'created_at'],
        valid_operators=[Operator.GREATER],
    )
    expected = Criteria(
        filters=[Filter(field='updated_at', operator=Operator.GREATER, value=FieldReference(field='created_at'))],
    )

    assert criteria == ~expected


@mark.unit_testing
def test_url_to_criteria_converter_where_leaf_accepts_ignore_case_for_allowlisted_field() -> None:
    """
    Test that where leaves accept ignore_case for a field listed in ignore_case_fields.
    """
    criteria = UrlToCriteriaConverter.convert(
        url='?where[not][field]=name&where[not][operator]=CONTAINS&where[not][value]=AbC&where[not][ignore_case]=true',
        allow_ignore_case=True,
        ignore_case_fields=['name'],
        valid_fields=['name'],
        valid_operators=[Operator.CONTAINS],
    )
    expected = Criteria(filters=[Filter(field='name', operator=Operator.CONTAINS, value='AbC', ignore_case=True)])

    assert criteria == ~expected


@mark.unit_testing
def test_url_to_criteria_converter_where_leaf_rejects_ignore_case_for_unallowlisted_field() -> None:
    """
    Test that the ignore_case field restriction reports the where leaf path.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^UrlToCriteriaConverter filter <<<where\[or\]\[1\]\[not\]>>> field <<<status>>> does not allow ignore_case\.$',  # noqa: E501
    ):
        UrlToCriteriaConverter.convert(
            url='?where[or][0][field]=name&where[or][0][operator]=EQUAL&where[or][0][value]=a&where[or][1][not][field]=status&where[or][1][not][operator]=EQUAL&where[or][1][not][value]=b&where[or][1][not][ignore_case]=true',  # noqa: E501
            allow_ignore_case=True,
            ignore_case_fields=['name'],
            valid_fields=['name', 'status'],
            valid_operators=[Operator.EQUAL],
        )


@mark.unit_testing
def test_url_to_criteria_converter_where_leaf_applies_field_rules() -> None:
    """
    Test that field rules parse where leaf values from the raw query string.
    """
    criteria = UrlToCriteriaConverter.convert(
        url='?where[not][field]=postal_code&where[not][operator]=EQUAL&where[not][value]=00123',
        valid_fields=['postal_code'],
        valid_operators=[Operator.EQUAL],
        field_rules={'postal_code': FilterFieldRule(operators={Operator.EQUAL}, parse_value=str)},
    )

    assert criteria == ~Criteria(filters=[Filter(field='postal_code', operator=Operator.EQUAL, value='00123')])


@mark.unit_testing
def test_url_to_criteria_converter_where_validates_leaf_fields() -> None:
    """
    Test that every where leaf field is validated against valid_fields.
    """
    with assert_raises(
        expected_exception=InvalidColumnError,
        match=r'^Invalid column specified <<<password_hash>>>\. Valid columns are <<<role>>>\.$',
    ):
        UrlToCriteriaConverter.convert(
            url='?where[or][0][field]=role&where[or][0][operator]=EQUAL&where[or][0][value]=ADMIN&where[or][1][field]=password_hash&where[or][1][operator]=EQUAL&where[or][1][value]=x',  # noqa: E501
            valid_fields=['role'],
            valid_operators=[Operator.EQUAL],
        )


@mark.unit_testing
def test_url_to_criteria_converter_rejects_bare_where_parameter() -> None:
    """
    Test that a where parameter without brackets is rejected instead of ignored.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^UrlToCriteriaConverter where parameter <<<where>>> is malformed\.$',
    ):
        UrlToCriteriaConverter.convert(url='?where=role', valid_fields=['role'], valid_operators=[Operator.EQUAL])


@mark.unit_testing
def test_url_to_criteria_converter_rejects_where_parameter_with_empty_brackets() -> None:
    """
    Test that an empty bracket segment in a where parameter is rejected.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^UrlToCriteriaConverter where parameter <<<where\[\]>>> is malformed\.$',
    ):
        UrlToCriteriaConverter.convert(url='?where[]=role', valid_fields=['role'], valid_operators=[Operator.EQUAL])


@mark.unit_testing
def test_url_to_criteria_converter_rejects_filters_and_where_together() -> None:
    """
    Test that a URL cannot combine flat filters with a where expression.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^UrlToCriteriaConverter URL cannot contain both filters and where\.$',
    ):
        UrlToCriteriaConverter.convert(
            url='?filters[0][field]=role&filters[0][operator]=EQUAL&filters[0][value]=ADMIN&where[not][field]=role&where[not][operator]=EQUAL&where[not][value]=OWNER',  # noqa: E501
            valid_fields=['role'],
            valid_operators=[Operator.EQUAL],
        )


@mark.unit_testing
def test_url_to_criteria_converter_rejects_where_group_with_one_child() -> None:
    """
    Test that an or group needs at least two numbered expressions.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^UrlToCriteriaConverter where\[or\] must contain at least two numbered expressions\.$',
    ):
        UrlToCriteriaConverter.convert(
            url='?where[or][0][field]=role&where[or][0][operator]=EQUAL&where[or][0][value]=ADMIN',
            valid_fields=['role'],
            valid_operators=[Operator.EQUAL],
        )


@mark.unit_testing
def test_url_to_criteria_converter_rejects_where_group_with_named_children() -> None:
    """
    Test that an or group must number its expressions.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^UrlToCriteriaConverter where\[or\] must contain at least two numbered expressions\.$',
    ):
        UrlToCriteriaConverter.convert(
            url='?where[or][field]=role&where[or][operator]=EQUAL&where[or][value]=ADMIN',
            valid_fields=['role'],
            valid_operators=[Operator.EQUAL],
        )


@mark.unit_testing
def test_url_to_criteria_converter_rejects_numbered_child_under_not() -> None:
    """
    Test that a not group holds one named expression rather than numbered ones.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^UrlToCriteriaConverter where\[not\] cannot contain numbered keys <<<0>>>; only and and or groups are numbered\.$',  # noqa: E501
    ):
        UrlToCriteriaConverter.convert(
            url='?where[not][0][field]=role&where[not][0][operator]=EQUAL&where[not][0][value]=ADMIN',
            valid_fields=['role'],
            valid_operators=[Operator.EQUAL],
        )


@mark.unit_testing
def test_url_to_criteria_converter_rejects_where_level_mixing_numbered_and_named_keys() -> None:
    """
    Test that one where level cannot mix numbered and named keys.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^UrlToCriteriaConverter where parameter <<<where\[or\]\[field\]>>> mixes numbered and named keys at the same level\.$',  # noqa: E501
    ):
        UrlToCriteriaConverter.convert(
            url='?where[or][0][field]=role&where[or][field]=status',
            valid_fields=['role', 'status'],
            valid_operators=[Operator.EQUAL],
        )


@mark.unit_testing
def test_url_to_criteria_converter_rejects_where_value_followed_by_nested_parameter() -> None:
    """
    Test that a where key cannot be a value and then a nested expression.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^UrlToCriteriaConverter where parameter <<<where\[or\]\[0\]\[field\]>>> conflicts with a nested where parameter\.$',  # noqa: E501
    ):
        UrlToCriteriaConverter.convert(
            url='?where[or]=role&where[or][0][field]=role',
            valid_fields=['role'],
            valid_operators=[Operator.EQUAL],
        )


@mark.unit_testing
def test_url_to_criteria_converter_rejects_where_nested_parameter_followed_by_value() -> None:
    """
    Test that a where key cannot be a nested expression and then a value.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^UrlToCriteriaConverter where parameter <<<where\[or\]>>> conflicts with a nested where parameter\.$',
    ):
        UrlToCriteriaConverter.convert(
            url='?where[or][0][field]=role&where[or]=role',
            valid_fields=['role'],
            valid_operators=[Operator.EQUAL],
        )


@mark.unit_testing
def test_url_to_criteria_converter_rejects_unsupported_where_leaf_key() -> None:
    """
    Test that a misspelled where leaf key is rejected with the original child index.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^UrlToCriteriaConverter filter <<<where\[or\]\[3\]>>> has unsupported keys <<<fieldd>>>\.$',
    ):
        UrlToCriteriaConverter.convert(
            url='?where[or][0][field]=role&where[or][0][operator]=EQUAL&where[or][0][value]=ADMIN&where[or][3][fieldd]=role&where[or][3][operator]=EQUAL&where[or][3][value]=OWNER',  # noqa: E501
            valid_fields=['role'],
            valid_operators=[Operator.EQUAL],
        )


@mark.unit_testing
def test_url_to_criteria_converter_rejects_nested_value_in_where_leaf_key() -> None:
    """
    Test that a where leaf key must hold a single value rather than a nested parameter.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^UrlToCriteriaConverter filter <<<where>>> key <<<field>>> must be a single value\.$',
    ):
        UrlToCriteriaConverter.convert(
            url='?where[field][name]=role&where[operator]=EQUAL&where[value]=ADMIN',
            valid_fields=['role'],
            valid_operators=[Operator.EQUAL],
        )


@mark.unit_testing
def test_url_to_criteria_converter_where_error_keeps_original_child_index() -> None:
    """
    Test that where leaf errors report the index written in the URL, not the sorted position.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^UrlToCriteriaConverter filter <<<where\[or\]\[5\]>>> has unsupported operator <<<BAD>>>\.$',
    ):
        UrlToCriteriaConverter.convert(
            url='?where[or][0][field]=role&where[or][0][operator]=EQUAL&where[or][0][value]=ADMIN&where[or][5][field]=role&where[or][5][operator]=BAD&where[or][5][value]=OWNER',  # noqa: E501
            valid_fields=['role'],
            valid_operators=[Operator.EQUAL],
        )


@mark.unit_testing
def test_url_to_criteria_converter_rejects_where_index_above_max_filters() -> None:
    """
    Test that a where index is limited by max_filters.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^UrlToCriteriaConverter where index <<<where\[or\]\[2\]\[field\]>>> exceeds maximum limit of <<<2>>>\.$',  # noqa: E501
    ):
        UrlToCriteriaConverter.convert(
            url='?where[or][0][field]=role&where[or][2][field]=role',
            max_filters=2,
            valid_fields=['role'],
            valid_operators=[Operator.EQUAL],
        )


@mark.unit_testing
def test_url_to_criteria_converter_rejects_where_leaves_above_max_filters() -> None:
    """
    Test that max_filters counts every where leaf across the expression.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^UrlToCriteriaConverter filters exceeds maximum limit of <<<2>>>\.$',
    ):
        UrlToCriteriaConverter.convert(
            url='?where[or][0][field]=role&where[or][0][operator]=EQUAL&where[or][0][value]=ADMIN&where[or][1][and][0][field]=role&where[or][1][and][0][operator]=EQUAL&where[or][1][and][0][value]=OWNER&where[or][1][and][1][field]=role&where[or][1][and][1][operator]=EQUAL&where[or][1][and][1][value]=GUEST',  # noqa: E501
            max_filters=2,
            valid_fields=['role'],
            valid_operators=[Operator.EQUAL],
        )


@mark.unit_testing
def test_url_to_criteria_converter_accepts_where_at_max_criteria_depth() -> None:
    """
    Test that a where expression exactly at max_criteria_depth is accepted.
    """
    criteria = UrlToCriteriaConverter.convert(
        url='?where[not][not][field]=role&where[not][not][operator]=EQUAL&where[not][not][value]=ADMIN',
        max_criteria_depth=2,
        valid_fields=['role'],
        valid_operators=[Operator.EQUAL],
    )

    assert criteria == ~~Criteria(filters=[Filter(field='role', operator=Operator.EQUAL, value='ADMIN')])


@mark.unit_testing
def test_url_to_criteria_converter_rejects_where_above_max_criteria_depth() -> None:
    """
    Test that a where expression deeper than max_criteria_depth is rejected.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^UrlToCriteriaConverter where exceeds maximum criteria depth of <<<2>>>\.$',
    ):
        UrlToCriteriaConverter.convert(
            url='?where[not][not][not][field]=role&where[not][not][not][operator]=EQUAL&where[not][not][not][value]=ADMIN',  # noqa: E501
            max_criteria_depth=2,
            valid_fields=['role'],
            valid_operators=[Operator.EQUAL],
        )


@mark.unit_testing
def test_url_to_criteria_converter_rejects_where_with_too_many_segments_before_parsing() -> None:
    """
    Test that a where parameter with more segments than any allowed depth is rejected while decoding.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^UrlToCriteriaConverter where exceeds maximum criteria depth of <<<1>>>\.$',
    ):
        UrlToCriteriaConverter.convert(
            url='?where[not][not][not][not][field]=role',
            max_criteria_depth=1,
            valid_fields=['role'],
            valid_operators=[Operator.EQUAL],
        )


@mark.unit_testing
def test_url_to_criteria_converter_rejects_where_at_max_depth_with_pagination() -> None:
    """
    Test that attaching pagination to a where expression counts toward max_criteria_depth.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^UrlToCriteriaConverter where exceeds maximum criteria depth of <<<1>>>\.$',
    ):
        UrlToCriteriaConverter.convert(
            url='?where[not][field]=role&where[not][operator]=EQUAL&where[not][value]=ADMIN&page_size=10',
            max_criteria_depth=1,
            valid_fields=['role'],
            valid_operators=[Operator.EQUAL],
        )


@mark.unit_testing
def test_url_to_criteria_converter_rejects_where_group_mixed_with_leaf_keys() -> None:
    """
    Test that a where node cannot be a group and a filter at the same time.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^UrlToCriteriaConverter where groups must contain exactly one group key\.$',
    ):
        UrlToCriteriaConverter.convert(
            url='?where[field]=role&where[not][field]=role&where[not][operator]=EQUAL&where[not][value]=ADMIN',
            valid_fields=['role'],
            valid_operators=[Operator.EQUAL],
        )


@mark.unit_testing
def test_url_to_criteria_converter_rejects_where_child_without_keys() -> None:
    """
    Test that each numbered where child must be an expression rather than a single value.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^UrlToCriteriaConverter where\[or\]\[0\] must be a mapping\. Got <<<str>>> type\.$',
    ):
        UrlToCriteriaConverter.convert(
            url='?where[or][0]=role&where[or][1]=status',
            valid_fields=['role'],
            valid_operators=[Operator.EQUAL],
        )


@mark.unit_testing
def test_url_to_criteria_converter_ignores_unrelated_parameters() -> None:
    """
    Test that parameters outside filters, orders, where, and pagination are still ignored.
    """
    criteria = UrlToCriteriaConverter.convert(
        url='?filters0][operator]=EQUAL&orders][0][field]=name&random=ignored&filters[0][field]=name&filters[0][operator]=EQUAL&filters[0][value]=Doe',  # noqa: E501
        valid_fields=['name'],
        valid_operators=[Operator.EQUAL],
    )

    assert criteria.filters == [Filter(field='name', operator=Operator.EQUAL, value='Doe')]


@mark.unit_testing
def test_url_to_criteria_converter_rejects_malformed_order_parameter() -> None:
    """
    Test that an orders parameter with malformed brackets is rejected instead of ignored.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^UrlToCriteriaConverter order parameter <<<orders\[0\]>>> is malformed\.$',
    ):
        UrlToCriteriaConverter.convert(url='?orders[0]=name', valid_fields=['name'], valid_directions=[Direction.ASC])


@mark.unit_testing
def test_url_to_criteria_converter_rejects_unsupported_filter_key() -> None:
    """
    Test that an unknown key in a flat filter is rejected.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^UrlToCriteriaConverter filter <<<filters\[0\]>>> has unsupported keys <<<foo>>>\.$',
    ):
        UrlToCriteriaConverter.convert(
            url='?filters[0][field]=name&filters[0][operator]=EQUAL&filters[0][value]=Doe&filters[0][foo]=x',
            valid_fields=['name'],
            valid_operators=[Operator.EQUAL],
        )


@mark.unit_testing
def test_url_to_criteria_converter_rejects_unsupported_order_key() -> None:
    """
    Test that an unknown key in an order is rejected.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^UrlToCriteriaConverter order <<<orders\[0\]>>> has unsupported keys <<<nulls>>>\.$',
    ):
        UrlToCriteriaConverter.convert(
            url='?orders[0][field]=name&orders[0][direction]=ASC&orders[0][nulls]=last',
            valid_fields=['name'],
            valid_directions=[Direction.ASC],
        )


@mark.unit_testing
def test_url_to_criteria_converter_mixes_value_and_value_field_in_between() -> None:
    """
    Test that numbered positions combine a literal lower bound with a referenced upper bound.
    """
    criteria = UrlToCriteriaConverter.convert(
        url='?filters[0][field]=price&filters[0][operator]=BETWEEN&filters[0][value][0]=5&filters[0][value_field][1]=max_price',  # noqa: E501
        allow_field_references=True,
        valid_fields=['price', 'max_price'],
        valid_operators=[Operator.BETWEEN],
    )

    assert criteria.filters == [
        Filter(field='price', operator=Operator.BETWEEN, value=[5, FieldReference(field='max_price')]),
    ]


@mark.unit_testing
def test_url_to_criteria_converter_mixed_between_generates_parameter_and_column_sql() -> None:
    """
    Test that a mixed range binds the literal bound and renders the referenced bound as a column.
    """
    criteria = UrlToCriteriaConverter.convert(
        url='?filters[0][field]=price&filters[0][operator]=BETWEEN&filters[0][value][0]=5&filters[0][value_field][1]=max_price',  # noqa: E501
        allow_field_references=True,
        valid_fields=['price', 'max_price'],
        valid_operators=[Operator.BETWEEN],
    )
    query, parameters = CriteriaToPostgresqlConverter.convert(
        criteria=criteria,
        table='product',
        valid_columns=['price', 'max_price'],
        valid_operators=[Operator.BETWEEN],
    )

    assert query == 'SELECT * FROM "product" WHERE "price" BETWEEN %(parameter_0)s AND "max_price";'
    assert parameters == {'parameter_0': 5}


@mark.unit_testing
def test_url_to_criteria_converter_mixes_value_and_value_field_in_membership_list() -> None:
    """
    Test that numbered positions keep literal and referenced list items in position order.
    """
    criteria = UrlToCriteriaConverter.convert(
        url='?filters[0][field]=email&filters[0][operator]=IN&filters[0][value][0]=a@example.com&filters[0][value_field][1]=alt_email&filters[0][value][2]=c@example.com',  # noqa: E501
        allow_field_references=True,
        valid_fields=['email', 'alt_email'],
        valid_operators=[Operator.IN],
    )

    assert criteria.filters == [
        Filter(
            field='email',
            operator=Operator.IN,
            value=['a@example.com', FieldReference(field='alt_email'), 'c@example.com'],
        ),
    ]


@mark.unit_testing
def test_url_to_criteria_converter_mixes_value_and_value_field_in_where_leaf() -> None:
    """
    Test that numbered positions also work inside a where leaf.
    """
    criteria = UrlToCriteriaConverter.convert(
        url='?where[not][field]=price&where[not][operator]=BETWEEN&where[not][value_field][0]=min_price&where[not][value][1]=100',  # noqa: E501
        allow_field_references=True,
        valid_fields=['price', 'min_price'],
        valid_operators=[Operator.BETWEEN],
    )
    expected = Criteria(
        filters=[Filter(field='price', operator=Operator.BETWEEN, value=[FieldReference(field='min_price'), 100])],
    )

    assert criteria == ~expected


@mark.unit_testing
def test_url_to_criteria_converter_accepts_numbered_literal_positions() -> None:
    """
    Test that numbered positions without references are equivalent to a comma-separated value.
    """
    criteria = UrlToCriteriaConverter.convert(
        url='?filters[0][field]=price&filters[0][operator]=BETWEEN&filters[0][value][1]=10&filters[0][value][0]=5',
        valid_fields=['price'],
        valid_operators=[Operator.BETWEEN],
    )

    assert criteria.filters == [Filter(field='price', operator=Operator.BETWEEN, value=[5, 10])]


@mark.unit_testing
def test_url_to_criteria_converter_keeps_numbered_literals_as_text_with_ignore_case() -> None:
    """
    Test that case-insensitive numbered list items keep numeric-looking text as strings.
    """
    criteria = UrlToCriteriaConverter.convert(
        url='?filters[0][field]=code&filters[0][operator]=IN&filters[0][value][0]=AbC&filters[0][value][1]=007&filters[0][ignore_case]=true',  # noqa: E501
        allow_ignore_case=True,
        valid_fields=['code'],
        valid_operators=[Operator.IN],
    )

    assert criteria.filters == [Filter(field='code', operator=Operator.IN, value=['AbC', '007'], ignore_case=True)]


@mark.unit_testing
def test_url_to_criteria_converter_rejects_numbered_positions_for_scalar_operator() -> None:
    """
    Test that numbered positions require a range or list operator.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^UrlToCriteriaConverter filter <<<filters\[0\]>>> numbered value positions require a range or list operator\.$',  # noqa: E501
    ):
        UrlToCriteriaConverter.convert(
            url='?filters[0][field]=price&filters[0][operator]=EQUAL&filters[0][value][0]=5',
            valid_fields=['price'],
            valid_operators=[Operator.EQUAL],
        )


@mark.unit_testing
def test_url_to_criteria_converter_rejects_position_set_in_value_and_value_field() -> None:
    """
    Test that one position cannot be both a literal and a reference.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^UrlToCriteriaConverter filter <<<filters\[0\]>>> position <<<0>>> is set in both value and value_field\.$',  # noqa: E501
    ):
        UrlToCriteriaConverter.convert(
            url='?filters[0][field]=price&filters[0][operator]=BETWEEN&filters[0][value][0]=5&filters[0][value_field][0]=max_price&filters[0][value][1]=10',  # noqa: E501
            allow_field_references=True,
            valid_fields=['price', 'max_price'],
            valid_operators=[Operator.BETWEEN],
        )


@mark.unit_testing
def test_url_to_criteria_converter_rejects_numbered_positions_with_gaps() -> None:
    """
    Test that numbered positions must run from 0 without gaps.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^UrlToCriteriaConverter filter <<<filters\[0\]>>> value positions must be numbered from 0 without gaps\.$',  # noqa: E501
    ):
        UrlToCriteriaConverter.convert(
            url='?filters[0][field]=price&filters[0][operator]=BETWEEN&filters[0][value][0]=5&filters[0][value_field][2]=max_price',  # noqa: E501
            allow_field_references=True,
            valid_fields=['price', 'max_price'],
            valid_operators=[Operator.BETWEEN],
        )


@mark.unit_testing
def test_url_to_criteria_converter_rejects_comma_value_followed_by_numbered_value() -> None:
    """
    Test that a comma-separated value cannot be followed by numbered positions of the same key.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^UrlToCriteriaConverter filter <<<filters\[0\]>>> cannot mix numbered value positions with comma-separated values\.$',  # noqa: E501
    ):
        UrlToCriteriaConverter.convert(
            url='?filters[0][field]=price&filters[0][operator]=BETWEEN&filters[0][value]=5,10&filters[0][value][0]=5',
            valid_fields=['price'],
            valid_operators=[Operator.BETWEEN],
        )


@mark.unit_testing
def test_url_to_criteria_converter_rejects_numbered_value_followed_by_comma_value() -> None:
    """
    Test that numbered positions cannot be followed by a comma-separated value of the same key.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^UrlToCriteriaConverter filter <<<filters\[0\]>>> cannot mix numbered value positions with comma-separated values\.$',  # noqa: E501
    ):
        UrlToCriteriaConverter.convert(
            url='?filters[0][field]=price&filters[0][operator]=BETWEEN&filters[0][value][0]=5&filters[0][value]=5,10',
            valid_fields=['price'],
            valid_operators=[Operator.BETWEEN],
        )


@mark.unit_testing
def test_url_to_criteria_converter_rejects_numbered_value_with_comma_value_field() -> None:
    """
    Test that numbered value positions cannot be combined with a comma-separated value_field.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^UrlToCriteriaConverter filter <<<filters\[0\]>>> cannot mix numbered value positions with comma-separated values\.$',  # noqa: E501
    ):
        UrlToCriteriaConverter.convert(
            url='?filters[0][field]=price&filters[0][operator]=BETWEEN&filters[0][value][0]=5&filters[0][value_field]=max_price',  # noqa: E501
            allow_field_references=True,
            valid_fields=['price', 'max_price'],
            valid_operators=[Operator.BETWEEN],
        )


@mark.unit_testing
def test_url_to_criteria_converter_rejects_numbered_position_on_non_value_key() -> None:
    """
    Test that only value and value_field accept numbered positions.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^UrlToCriteriaConverter filter parameter <<<filters\[0\]\[field\]\[0\]>>> is malformed\.$',
    ):
        UrlToCriteriaConverter.convert(url='?filters[0][field][0]=price', valid_fields=['price'])


@mark.unit_testing
def test_url_to_criteria_converter_rejects_non_numeric_value_position() -> None:
    """
    Test that a value position must be a non-negative integer.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^UrlToCriteriaConverter filter parameter <<<filters\[0\]\[value\]\[x\]>>> is malformed\.$',
    ):
        UrlToCriteriaConverter.convert(
            url='?filters[0][field]=price&filters[0][operator]=BETWEEN&filters[0][value][x]=5',
            valid_fields=['price'],
            valid_operators=[Operator.BETWEEN],
        )


@mark.unit_testing
def test_url_to_criteria_converter_rejects_value_position_above_max_in_values() -> None:
    """
    Test that a numbered value position is limited by max_in_values.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^UrlToCriteriaConverter value position <<<filters\[0\]\[value\]\[5\]>>> exceeds maximum limit of <<<5>>>\.$',  # noqa: E501
    ):
        UrlToCriteriaConverter.convert(
            url='?filters[0][field]=price&filters[0][operator]=IN&filters[0][value][5]=5',
            max_in_values=5,
            valid_fields=['price'],
            valid_operators=[Operator.IN],
        )


@mark.unit_testing
def test_url_to_criteria_converter_rejects_mixed_between_with_three_positions() -> None:
    """
    Test that a mixed range still requires exactly two operands.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^UrlToCriteriaConverter filter <<<filters\[0\]>>>: Operator <<<BETWEEN>>> requires exactly two operands\.$',  # noqa: E501
    ):
        UrlToCriteriaConverter.convert(
            url='?filters[0][field]=price&filters[0][operator]=BETWEEN&filters[0][value][0]=5&filters[0][value_field][1]=max_price&filters[0][value_field][2]=min_price',  # noqa: E501
            allow_field_references=True,
            valid_fields=['price', 'max_price', 'min_price'],
            valid_operators=[Operator.BETWEEN],
        )


@mark.unit_testing
def test_url_to_criteria_converter_rejects_named_value_positions_in_where_leaf() -> None:
    """
    Test that a where leaf value must be a single value or numbered positions.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^UrlToCriteriaConverter filter <<<where\[not\]>>> key <<<value>>> must be a single value or numbered positions\.$',  # noqa: E501
    ):
        UrlToCriteriaConverter.convert(
            url='?where[not][field]=price&where[not][operator]=IN&where[not][value][a]=5',
            valid_fields=['price'],
            valid_operators=[Operator.IN],
        )


@mark.unit_testing
def test_url_to_criteria_converter_accepts_numbered_positions_in_where_leaf_at_max_criteria_depth() -> None:
    """
    Test that numbered value positions in a where leaf at max_criteria_depth fit within the decoder segment limit.
    """
    criteria = UrlToCriteriaConverter.convert(
        url='?where[or][0][field]=price&where[or][0][operator]=IN&where[or][0][value][0]=1&where[or][0][value][1]=2&where[or][1][field]=price&where[or][1][operator]=EQUAL&where[or][1][value]=3',  # noqa: E501
        max_criteria_depth=1,
        valid_fields=['price'],
        valid_operators=[Operator.IN, Operator.EQUAL],
    )
    expected = Criteria(filters=[Filter(field='price', operator=Operator.IN, value=[1, 2])]) | Criteria(
        filters=[Filter(field='price', operator=Operator.EQUAL, value=3)]
    )

    assert criteria == expected
