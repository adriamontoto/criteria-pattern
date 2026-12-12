"""
Test SimpleUrlToCriteriaConverter class.
"""

from uuid import UUID

from pytest import mark, raises as assert_raises
from value_object_pattern import process, validation
from value_object_pattern.usables import StringValueObject

from criteria_pattern import Criteria, Direction, FieldReference, Filter, Operator, Order
from criteria_pattern.converters import CriteriaToPostgresqlConverter, FilterFieldRule, SimpleUrlToCriteriaConverter
from criteria_pattern.errors import (
    IntegrityError,
    InvalidColumnError,
    InvalidDirectionError,
    InvalidOperatorError,
    PaginationBoundsError,
)


@mark.unit_testing
def test_simple_url_to_criteria_converter_with_empty_url() -> None:
    """
    Test SimpleUrlToCriteriaConverter class with an empty URL.
    """
    url = 'https://api.example.com/users'
    criteria = SimpleUrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
    )

    expected = Criteria(filters=None, orders=None, page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_simple_url_to_criteria_converter_with_bare_query_string() -> None:
    """
    Test SimpleUrlToCriteriaConverter class with a bare query string.
    """
    url = 'name=Doe&age_ge=4'
    criteria = SimpleUrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
    )

    expected = Criteria(
        filters=[
            Filter(field='name', operator=Operator.EQUAL, value='Doe'),
            Filter(field='age', operator=Operator.GREATER_OR_EQUAL, value=4),
        ],
        orders=None,
        page_size=None,
        page_number=None,
    )

    assert criteria == expected


@mark.unit_testing
def test_simple_url_to_criteria_converter_with_explicit_equal_filter() -> None:
    """
    Test SimpleUrlToCriteriaConverter class with an explicit EQUAL filter.
    """
    url = 'https://api.example.com/users?name_eq=Doe'
    criteria = SimpleUrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
    )

    expected = Criteria(
        filters=[Filter(field='name', operator=Operator.EQUAL, value='Doe')],
        orders=None,
        page_size=None,
        page_number=None,
    )

    assert criteria == expected


@mark.unit_testing
def test_simple_url_to_criteria_converter_with_comparison_filters() -> None:
    """
    Test SimpleUrlToCriteriaConverter class with comparison filters.
    """
    url = 'https://api.example.com/products?price_gt=10&price_ge=11&price_gte=12&price_lt=100&price_le=99&price_lte=98'
    criteria = SimpleUrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
    )

    expected = Criteria(
        filters=[
            Filter(field='price', operator=Operator.GREATER, value=10),
            Filter(field='price', operator=Operator.GREATER_OR_EQUAL, value=11),
            Filter(field='price', operator=Operator.GREATER_OR_EQUAL, value=12),
            Filter(field='price', operator=Operator.LESS, value=100),
            Filter(field='price', operator=Operator.LESS_OR_EQUAL, value=99),
            Filter(field='price', operator=Operator.LESS_OR_EQUAL, value=98),
        ],
        orders=None,
        page_size=None,
        page_number=None,
    )

    assert criteria == expected


@mark.unit_testing
def test_simple_url_to_criteria_converter_with_string_and_negation_filters() -> None:
    """
    Test SimpleUrlToCriteriaConverter class with string and negation filters.
    """
    url = (
        'https://api.example.com/users?'
        'name_ne=John&email_like=%40gmail.com&email_not_like=%40test.com&'
        'email_contains=gmail.com&email_not_contains=test.com&'
        'name_starts_with=Ad&name_not_starts_with=Jo&'
        'name_ends_with=Peris&name_not_ends_with=Doe'
    )
    criteria = SimpleUrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
    )

    expected = Criteria(
        filters=[
            Filter(field='name', operator=Operator.NOT_EQUAL, value='John'),
            Filter(field='email', operator=Operator.LIKE, value='@gmail.com'),
            Filter(field='email', operator=Operator.NOT_LIKE, value='@test.com'),
            Filter(field='email', operator=Operator.CONTAINS, value='gmail.com'),
            Filter(field='email', operator=Operator.NOT_CONTAINS, value='test.com'),
            Filter(field='name', operator=Operator.STARTS_WITH, value='Ad'),
            Filter(field='name', operator=Operator.NOT_STARTS_WITH, value='Jo'),
            Filter(field='name', operator=Operator.ENDS_WITH, value='Peris'),
            Filter(field='name', operator=Operator.NOT_ENDS_WITH, value='Doe'),
        ],
        orders=None,
        page_size=None,
        page_number=None,
    )

    assert criteria == expected


@mark.unit_testing
def test_simple_url_to_criteria_converter_with_in_filters() -> None:
    """
    Test SimpleUrlToCriteriaConverter class with IN and NOT IN filters.
    """
    url = (
        'https://api.example.com/users?'
        'status_in=ACTIVE,PENDING,BLOCKED&category_not_in=deprecated&category_not_in=archived'
    )
    criteria = SimpleUrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
    )

    expected = Criteria(
        filters=[
            Filter(field='status', operator=Operator.IN, value=['ACTIVE', 'PENDING', 'BLOCKED']),
            Filter(field='category', operator=Operator.NOT_IN, value=['deprecated', 'archived']),
        ],
        orders=None,
        page_size=None,
        page_number=None,
    )

    assert criteria == expected


@mark.unit_testing
def test_simple_url_to_criteria_converter_with_between_filters() -> None:
    """
    Test SimpleUrlToCriteriaConverter class with BETWEEN and NOT BETWEEN filters.
    """
    url = 'https://api.example.com/products?price_between=10,100&age_not_between=18&age_not_between=30'
    criteria = SimpleUrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
    )

    expected = Criteria(
        filters=[
            Filter(field='price', operator=Operator.BETWEEN, value=[10, 100]),
            Filter(field='age', operator=Operator.NOT_BETWEEN, value=[18, 30]),
        ],
        orders=None,
        page_size=None,
        page_number=None,
    )

    assert criteria == expected


@mark.unit_testing
def test_simple_url_to_criteria_converter_with_null_filters() -> None:
    """
    Test SimpleUrlToCriteriaConverter class with IS NULL and IS NOT NULL filters.
    """
    url = 'https://api.example.com/users?deleted_datetime_is_null=true&archived_datetime_is_not_null=false'
    criteria = SimpleUrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
    )

    expected = Criteria(
        filters=[
            Filter(field='deleted_datetime', operator=Operator.IS_NULL, value=None),
            Filter(field='archived_datetime', operator=Operator.IS_NOT_NULL, value=None),
        ],
        orders=None,
        page_size=None,
        page_number=None,
    )

    assert criteria == expected


@mark.unit_testing
def test_simple_url_to_criteria_converter_with_filters_and_pagination() -> None:
    """
    Test SimpleUrlToCriteriaConverter class with filters and pagination.
    """
    url = 'https://api.example.com/users?name=Doe&page_size=20&page_number=3'
    criteria = SimpleUrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
    )

    expected = Criteria(
        filters=[Filter(field='name', operator=Operator.EQUAL, value='Doe')],
        orders=None,
        page_size=20,
        page_number=3,
    )

    assert criteria == expected


@mark.unit_testing
def test_simple_url_to_criteria_converter_with_page_size_only() -> None:
    """
    Test SimpleUrlToCriteriaConverter class with only page_size.
    """
    url = 'https://api.example.com/users?page_size=10'
    criteria = SimpleUrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
    )

    expected = Criteria(filters=None, orders=None, page_size=10, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_simple_url_to_criteria_converter_with_fields_mapping() -> None:
    """
    Test SimpleUrlToCriteriaConverter class with fields mapping.
    """
    url = 'https://api.example.com/users?full_name=Doe'
    criteria = SimpleUrlToCriteriaConverter.convert(
        url=url,
        fields_mapping={'full_name': 'name'},
        check_field_injection=True,
        valid_fields=['id', 'name', 'email'],
        check_operator_injection=False,
    )

    expected = Criteria(
        filters=[Filter(field='name', operator=Operator.EQUAL, value='Doe')],
        orders=None,
        page_size=None,
        page_number=None,
    )

    assert criteria == expected


@mark.unit_testing
def test_simple_url_to_criteria_converter_with_invalid_field() -> None:
    """
    Test SimpleUrlToCriteriaConverter class with an invalid field.
    """
    url = 'https://api.example.com/users?invalid_field=Doe'

    with assert_raises(
        expected_exception=InvalidColumnError,
        match='Invalid column specified <<<invalid_field>>>. Valid columns are <<<id, name, email>>>.',
    ):
        SimpleUrlToCriteriaConverter.convert(
            url=url,
            check_field_injection=True,
            valid_fields=['id', 'name', 'email'],
            check_operator_injection=False,
        )


@mark.unit_testing
def test_simple_url_to_criteria_converter_with_invalid_operator() -> None:
    """
    Test SimpleUrlToCriteriaConverter class with an invalid operator.
    """
    url = 'https://api.example.com/users?name=Doe'

    with assert_raises(
        expected_exception=InvalidOperatorError,
        match='Invalid operator specified <<<EQUAL>>>. Valid operators are <<<GREATER>>>.',
    ):
        SimpleUrlToCriteriaConverter.convert(
            url=url,
            check_operator_injection=True,
            valid_operators=[Operator.GREATER],
            check_field_injection=False,
        )


@mark.unit_testing
def test_simple_url_to_criteria_converter_with_valid_operator() -> None:
    """
    Test SimpleUrlToCriteriaConverter class with a valid operator.
    """
    url = 'https://api.example.com/users?age_gt=18'
    criteria = SimpleUrlToCriteriaConverter.convert(
        url=url,
        check_operator_injection=True,
        valid_operators=[Operator.GREATER],
        check_field_injection=False,
    )

    expected = Criteria(
        filters=[Filter(field='age', operator=Operator.GREATER, value=18)],
        orders=None,
        page_size=None,
        page_number=None,
    )

    assert criteria == expected


@mark.unit_testing
def test_simple_url_to_criteria_converter_with_page_size_bounds_exceeded() -> None:
    """
    Test SimpleUrlToCriteriaConverter class with page_size bounds exceeded.
    """
    url = 'https://api.example.com/users?page_size=50000&page_number=1'

    with assert_raises(
        expected_exception=PaginationBoundsError,
        match='Pagination <<<page_size>>> <<<50000>>> exceeds maximum allowed value <<<10000>>>.',
    ):
        SimpleUrlToCriteriaConverter.convert(
            url=url,
            check_pagination_bounds=True,
            max_page_size=10000,
            check_field_injection=False,
            check_operator_injection=False,
        )


@mark.unit_testing
def test_simple_url_to_criteria_converter_with_valid_pagination_bounds() -> None:
    """
    Test SimpleUrlToCriteriaConverter class with valid pagination bounds.
    """
    url = 'https://api.example.com/users?page_size=50&page_number=2'
    criteria = SimpleUrlToCriteriaConverter.convert(
        url=url,
        check_pagination_bounds=True,
        max_page_size=100,
        max_page_number=10,
        check_field_injection=False,
        check_operator_injection=False,
    )

    expected = Criteria(filters=None, orders=None, page_size=50, page_number=2)

    assert criteria == expected


@mark.unit_testing
def test_simple_url_to_criteria_converter_with_page_number_bounds_exceeded() -> None:
    """
    Test SimpleUrlToCriteriaConverter class with page_number bounds exceeded.
    """
    url = 'https://api.example.com/users?page_size=10&page_number=2000000'

    with assert_raises(
        expected_exception=PaginationBoundsError,
        match='Pagination <<<page_number>>> <<<2000000>>> exceeds maximum allowed value <<<1000000>>>.',
    ):
        SimpleUrlToCriteriaConverter.convert(
            url=url,
            check_pagination_bounds=True,
            max_page_number=1000000,
            check_field_injection=False,
            check_operator_injection=False,
        )


@mark.unit_testing
def test_simple_url_to_criteria_converter_with_page_number_without_page_size() -> None:
    """
    Test SimpleUrlToCriteriaConverter class with page_number but no page_size.
    """
    url = 'https://api.example.com/users?page_number=2'

    with assert_raises(
        expected_exception=IntegrityError,
        match='Criteria page_number <<<2>>> cannot be provided without page_size.',
    ):
        SimpleUrlToCriteriaConverter.convert(url=url, check_field_injection=False, check_operator_injection=False)


@mark.unit_testing
def test_simple_url_to_criteria_converter_with_non_numeric_page_number() -> None:
    """
    Test SimpleUrlToCriteriaConverter class with a non numeric page_number.
    """
    url = 'https://api.example.com/users?page_size=10&page_number=two'

    with assert_raises(
        expected_exception=IntegrityError,
        match='Criteria page_number <<<two>>> must be an integer.',
    ):
        SimpleUrlToCriteriaConverter.convert(url=url, check_field_injection=False, check_operator_injection=False)


@mark.unit_testing
def test_simple_url_to_criteria_converter_with_non_numeric_page_size() -> None:
    """
    Test SimpleUrlToCriteriaConverter class with a non numeric page_size.
    """
    url = 'https://api.example.com/users?page_size=big'

    with assert_raises(
        expected_exception=IntegrityError,
        match='Criteria page_size <<<big>>> must be an integer.',
    ):
        SimpleUrlToCriteriaConverter.convert(url=url, check_field_injection=False, check_operator_injection=False)


@mark.unit_testing
def test_simple_url_to_criteria_converter_with_boolean_null_and_empty_values() -> None:
    """
    Test SimpleUrlToCriteriaConverter class with boolean, null and empty string values.
    """
    url = 'https://api.example.com/users?active=true&verified=false&middle_name=null&suffix='
    criteria = SimpleUrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
    )

    expected = Criteria(
        filters=[
            Filter(field='active', operator=Operator.EQUAL, value=True),
            Filter(field='verified', operator=Operator.EQUAL, value=False),
            Filter(field='middle_name', operator=Operator.EQUAL, value=None),
            Filter(field='suffix', operator=Operator.EQUAL, value=''),
        ],
        orders=None,
        page_size=None,
        page_number=None,
    )

    assert criteria == expected


@mark.unit_testing
def test_simple_url_to_criteria_converter_with_custom_suffix_mapping() -> None:
    """
    Test SimpleUrlToCriteriaConverter class with custom suffix mapping.
    """
    url = 'https://api.example.com/users?created_datetime_after=2026-05-18'
    criteria = SimpleUrlToCriteriaConverter.convert(
        url=url,
        suffix_operator_mapping={'_After ': Operator.GREATER},
        check_field_injection=False,
        check_operator_injection=False,
    )

    expected = Criteria(
        filters=[Filter(field='created_datetime', operator=Operator.GREATER, value='2026-05-18')],
        orders=None,
        page_size=None,
        page_number=None,
    )

    assert criteria == expected


@mark.unit_testing
def test_simple_url_to_criteria_converter_with_custom_suffix_override() -> None:
    """
    Test SimpleUrlToCriteriaConverter class with custom suffix mapping override.
    """
    url = 'https://api.example.com/users?name_eq=Doe'
    criteria = SimpleUrlToCriteriaConverter.convert(
        url=url,
        suffix_operator_mapping={'eq': Operator.CONTAINS},
        check_field_injection=False,
        check_operator_injection=False,
    )

    expected = Criteria(
        filters=[Filter(field='name', operator=Operator.CONTAINS, value='Doe')],
        orders=None,
        page_size=None,
        page_number=None,
    )

    assert criteria == expected


@mark.unit_testing
def test_simple_url_to_criteria_converter_with_unknown_suffix_like_field() -> None:
    """
    Test SimpleUrlToCriteriaConverter class with an unknown suffix-like field.
    """
    url = 'https://api.example.com/users?name_unknown=Doe'
    criteria = SimpleUrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
    )

    expected = Criteria(
        filters=[Filter(field='name_unknown', operator=Operator.EQUAL, value='Doe')],
        orders=None,
        page_size=None,
        page_number=None,
    )

    assert criteria == expected


@mark.unit_testing
def test_simple_url_to_criteria_converter_keeps_plus_signs_after_url_decoding() -> None:
    """
    Test SimpleUrlToCriteriaConverter class without double-decoding plus signs.
    """
    url = 'https://api.example.com/users?phone=%2B1-555-123-4567&name=John+Doe'
    criteria = SimpleUrlToCriteriaConverter.convert(
        url=url,
        check_field_injection=False,
        check_operator_injection=False,
    )

    expected = Criteria(
        filters=[
            Filter(field='phone', operator=Operator.EQUAL, value='+1-555-123-4567'),
            Filter(field='name', operator=Operator.EQUAL, value='John Doe'),
        ],
        orders=None,
        page_size=None,
        page_number=None,
    )

    assert criteria == expected


@mark.unit_testing
def test_simple_url_to_criteria_converter_with_invalid_between_values() -> None:
    """
    Test SimpleUrlToCriteriaConverter class with invalid BETWEEN values.
    """
    url = 'https://api.example.com/products?price_between=10'

    with assert_raises(
        expected_exception=IntegrityError,
        match='SimpleUrlToCriteriaConverter filter <<<price_between>>> has invalid value <<<10>>> for operator <<<BETWEEN>>>.',  # noqa: E501
    ):
        SimpleUrlToCriteriaConverter.convert(url=url, check_field_injection=False, check_operator_injection=False)


@mark.unit_testing
def test_simple_url_to_criteria_converter_with_empty_in_values() -> None:
    """
    Test SimpleUrlToCriteriaConverter class with empty IN values.
    """
    url = 'https://api.example.com/users?status_in=,,'

    with assert_raises(
        expected_exception=IntegrityError,
        match='SimpleUrlToCriteriaConverter filter <<<status_in>>> has invalid value <<<,,>>> for operator <<<IN>>>.',
    ):
        SimpleUrlToCriteriaConverter.convert(url=url, check_field_injection=False, check_operator_injection=False)


@mark.unit_testing
def test_simple_url_to_criteria_converter_rejects_too_many_filters() -> None:
    """
    Test simple URL converter rejects too many query-parameter filters.
    """
    query = '&'.join(f'field_{index}=value' for index in range(SimpleUrlToCriteriaConverter.DEFAULT_MAX_FILTERS + 1))
    url = f'https://api.example.com/users?{query}'

    with assert_raises(
        expected_exception=IntegrityError,
        match='SimpleUrlToCriteriaConverter filters exceeds maximum limit',
    ):
        SimpleUrlToCriteriaConverter.convert(
            url=url,
            check_field_injection=False,
            check_operator_injection=False,
        )


@mark.unit_testing
def test_simple_url_to_criteria_converter_rejects_large_in_list() -> None:
    """
    Test simple URL converter rejects IN lists above the configured maximum.
    """
    values = ','.join(str(index) for index in range(SimpleUrlToCriteriaConverter.DEFAULT_MAX_IN_VALUES + 1))
    url = f'https://api.example.com/users?status_in={values}'

    with assert_raises(
        expected_exception=IntegrityError,
        match='exceeds maximum limit',
    ):
        SimpleUrlToCriteriaConverter.convert(
            url=url,
            valid_fields=['status'],
            valid_operators=[Operator.IN],
        )


@mark.unit_testing
def test_simple_url_to_criteria_converter_rejects_large_operator_allowlist() -> None:
    """
    Test simple URL converter rejects explicit operator allowlists above the configured maximum.
    """
    operators = [Operator.EQUAL] * (SimpleUrlToCriteriaConverter.DEFAULT_MAX_OPERATOR_ALLOWLIST + 1)

    with assert_raises(
        expected_exception=IntegrityError,
        match='valid_operators exceeds maximum limit',
    ):
        SimpleUrlToCriteriaConverter.convert(
            url='https://api.example.com/users?name=Doe',
            valid_fields=['name'],
            valid_operators=operators,
        )


@mark.unit_testing
def test_simple_url_to_criteria_array_overlap_filters_with_overlaps() -> None:
    """
    Test simple url to criteria array overlap filters with overlaps.
    """
    criteria = SimpleUrlToCriteriaConverter.convert(
        url=f'?regions_{Operator.OVERLAPS.value.lower()}=spain&regions_{Operator.OVERLAPS.value.lower()}=andorra',
        valid_fields=['regions'],
        valid_operators=[Operator.OVERLAPS],
    )

    assert criteria.filters[0].field == 'regions'
    assert criteria.filters[0].operator == Operator.OVERLAPS
    assert criteria.filters[0].value == ['spain', 'andorra']


@mark.unit_testing
def test_simple_url_to_criteria_array_overlap_filters_with_not_overlaps() -> None:
    """
    Test simple url to criteria array overlap filters with not overlaps.
    """
    criteria = SimpleUrlToCriteriaConverter.convert(
        url=f'?regions_{Operator.NOT_OVERLAPS.value.lower()}=spain&regions_{Operator.NOT_OVERLAPS.value.lower()}=andorra',
        valid_fields=['regions'],
        valid_operators=[Operator.NOT_OVERLAPS],
    )

    assert criteria.filters[0].field == 'regions'
    assert criteria.filters[0].operator == Operator.NOT_OVERLAPS
    assert criteria.filters[0].value == ['spain', 'andorra']


@mark.unit_testing
def test_simple_url_to_criteria_array_overlap_rejects_mixed_values_and_limits_with_overlaps() -> None:
    """
    Test simple url to criteria array overlap rejects mixed values and limits with overlaps.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^SimpleUrlToCriteriaConverter filter <<<regions_overlaps>>> has invalid value <<<spain,1>>> for operator <<<OVERLAPS>>>\.$',  # noqa: E501
    ):
        SimpleUrlToCriteriaConverter.convert(
            url=f'?regions_{Operator.OVERLAPS.value.lower()}=spain,1',
            valid_fields=['regions'],
            valid_operators=[Operator.OVERLAPS],
        )

    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^SimpleUrlToCriteriaConverter IN values for filter <<<spain,andorra>>> exceeds maximum limit of <<<1>>>\.$',  # noqa: E501
    ):
        SimpleUrlToCriteriaConverter.convert(
            url=f'?regions_{Operator.OVERLAPS.value.lower()}=spain&regions_{Operator.OVERLAPS.value.lower()}=andorra',
            valid_fields=['regions'],
            valid_operators=[Operator.OVERLAPS],
            max_in_values=1,
        )


@mark.unit_testing
def test_simple_url_to_criteria_array_overlap_rejects_mixed_values_and_limits_with_not_overlaps() -> None:
    """
    Test simple url to criteria array overlap rejects mixed values and limits with not overlaps.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^SimpleUrlToCriteriaConverter filter <<<regions_not_overlaps>>> has invalid value <<<spain,1>>> for operator <<<NOT_OVERLAPS>>>\.$',  # noqa: E501
    ):
        SimpleUrlToCriteriaConverter.convert(
            url=f'?regions_{Operator.NOT_OVERLAPS.value.lower()}=spain,1',
            valid_fields=['regions'],
            valid_operators=[Operator.NOT_OVERLAPS],
        )

    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^SimpleUrlToCriteriaConverter IN values for filter <<<spain,andorra>>> exceeds maximum limit of <<<1>>>\.$',  # noqa: E501
    ):
        SimpleUrlToCriteriaConverter.convert(
            url=f'?regions_{Operator.NOT_OVERLAPS.value.lower()}=spain&regions_{Operator.NOT_OVERLAPS.value.lower()}=andorra',
            valid_fields=['regions'],
            valid_operators=[Operator.NOT_OVERLAPS],
            max_in_values=1,
        )


@mark.unit_testing
def test_simple_url_overlap_validation_rejects_empty_list() -> None:
    """
    Test SimpleUrlToCriteriaConverter overlap validation rejects a empty list.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^OVERLAPS and NOT_OVERLAPS require a non-empty list of values\.$',
    ):
        SimpleUrlToCriteriaConverter._validate_overlap_values(value=[])


@mark.unit_testing
def test_simple_url_overlap_validation_rejects_non_list() -> None:
    """
    Test SimpleUrlToCriteriaConverter overlap validation rejects a non list.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^OVERLAPS and NOT_OVERLAPS require a non-empty list of values\.$',
    ):
        SimpleUrlToCriteriaConverter._validate_overlap_values(value='spain')


@mark.unit_testing
def test_simple_url_overlap_rejects_non_finite_values() -> None:
    """
    Test SimpleUrlToCriteriaConverter rejects non-finite overlap values.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^SimpleUrlToCriteriaConverter filter <<<regions_overlaps>>> has invalid value <<<1e9999>>> for operator <<<OVERLAPS>>>\.$',  # noqa: E501
    ) as exception:
        SimpleUrlToCriteriaConverter.convert(
            url='?regions_overlaps=1e9999',
            valid_fields=['regions'],
            valid_operators=[Operator.OVERLAPS],
        )

    assert isinstance(exception.value.__cause__, IntegrityError)
    assert str(exception.value.__cause__) == 'OVERLAPS and NOT_OVERLAPS require finite numeric values.'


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
def test_simple_url_to_criteria_converter_field_rule_keeps_raw_text_instead_of_inferring_type() -> None:
    """
    Test a field rule receives the raw query string, so numeric-looking text stays text.
    """
    criteria = SimpleUrlToCriteriaConverter.convert(
        url='postal_code=00123',
        valid_fields=['postal_code'],
        valid_operators=[Operator.EQUAL],
        field_rules={'postal_code': FilterFieldRule(operators={Operator.EQUAL}, parse_value=str)},
    )

    assert criteria.filters == [Filter(field='postal_code', operator=Operator.EQUAL, value='00123')]


@mark.unit_testing
def test_simple_url_to_criteria_converter_field_rule_parses_value() -> None:
    """
    Test a field rule converts a scalar value with parse_value.
    """
    criteria = SimpleUrlToCriteriaConverter.convert(
        url='identifier=3fa85f64-5717-4562-b3fc-2c963f66afa6',
        valid_fields=['identifier'],
        valid_operators=[Operator.EQUAL],
        field_rules={'identifier': FilterFieldRule(operators={Operator.EQUAL}, parse_value=UUID)},
    )

    assert criteria.filters == [
        Filter(field='identifier', operator=Operator.EQUAL, value=UUID('3fa85f64-5717-4562-b3fc-2c963f66afa6'))
    ]


@mark.unit_testing
def test_simple_url_to_criteria_converter_field_rule_parses_each_in_value() -> None:
    """
    Test a field rule parses every element of an IN value.
    """
    criteria = SimpleUrlToCriteriaConverter.convert(
        url='identifier_in=3fa85f64-5717-4562-b3fc-2c963f66afa6,6fa459ea-ee8a-3ca4-894e-db77e160355e',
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
def test_simple_url_to_criteria_converter_field_rule_parses_each_between_value() -> None:
    """
    Test a field rule parses both bounds of a BETWEEN value.
    """
    criteria = SimpleUrlToCriteriaConverter.convert(
        url='age_between=18,65',
        valid_fields=['age'],
        valid_operators=[Operator.BETWEEN],
        field_rules={'age': FilterFieldRule(operators={Operator.BETWEEN}, parse_value=int)},
    )

    assert criteria.filters == [Filter(field='age', operator=Operator.BETWEEN, value=[18, 65])]


@mark.unit_testing
def test_simple_url_to_criteria_converter_field_rule_skips_parser_for_null_check() -> None:
    """
    Test a field rule does not call its parser for IS_NULL.
    """
    criteria = SimpleUrlToCriteriaConverter.convert(
        url='deleted_at_is_null=',
        valid_fields=['deleted_at'],
        valid_operators=[Operator.IS_NULL],
        field_rules={
            'deleted_at': FilterFieldRule(operators={Operator.IS_NULL}, parse_value=_parser_must_not_be_called)
        },
    )

    assert criteria.filters == [Filter(field='deleted_at', operator=Operator.IS_NULL, value=None)]


@mark.unit_testing
def test_simple_url_to_criteria_converter_field_rule_parses_each_not_in_value() -> None:
    """
    Test a field rule parses every element of a NOT_IN value.
    """
    criteria = SimpleUrlToCriteriaConverter.convert(
        url='age_not_in=18,65',
        valid_fields=['age'],
        valid_operators=[Operator.NOT_IN],
        field_rules={'age': FilterFieldRule(operators={Operator.NOT_IN}, parse_value=int)},
    )

    assert criteria.filters == [Filter(field='age', operator=Operator.NOT_IN, value=[18, 65])]


@mark.unit_testing
def test_simple_url_to_criteria_converter_field_rule_parses_each_not_between_value() -> None:
    """
    Test a field rule parses both bounds of a NOT_BETWEEN value.
    """
    criteria = SimpleUrlToCriteriaConverter.convert(
        url='age_not_between=18,65',
        valid_fields=['age'],
        valid_operators=[Operator.NOT_BETWEEN],
        field_rules={'age': FilterFieldRule(operators={Operator.NOT_BETWEEN}, parse_value=int)},
    )

    assert criteria.filters == [Filter(field='age', operator=Operator.NOT_BETWEEN, value=[18, 65])]


@mark.unit_testing
def test_simple_url_to_criteria_converter_field_rule_parses_each_overlap_value() -> None:
    """
    Test a field rule parses every element of an OVERLAPS value.
    """
    criteria = SimpleUrlToCriteriaConverter.convert(
        url='tags_overlaps=red,blue',
        valid_fields=['tags'],
        valid_operators=[Operator.OVERLAPS],
        field_rules={'tags': FilterFieldRule(operators={Operator.OVERLAPS}, parse_value=str.upper)},
    )

    assert criteria.filters == [Filter(field='tags', operator=Operator.OVERLAPS, value=['RED', 'BLUE'])]


@mark.unit_testing
def test_simple_url_to_criteria_converter_field_rule_parses_each_not_overlap_value() -> None:
    """
    Test a field rule parses every element of a NOT_OVERLAPS value.
    """
    criteria = SimpleUrlToCriteriaConverter.convert(
        url='tags_not_overlaps=red,blue',
        valid_fields=['tags'],
        valid_operators=[Operator.NOT_OVERLAPS],
        field_rules={'tags': FilterFieldRule(operators={Operator.NOT_OVERLAPS}, parse_value=str.upper)},
    )

    assert criteria.filters == [Filter(field='tags', operator=Operator.NOT_OVERLAPS, value=['RED', 'BLUE'])]


@mark.unit_testing
def test_simple_url_to_criteria_converter_field_rule_skips_parser_for_not_null_check() -> None:
    """
    Test a field rule does not call its parser for IS_NOT_NULL.
    """
    criteria = SimpleUrlToCriteriaConverter.convert(
        url='deleted_at_is_not_null=',
        valid_fields=['deleted_at'],
        valid_operators=[Operator.IS_NOT_NULL],
        field_rules={
            'deleted_at': FilterFieldRule(operators={Operator.IS_NOT_NULL}, parse_value=_parser_must_not_be_called)
        },
    )

    assert criteria.filters == [Filter(field='deleted_at', operator=Operator.IS_NOT_NULL, value=None)]


@mark.unit_testing
def test_simple_url_to_criteria_converter_field_rule_rejects_operator_not_in_rule() -> None:
    """
    Test a field rule rejects an operator it does not list, even when the endpoint allows it.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match='SimpleUrlToCriteriaConverter filter field <<<postal_code>>> does not allow operator <<<IN>>>. Allowed operators are <<<EQUAL>>>.',  # noqa: E501
    ):
        SimpleUrlToCriteriaConverter.convert(
            url='postal_code_in=00123,00124',
            valid_fields=['postal_code'],
            valid_operators=[Operator.EQUAL, Operator.IN],
            field_rules={'postal_code': FilterFieldRule(operators={Operator.EQUAL}, parse_value=str)},
        )


@mark.unit_testing
def test_simple_url_to_criteria_converter_field_rule_requires_rule_for_every_field() -> None:
    """
    Test that configured field rules require a rule for every filter field.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match='SimpleUrlToCriteriaConverter filter field <<<hostname>>> has no field rule.',
    ):
        SimpleUrlToCriteriaConverter.convert(
            url='hostname=example.com',
            valid_fields=['hostname', 'postal_code'],
            valid_operators=[Operator.EQUAL],
            field_rules={'postal_code': FilterFieldRule(operators={Operator.EQUAL})},
        )


@mark.unit_testing
def test_simple_url_to_criteria_converter_field_rule_reports_invalid_value() -> None:
    """
    Test a value the field rule cannot parse raises IntegrityError with the field name.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match='SimpleUrlToCriteriaConverter filter field <<<identifier>>> has invalid value <<<abc>>>: badly formed hexadecimal UUID string',  # noqa: E501
    ):
        SimpleUrlToCriteriaConverter.convert(
            url='identifier=abc',
            valid_fields=['identifier'],
            valid_operators=[Operator.EQUAL],
            field_rules={'identifier': FilterFieldRule(operators={Operator.EQUAL}, parse_value=UUID)},
        )


@mark.unit_testing
def test_simple_url_to_criteria_converter_field_rule_resolves_field_alias_before_lookup() -> None:
    """
    Test field rules are looked up by the mapped field name.
    """
    criteria = SimpleUrlToCriteriaConverter.convert(
        url='zip=00123',
        fields_mapping={'zip': 'postal_code'},
        valid_fields=['postal_code'],
        valid_operators=[Operator.EQUAL],
        field_rules={'postal_code': FilterFieldRule(operators={Operator.EQUAL}, parse_value=str)},
    )

    assert criteria.filters == [Filter(field='postal_code', operator=Operator.EQUAL, value='00123')]


@mark.unit_testing
def test_simple_url_to_criteria_converter_field_rule_uses_value_object() -> None:
    """
    Test a value object class given as parse_value validates and normalizes each value.
    """
    criteria = SimpleUrlToCriteriaConverter.convert(
        url='country_in=es,fr',
        valid_fields=['country'],
        valid_operators=[Operator.IN],
        field_rules={'country': FilterFieldRule(operators={Operator.IN}, parse_value=_UppercaseCountryValueObject)},
    )

    assert criteria.filters == [Filter(field='country', operator=Operator.IN, value=['ES', 'FR'])]


@mark.unit_testing
def test_simple_url_to_criteria_converter_field_rule_reports_value_object_error_with_converter_and_field() -> None:
    """
    Test a value object error names the converter and the field instead of the value object class.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match='SimpleUrlToCriteriaConverter filter field <<<country>>> has invalid value <<<e1>>>: SimpleUrlToCriteriaConverter country <<<e1>>> must be two letters.',  # noqa: E501
    ):
        SimpleUrlToCriteriaConverter.convert(
            url='country=e1',
            valid_fields=['country'],
            valid_operators=[Operator.EQUAL],
            field_rules={'country': FilterFieldRule(operators={Operator.EQUAL}, parse_value=_CountryCodeValueObject)},
        )


@mark.unit_testing
def test_simple_url_to_criteria_converter_field_rule_reports_value_object_error_for_list_element() -> None:
    """
    Test a value object error in an IN list names the invalid element.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match='SimpleUrlToCriteriaConverter filter field <<<country>>> has invalid value <<<e1>>>: SimpleUrlToCriteriaConverter country <<<e1>>> must be two letters.',  # noqa: E501
    ):
        SimpleUrlToCriteriaConverter.convert(
            url='country_in=es,e1',
            valid_fields=['country'],
            valid_operators=[Operator.IN],
            field_rules={'country': FilterFieldRule(operators={Operator.IN}, parse_value=_CountryCodeValueObject)},
        )


@mark.unit_testing
def test_simple_url_to_criteria_converter_field_rule_keeps_value_object_name_when_it_does_not_accept_title() -> None:
    """
    Test a value object whose constructor does not accept title and parameter keeps its own name in the error.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match='SimpleUrlToCriteriaConverter filter field <<<country>>> has invalid value <<<e1>>>: _ValueOnlyCountryCodeValueObject value <<<e1>>> must be two letters.',  # noqa: E501
    ):
        SimpleUrlToCriteriaConverter.convert(
            url='country=e1',
            valid_fields=['country'],
            valid_operators=[Operator.EQUAL],
            field_rules={
                'country': FilterFieldRule(operators={Operator.EQUAL}, parse_value=_ValueOnlyCountryCodeValueObject)
            },
        )


@mark.unit_testing
def test_simple_url_to_criteria_converter_field_rule_keeps_endpoint_allowlists() -> None:
    """
    Test the endpoint operator allowlist still applies when a field rule allows the operator.
    """
    with assert_raises(
        expected_exception=InvalidOperatorError,
        match='Invalid operator specified <<<IN>>>. Valid operators are <<<EQUAL>>>.',
    ):
        SimpleUrlToCriteriaConverter.convert(
            url='postal_code_in=00123,00124',
            valid_fields=['postal_code'],
            valid_operators=[Operator.EQUAL],
            field_rules={'postal_code': FilterFieldRule(operators={Operator.EQUAL, Operator.IN}, parse_value=str)},
        )


@mark.unit_testing
def test_simple_url_to_criteria_converter_field_rule_without_value_parsing_keeps_type_inference() -> None:
    """
    Test a field rule without parse_value keeps the generic type inference.
    """
    criteria = SimpleUrlToCriteriaConverter.convert(
        url='age=18',
        valid_fields=['age'],
        valid_operators=[Operator.EQUAL],
        field_rules={'age': FilterFieldRule(operators={Operator.EQUAL})},
    )

    assert criteria.filters == [Filter(field='age', operator=Operator.EQUAL, value=18)]


@mark.unit_testing
def test_simple_url_to_criteria_converter_applies_ignore_case_to_listed_field() -> None:
    """
    Test that the ignore_case parameter makes only the listed field case-insensitive.
    """
    criteria = SimpleUrlToCriteriaConverter.convert(
        url='?name_contains=MacBook&sku=AB-1&ignore_case=name',
        allow_ignore_case=True,
        valid_fields=['name', 'sku'],
        valid_operators=[Operator.CONTAINS, Operator.EQUAL],
    )

    assert criteria.filters == [
        Filter(field='name', operator=Operator.CONTAINS, value='MacBook', ignore_case=True),
        Filter(field='sku', operator=Operator.EQUAL, value='AB-1'),
    ]


@mark.unit_testing
def test_simple_url_to_criteria_converter_ignore_case_generates_lowercase_sql() -> None:
    """
    Test that a case-insensitive SimpleURL filter renders lowercase comparison SQL.
    """
    criteria = SimpleUrlToCriteriaConverter.convert(
        url='?name=MacBook&ignore_case=name',
        allow_ignore_case=True,
        valid_fields=['name'],
        valid_operators=[Operator.EQUAL],
    )
    query, parameters = CriteriaToPostgresqlConverter.convert(
        criteria=criteria,
        table='product',
        valid_columns=['name'],
        valid_operators=[Operator.EQUAL],
    )

    assert query == 'SELECT * FROM "product" WHERE LOWER(CAST("name" AS text) COLLATE "C") = LOWER(CAST(%(parameter_0)s AS text) COLLATE "C");'  # noqa: E501  # fmt: skip
    assert parameters == {'parameter_0': 'MacBook'}


@mark.unit_testing
def test_simple_url_to_criteria_converter_keeps_ignore_case_list_values_as_text() -> None:
    """
    Test that case-insensitive membership keeps numeric-looking values as strings.
    """
    criteria = SimpleUrlToCriteriaConverter.convert(
        url='?code_in=AbC,007&ignore_case=code',
        allow_ignore_case=True,
        valid_fields=['code'],
        valid_operators=[Operator.IN],
    )

    assert criteria.filters == [Filter(field='code', operator=Operator.IN, value=['AbC', '007'], ignore_case=True)]


@mark.unit_testing
def test_simple_url_to_criteria_converter_matches_ignore_case_against_mapped_field() -> None:
    """
    Test that ignore_case uses public names and ignore_case_fields uses mapped names.
    """
    criteria = SimpleUrlToCriteriaConverter.convert(
        url='?q_contains=MacBook&ignore_case=q',
        fields_mapping={'q': 'name'},
        allow_ignore_case=True,
        ignore_case_fields=['name'],
        valid_fields=['name'],
        valid_operators=[Operator.CONTAINS],
    )

    assert criteria.filters == [Filter(field='name', operator=Operator.CONTAINS, value='MacBook', ignore_case=True)]


@mark.unit_testing
def test_simple_url_to_criteria_converter_rejects_ignore_case_without_opt_in() -> None:
    """
    Test that an endpoint must explicitly enable the ignore_case parameter.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^SimpleUrlToCriteriaConverter parameter <<<ignore_case>>> cannot be used unless allow_ignore_case is enabled\.$',  # noqa: E501
    ):
        SimpleUrlToCriteriaConverter.convert(
            url='?name_contains=MacBook&ignore_case=name',
            valid_fields=['name'],
            valid_operators=[Operator.CONTAINS],
        )


@mark.unit_testing
def test_simple_url_to_criteria_converter_rejects_empty_ignore_case_parameter() -> None:
    """
    Test that the ignore_case parameter must list at least one field.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^SimpleUrlToCriteriaConverter parameter <<<ignore_case>>> must list at least one field\.$',
    ):
        SimpleUrlToCriteriaConverter.convert(
            url='?name_contains=MacBook&ignore_case=',
            allow_ignore_case=True,
            valid_fields=['name'],
            valid_operators=[Operator.CONTAINS],
        )


@mark.unit_testing
def test_simple_url_to_criteria_converter_rejects_ignore_case_for_unallowlisted_field() -> None:
    """
    Test that ignore_case is limited to the configured fields.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^SimpleUrlToCriteriaConverter field <<<sku>>> does not allow ignore_case\.$',
    ):
        SimpleUrlToCriteriaConverter.convert(
            url='?sku=AB-1&ignore_case=sku',
            allow_ignore_case=True,
            ignore_case_fields=['name'],
            valid_fields=['sku'],
            valid_operators=[Operator.EQUAL],
        )


@mark.unit_testing
def test_simple_url_to_criteria_converter_rejects_ignore_case_field_without_filter() -> None:
    """
    Test that every ignore_case field must have a filter in the URL.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^SimpleUrlToCriteriaConverter ignore_case field <<<sku>>> has no matching filter\.$',
    ):
        SimpleUrlToCriteriaConverter.convert(
            url='?name_contains=MacBook&ignore_case=name,sku',
            allow_ignore_case=True,
            valid_fields=['name', 'sku'],
            valid_operators=[Operator.CONTAINS],
        )


@mark.unit_testing
def test_simple_url_to_criteria_converter_rejects_ignore_case_for_unsupported_operator() -> None:
    """
    Test that ignore_case on an operator without case-insensitive support reports the parameter.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^SimpleUrlToCriteriaConverter filter <<<code_gt>>>: Operator <<<GREATER>>> does not support ignore_case\.$',  # noqa: E501
    ):
        SimpleUrlToCriteriaConverter.convert(
            url='?code_gt=5&ignore_case=code',
            allow_ignore_case=True,
            valid_fields=['code'],
            valid_operators=[Operator.GREATER],
        )


@mark.unit_testing
def test_simple_url_to_criteria_converter_propagates_filter_error_without_ignore_case() -> None:
    """
    Test that a filter construction error is raised unchanged when ignore_case is not requested.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'field <<<>>> is an empty string\. Only non-empty strings are allowed\.$',
    ):
        SimpleUrlToCriteriaConverter.convert(url='?_gt=5', check_field_injection=False, check_operator_injection=False)


@mark.unit_testing
def test_simple_url_to_criteria_converter_parses_order_by_with_descending_prefix() -> None:
    """
    Test that order_by lists sort fields in priority order and a leading minus sorts descending.
    """
    criteria = SimpleUrlToCriteriaConverter.convert(
        url='?status=active&order_by=-created_at,name',
        valid_fields=['status', 'created_at', 'name'],
        valid_operators=[Operator.EQUAL],
        valid_directions=[Direction.ASC, Direction.DESC],
    )

    assert criteria.filters == [Filter(field='status', operator=Operator.EQUAL, value='active')]
    assert criteria.orders == [
        Order(field='created_at', direction=Direction.DESC),
        Order(field='name', direction=Direction.ASC),
    ]


@mark.unit_testing
def test_simple_url_to_criteria_converter_order_by_generates_order_by_sql() -> None:
    """
    Test that SimpleURL orders render as an SQL ORDER BY clause after the filters.
    """
    criteria = SimpleUrlToCriteriaConverter.convert(
        url='?status=active&order_by=-created_at,name',
        valid_fields=['status', 'created_at', 'name'],
        valid_operators=[Operator.EQUAL],
        valid_directions=[Direction.ASC, Direction.DESC],
    )
    query, parameters = CriteriaToPostgresqlConverter.convert(
        criteria=criteria,
        table='task',
        valid_columns=['status', 'created_at', 'name'],
        valid_operators=[Operator.EQUAL],
        valid_directions=[Direction.ASC, Direction.DESC],
    )

    assert query == 'SELECT * FROM "task" WHERE "status" = %(parameter_0)s ORDER BY "created_at" DESC, "name" ASC;'
    assert parameters == {'parameter_0': 'active'}


@mark.unit_testing
def test_simple_url_to_criteria_converter_order_by_accepts_repeated_parameters_and_mapping() -> None:
    """
    Test that repeated order_by parameters keep their order and public names are mapped.
    """
    criteria = SimpleUrlToCriteriaConverter.convert(
        url='?order_by=-created&order_by=name',
        fields_mapping={'created': 'created_at'},
        valid_fields=['created_at', 'name'],
        valid_directions=[Direction.ASC, Direction.DESC],
    )

    assert criteria.orders == [
        Order(field='created_at', direction=Direction.DESC),
        Order(field='name', direction=Direction.ASC),
    ]


@mark.unit_testing
def test_simple_url_to_criteria_converter_rejects_order_by_with_empty_field() -> None:
    """
    Test that an empty item in order_by is rejected.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^SimpleUrlToCriteriaConverter parameter <<<order_by>>> contains an empty field\.$',
    ):
        SimpleUrlToCriteriaConverter.convert(
            url='?order_by=name,,status',
            valid_fields=['name', 'status'],
            valid_directions=[Direction.ASC],
        )


@mark.unit_testing
def test_simple_url_to_criteria_converter_rejects_order_by_with_only_minus() -> None:
    """
    Test that a descending marker without a field name is rejected.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^SimpleUrlToCriteriaConverter parameter <<<order_by>>> contains an empty field\.$',
    ):
        SimpleUrlToCriteriaConverter.convert(
            url='?order_by=-', valid_fields=['name'], valid_directions=[Direction.DESC]
        )


@mark.unit_testing
def test_simple_url_to_criteria_converter_rejects_order_by_above_max_orders() -> None:
    """
    Test that the number of order_by fields is limited by max_orders.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^SimpleUrlToCriteriaConverter order_by fields exceeds maximum limit of <<<1>>>\.$',
    ):
        SimpleUrlToCriteriaConverter.convert(
            url='?order_by=name,status',
            max_orders=1,
            valid_fields=['name', 'status'],
            valid_directions=[Direction.ASC],
        )


@mark.unit_testing
def test_simple_url_to_criteria_converter_rejects_order_by_direction_outside_valid_directions() -> None:
    """
    Test that order_by directions are validated against valid_directions.
    """
    with assert_raises(
        expected_exception=InvalidDirectionError,
        match=r'^Invalid direction specified <<<DESC>>>\. Valid directions are <<<ASC>>>\.$',
    ):
        SimpleUrlToCriteriaConverter.convert(
            url='?order_by=-name', valid_fields=['name'], valid_directions=[Direction.ASC]
        )


@mark.unit_testing
def test_simple_url_to_criteria_converter_rejects_order_by_field_outside_valid_fields() -> None:
    """
    Test that order_by fields are validated against valid_fields.
    """
    with assert_raises(
        expected_exception=InvalidColumnError,
        match=r'^Invalid column specified <<<password_hash>>>\. Valid columns are <<<name>>>\.$',
    ):
        SimpleUrlToCriteriaConverter.convert(
            url='?order_by=password_hash',
            valid_fields=['name'],
            valid_directions=[Direction.ASC],
        )


@mark.unit_testing
def test_simple_url_to_criteria_converter_parses_field_suffix_as_reference() -> None:
    """
    Test that a parameter ending in _field compares with another mapped field.
    """
    criteria = SimpleUrlToCriteriaConverter.convert(
        url='?updated_gt_field=created',
        fields_mapping={'updated': 'updated_at', 'created': 'created_at'},
        allow_field_references=True,
        valid_fields=['updated_at', 'created_at'],
        valid_operators=[Operator.GREATER],
    )

    assert criteria.filters == [
        Filter(field='updated_at', operator=Operator.GREATER, value=FieldReference(field='created_at')),
    ]


@mark.unit_testing
def test_simple_url_to_criteria_converter_field_reference_generates_column_comparison_sql() -> None:
    """
    Test that a SimpleURL field reference renders as a column comparison without bound parameters.
    """
    criteria = SimpleUrlToCriteriaConverter.convert(
        url='?updated_at_gt_field=created_at',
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
def test_simple_url_to_criteria_converter_parses_between_field_suffix_as_two_references() -> None:
    """
    Test that a range _field parameter reads two comma-separated referenced fields.
    """
    criteria = SimpleUrlToCriteriaConverter.convert(
        url='?price_between_field=min_price,max_price',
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
def test_simple_url_to_criteria_converter_mixes_numbered_value_and_field_reference() -> None:
    """
    Test that numbered positions combine a literal lower bound with a referenced upper bound.
    """
    criteria = SimpleUrlToCriteriaConverter.convert(
        url='?price_between[0]=5&price_between_field[1]=max_price',
        allow_field_references=True,
        valid_fields=['price', 'max_price'],
        valid_operators=[Operator.BETWEEN],
    )

    assert criteria.filters == [
        Filter(field='price', operator=Operator.BETWEEN, value=[5, FieldReference(field='max_price')]),
    ]


@mark.unit_testing
def test_simple_url_to_criteria_converter_mixed_membership_generates_parameters_and_column_sql() -> None:
    """
    Test that a mixed membership list binds literals and renders the reference as a column in position order.
    """
    criteria = SimpleUrlToCriteriaConverter.convert(
        url='?email_in[0]=a@example.com&email_in_field[1]=alt_email&email_in[2]=c@example.com',
        allow_field_references=True,
        valid_fields=['email', 'alt_email'],
        valid_operators=[Operator.IN],
    )
    query, parameters = CriteriaToPostgresqlConverter.convert(
        criteria=criteria,
        table='user',
        valid_columns=['email', 'alt_email'],
        valid_operators=[Operator.IN],
    )

    assert query == 'SELECT * FROM "user" WHERE "email" IN (%(parameter_0)s, "alt_email", %(parameter_1)s);'
    assert parameters == {'parameter_0': 'a@example.com', 'parameter_1': 'c@example.com'}


@mark.unit_testing
def test_simple_url_to_criteria_converter_accepts_numbered_literal_positions() -> None:
    """
    Test that numbered literal positions are read in position order.
    """
    criteria = SimpleUrlToCriteriaConverter.convert(
        url='?price_between[1]=10&price_between[0]=5',
        valid_fields=['price'],
        valid_operators=[Operator.BETWEEN],
    )

    assert criteria.filters == [Filter(field='price', operator=Operator.BETWEEN, value=[5, 10])]


@mark.unit_testing
def test_simple_url_to_criteria_converter_treats_field_suffix_as_field_name_without_opt_in() -> None:
    """
    Test that without allow_field_references a _field parameter is an ordinary field name.
    """
    criteria = SimpleUrlToCriteriaConverter.convert(
        url='?name_field=x',
        valid_fields=['name_field'],
        valid_operators=[Operator.EQUAL],
    )

    assert criteria.filters == [Filter(field='name_field', operator=Operator.EQUAL, value='x')]


@mark.unit_testing
def test_simple_url_to_criteria_converter_rejects_field_suffix_without_opt_in_by_allowlist() -> None:
    """
    Test that a _field reference sent to an endpoint without opt-in fails the field allowlist.
    """
    with assert_raises(
        expected_exception=InvalidColumnError,
        match=r'^Invalid column specified <<<updated_at_gt_field>>>\. Valid columns are <<<updated_at, created_at>>>\.$',  # noqa: E501
    ):
        SimpleUrlToCriteriaConverter.convert(
            url='?updated_at_gt_field=created_at',
            valid_fields=['updated_at', 'created_at'],
            valid_operators=[Operator.GREATER],
        )


@mark.unit_testing
def test_simple_url_to_criteria_converter_rejects_field_reference_outside_valid_fields() -> None:
    """
    Test that a referenced field is validated against valid_fields.
    """
    with assert_raises(
        expected_exception=InvalidColumnError,
        match=r'^Invalid column specified <<<password_hash>>>\. Valid columns are <<<updated_at>>>\.$',
    ):
        SimpleUrlToCriteriaConverter.convert(
            url='?updated_at_eq_field=password_hash',
            allow_field_references=True,
            valid_fields=['updated_at'],
            valid_operators=[Operator.EQUAL],
        )


@mark.unit_testing
def test_simple_url_to_criteria_converter_rejects_value_and_field_reference_together() -> None:
    """
    Test that a filter cannot send both a comma-separated value and a comma-separated field reference.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^SimpleUrlToCriteriaConverter filter <<<price_between>>> cannot specify both a value and a field reference\.$',  # noqa: E501
    ):
        SimpleUrlToCriteriaConverter.convert(
            url='?price_between=5,10&price_between_field=min_price,max_price',
            allow_field_references=True,
            valid_fields=['price', 'min_price', 'max_price'],
            valid_operators=[Operator.BETWEEN],
        )


@mark.unit_testing
def test_simple_url_to_criteria_converter_rejects_numbered_value_with_comma_field_reference() -> None:
    """
    Test that numbered value positions cannot be combined with a comma-separated field reference.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^SimpleUrlToCriteriaConverter filter <<<price_between>>> cannot mix numbered value positions with comma-separated values\.$',  # noqa: E501
    ):
        SimpleUrlToCriteriaConverter.convert(
            url='?price_between[0]=5&price_between_field=max_price',
            allow_field_references=True,
            valid_fields=['price', 'max_price'],
            valid_operators=[Operator.BETWEEN],
        )


@mark.unit_testing
def test_simple_url_to_criteria_converter_rejects_comma_value_followed_by_numbered_value() -> None:
    """
    Test that a comma-separated value cannot be followed by numbered positions of the same filter.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^SimpleUrlToCriteriaConverter filter <<<price_between>>> cannot mix numbered value positions with comma-separated values\.$',  # noqa: E501
    ):
        SimpleUrlToCriteriaConverter.convert(
            url='?price_between=5,10&price_between[0]=5',
            valid_fields=['price'],
            valid_operators=[Operator.BETWEEN],
        )


@mark.unit_testing
def test_simple_url_to_criteria_converter_rejects_numbered_value_followed_by_comma_value() -> None:
    """
    Test that numbered positions cannot be followed by a comma-separated value of the same filter.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^SimpleUrlToCriteriaConverter filter <<<price_between>>> cannot mix numbered value positions with comma-separated values\.$',  # noqa: E501
    ):
        SimpleUrlToCriteriaConverter.convert(
            url='?price_between[0]=5&price_between=5,10',
            valid_fields=['price'],
            valid_operators=[Operator.BETWEEN],
        )


@mark.unit_testing
def test_simple_url_to_criteria_converter_rejects_non_numeric_position() -> None:
    """
    Test that a bracketed position must be a non-negative integer.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^SimpleUrlToCriteriaConverter parameter <<<price_between\[x\]>>> is malformed\.$',
    ):
        SimpleUrlToCriteriaConverter.convert(url='?price_between[x]=5', valid_fields=['price'])


@mark.unit_testing
def test_simple_url_to_criteria_converter_rejects_unbalanced_brackets() -> None:
    """
    Test that a parameter name with unbalanced brackets is rejected.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^SimpleUrlToCriteriaConverter parameter <<<price_between\[0>>> is malformed\.$',
    ):
        SimpleUrlToCriteriaConverter.convert(url='?price_between[0=5', valid_fields=['price'])


@mark.unit_testing
def test_simple_url_to_criteria_converter_rejects_numbered_positions_with_gaps() -> None:
    """
    Test that numbered positions must run from 0 without gaps.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^SimpleUrlToCriteriaConverter filter <<<price_between>>> value positions must be numbered from 0 without gaps\.$',  # noqa: E501
    ):
        SimpleUrlToCriteriaConverter.convert(
            url='?price_between[0]=5&price_between_field[2]=max_price',
            allow_field_references=True,
            valid_fields=['price', 'max_price'],
            valid_operators=[Operator.BETWEEN],
        )


@mark.unit_testing
def test_simple_url_to_criteria_converter_rejects_numbered_positions_for_scalar_operator() -> None:
    """
    Test that numbered positions require a range or list operator.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^SimpleUrlToCriteriaConverter filter <<<price_gt>>> numbered value positions require a range or list operator\.$',  # noqa: E501
    ):
        SimpleUrlToCriteriaConverter.convert(
            url='?price_gt[0]=5', valid_fields=['price'], valid_operators=[Operator.GREATER]
        )


@mark.unit_testing
def test_simple_url_to_criteria_converter_rejects_value_position_above_max_in_values() -> None:
    """
    Test that a numbered position is limited by max_in_values.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^SimpleUrlToCriteriaConverter value position <<<email_in\[2\]>>> exceeds maximum limit of <<<2>>>\.$',
    ):
        SimpleUrlToCriteriaConverter.convert(
            url='?email_in[2]=a@example.com',
            max_in_values=2,
            valid_fields=['email'],
            valid_operators=[Operator.IN],
        )


@mark.unit_testing
def test_simple_url_to_criteria_converter_rejects_empty_field_reference() -> None:
    """
    Test that an empty referenced field name is rejected with the filter name.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^SimpleUrlToCriteriaConverter filter <<<updated_at_gt>>> reference field must be a string that is non-empty, trimmed, and printable\.$',  # noqa: E501
    ):
        SimpleUrlToCriteriaConverter.convert(
            url='?updated_at_gt_field=',
            allow_field_references=True,
            valid_fields=['updated_at'],
            valid_operators=[Operator.GREATER],
        )


@mark.unit_testing
def test_simple_url_to_criteria_converter_rejects_in_field_references_above_max_in_values() -> None:
    """
    Test that a membership reference list is limited by max_in_values.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^SimpleUrlToCriteriaConverter IN values for filter <<<email_in>>> exceeds maximum limit of <<<1>>>\.$',
    ):
        SimpleUrlToCriteriaConverter.convert(
            url='?email_in_field=work_email,home_email',
            allow_field_references=True,
            max_in_values=1,
            valid_fields=['email', 'work_email', 'home_email'],
            valid_operators=[Operator.IN],
        )


@mark.unit_testing
def test_simple_url_to_criteria_converter_rejects_field_reference_for_null_check() -> None:
    """
    Test that null check operators reject a field reference and report the filter name.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^SimpleUrlToCriteriaConverter filter <<<deleted_at_is_null>>>: Operator <<<IS_NULL>>> does not support a FieldReference value\.$',  # noqa: E501
    ):
        SimpleUrlToCriteriaConverter.convert(
            url='?deleted_at_is_null_field=created_at',
            allow_field_references=True,
            valid_fields=['deleted_at', 'created_at'],
            valid_operators=[Operator.IS_NULL],
        )


@mark.unit_testing
def test_simple_url_to_criteria_converter_rejects_between_field_reference_with_one_field() -> None:
    """
    Test that a range field reference requires exactly two referenced fields.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^SimpleUrlToCriteriaConverter filter <<<price_between>>>: Operator <<<BETWEEN>>> requires exactly two operands\.$',  # noqa: E501
    ):
        SimpleUrlToCriteriaConverter.convert(
            url='?price_between_field=min_price',
            allow_field_references=True,
            valid_fields=['price', 'min_price'],
            valid_operators=[Operator.BETWEEN],
        )
