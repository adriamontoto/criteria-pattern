"""
Test BodyToCriteriaConverter class.
"""

from re import escape
from typing import Any, cast
from uuid import UUID

from pytest import mark, raises as assert_raises
from value_object_pattern import process, validation
from value_object_pattern.usables import StringValueObject

from criteria_pattern import Criteria, Direction, FieldReference, Filter, Operator, Order
from criteria_pattern.converters import (
    BodyToCriteriaConverter,
    CriteriaToPostgresqlConverter,
    CriteriaToSqliteConverter,
    FilterFieldRule,
)
from criteria_pattern.errors import (
    IntegrityError,
    InvalidColumnError,
    InvalidDirectionError,
    InvalidOperatorError,
    PaginationBoundsError,
)


@mark.unit_testing
def test_body_to_criteria_converter_rejects_ignore_case_in_filters_without_opt_in() -> None:
    """
    Test that a filter in the filters list requires endpoint opt-in to set ignore_case.
    """
    body = {'filters': [{'field': 'q', 'operator': 'contains', 'value': '00123', 'ignore_case': True}]}

    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^BodyToCriteriaConverter filters\[0\] has unsupported keys <<<ignore_case>>>\.$',
    ):
        BodyToCriteriaConverter.convert(body=body, valid_fields=['q'], valid_operators=[Operator.CONTAINS])


@mark.unit_testing
def test_body_to_criteria_converter_rejects_ignore_case_in_where_without_opt_in() -> None:
    """
    Test that a nested where filter requires endpoint opt-in to set ignore_case.
    """
    body = {'where': {'not': {'field': 'q', 'operator': 'contains', 'value': '00123', 'ignore_case': True}}}

    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^BodyToCriteriaConverter where\.not has unsupported keys <<<ignore_case>>>\.$',
    ):
        BodyToCriteriaConverter.convert(body=body, valid_fields=['q'], valid_operators=[Operator.CONTAINS])


@mark.unit_testing
def test_body_to_criteria_converter_accepts_ignore_case_in_filters_with_opt_in() -> None:
    """
    Test that an opted-in filters list preserves the literal search string and maps the field.
    """
    body = {'filters': [{'field': 'q', 'operator': 'contains', 'value': '00123', 'ignore_case': True}]}
    criteria = BodyToCriteriaConverter.convert(
        body=body,
        allow_ignore_case=True,
        fields_mapping={'q': 'name'},
        valid_fields=['name'],
        valid_operators=[Operator.CONTAINS],
    )
    expected = Criteria(
        filters=[Filter(field='name', operator=Operator.CONTAINS, value='00123', ignore_case=True)],
    )

    assert criteria == expected


@mark.unit_testing
def test_body_to_criteria_converter_accepts_ignore_case_in_where_with_opt_in() -> None:
    """
    Test that an opted-in where filter preserves the literal search string, field mapping, and negation.
    """
    body = {'where': {'not': {'field': 'q', 'operator': 'contains', 'value': '00123', 'ignore_case': True}}}
    criteria = BodyToCriteriaConverter.convert(
        body=body,
        allow_ignore_case=True,
        fields_mapping={'q': 'name'},
        valid_fields=['name'],
        valid_operators=[Operator.CONTAINS],
    )
    expected = Criteria(
        filters=[Filter(field='name', operator=Operator.CONTAINS, value='00123', ignore_case=True)],
    )

    assert criteria == ~expected


@mark.unit_testing
def test_body_to_criteria_converter_preserves_operator_allowlist_with_ignore_case() -> None:
    """
    Test that an opted-in ignore_case filter still requires an allowlisted operator.
    """
    with assert_raises(
        expected_exception=InvalidOperatorError,
        match=r'^Invalid operator specified <<<CONTAINS>>>\. Valid operators are <<<EQUAL>>>\.$',
    ):
        BodyToCriteriaConverter.convert(
            body={'filters': [{'field': 'q', 'operator': 'contains', 'value': '00123', 'ignore_case': True}]},
            allow_ignore_case=True,
            valid_fields=['q'],
            valid_operators=[Operator.EQUAL],
        )


@mark.unit_testing
def test_body_to_criteria_converter_rejects_non_boolean_ignore_case_in_where() -> None:
    """
    Test that a string ignore_case value is rejected and the error identifies the where leaf.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^BodyToCriteriaConverter filter <<<where\.not>>>: Filter ignore_case must be a boolean\. Got <<<str>>> type\.$',  # noqa: E501
    ):
        BodyToCriteriaConverter.convert(
            body={'where': {'not': {'field': 'q', 'operator': 'contains', 'value': 'a', 'ignore_case': 'false'}}},
            allow_ignore_case=True,
            valid_fields=['q'],
            valid_operators=[Operator.CONTAINS],
        )


@mark.unit_testing
def test_body_to_criteria_converter_accepts_ignore_case_for_allowlisted_field() -> None:
    """
    Test that ignore_case is accepted for a mapped field listed in ignore_case_fields.
    """
    criteria = BodyToCriteriaConverter.convert(
        body={'filters': [{'field': 'q', 'operator': 'contains', 'value': 'AbC', 'ignore_case': True}]},
        allow_ignore_case=True,
        ignore_case_fields=['name'],
        fields_mapping={'q': 'name'},
        valid_fields=['name'],
        valid_operators=[Operator.CONTAINS],
    )
    expected = Criteria(filters=[Filter(field='name', operator=Operator.CONTAINS, value='AbC', ignore_case=True)])

    assert criteria == expected


@mark.unit_testing
def test_body_to_criteria_converter_rejects_ignore_case_for_unallowlisted_field_in_filters() -> None:
    """
    Test that ignore_case in the filters list is limited to the configured fields.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^BodyToCriteriaConverter filter <<<filters\[1\]>>> field <<<status>>> does not allow ignore_case\.$',
    ):
        BodyToCriteriaConverter.convert(
            body={
                'filters': [
                    {'field': 'name', 'operator': 'contains', 'value': 'a', 'ignore_case': True},
                    {'field': 'status', 'operator': 'equal', 'value': 'enabled', 'ignore_case': True},
                ],
            },
            allow_ignore_case=True,
            ignore_case_fields=['name'],
            valid_fields=['name', 'status'],
            valid_operators=[Operator.CONTAINS, Operator.EQUAL],
        )


@mark.unit_testing
def test_body_to_criteria_converter_rejects_ignore_case_for_unallowlisted_field_in_where() -> None:
    """
    Test that ignore_case in a nested where leaf is limited to the configured fields.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^BodyToCriteriaConverter filter <<<where\.or\[1\]\.not>>> field <<<status>>> does not allow ignore_case\.$',  # noqa: E501
    ):
        BodyToCriteriaConverter.convert(
            body={
                'where': {
                    'or': [
                        {'field': 'name', 'operator': 'contains', 'value': 'a', 'ignore_case': True},
                        {'not': {'field': 'status', 'operator': 'equal', 'value': 'enabled', 'ignore_case': True}},
                    ],
                },
            },
            allow_ignore_case=True,
            ignore_case_fields=['name'],
            valid_fields=['name', 'status'],
            valid_operators=[Operator.CONTAINS, Operator.EQUAL],
        )


@mark.unit_testing
def test_body_to_criteria_converter_accepts_false_ignore_case_for_unallowlisted_field() -> None:
    """
    Test that an explicit false ignore_case flag is accepted for a field outside ignore_case_fields.
    """
    criteria = BodyToCriteriaConverter.convert(
        body={'filters': [{'field': 'status', 'operator': 'equal', 'value': 'enabled', 'ignore_case': False}]},
        allow_ignore_case=True,
        ignore_case_fields=['name'],
        valid_fields=['status'],
        valid_operators=[Operator.EQUAL],
    )
    expected = Criteria(filters=[Filter(field='status', operator=Operator.EQUAL, value='enabled')])

    assert criteria == expected


@mark.unit_testing
def test_body_to_criteria_converter_matches_ignore_case_fields_against_mapped_name() -> None:
    """
    Test that ignore_case_fields is keyed by the mapped field name, not the public alias.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^BodyToCriteriaConverter filter <<<filters\[0\]>>> field <<<name>>> does not allow ignore_case\.$',
    ):
        BodyToCriteriaConverter.convert(
            body={'filters': [{'field': 'q', 'operator': 'contains', 'value': 'a', 'ignore_case': True}]},
            allow_ignore_case=True,
            ignore_case_fields=['q'],
            fields_mapping={'q': 'name'},
            valid_fields=['name'],
            valid_operators=[Operator.CONTAINS],
        )


@mark.unit_testing
def test_body_to_criteria_converter_with_empty_body() -> None:
    """
    Test BodyToCriteriaConverter class with an empty body.
    """
    criteria = BodyToCriteriaConverter.convert(
        body={},
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected = Criteria(filters=None, orders=None, page_size=None, page_number=None)

    assert criteria == expected


@mark.unit_testing
def test_body_to_criteria_converter_with_filters() -> None:
    """
    Test BodyToCriteriaConverter class with filters.
    """
    body = {
        'filters': [
            {'field': 'test', 'operator': 'EQUAL', 'value': 'a'},
            {'field': 'price', 'operator': 'GREATER_THAN', 'value': 10},
            {'field': 'age', 'operator': Operator.LESS, 'value': 18},
        ],
    }
    criteria = BodyToCriteriaConverter.convert(
        body=body,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected = Criteria(
        filters=[
            Filter(field='test', operator=Operator.EQUAL, value='a'),
            Filter(field='price', operator=Operator.GREATER, value=10),
            Filter(field='age', operator=Operator.LESS, value=18),
        ],
        orders=None,
        page_size=None,
        page_number=None,
    )

    assert criteria == expected


@mark.unit_testing
def test_body_to_criteria_converter_with_full_body() -> None:
    """
    Test BodyToCriteriaConverter class with filters, orders and pagination.
    """
    body = {
        'filters': [{'field': 'full_name', 'operator': 'contains', 'value': 'Doe'}],
        'orders': [
            {'field': 'created_datetime', 'direction': 'desc'},
            {'field': 'full_name', 'direction': Direction.ASC},
        ],
        'page_size': 20,
        'page_number': 2,
    }
    criteria = BodyToCriteriaConverter.convert(
        body=body,
        fields_mapping={'full_name': 'name'},
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected = Criteria(
        filters=[Filter(field='name', operator=Operator.CONTAINS, value='Doe')],
        orders=[
            Order(field='created_datetime', direction=Direction.DESC),
            Order(field='name', direction=Direction.ASC),
        ],
        page_size=20,
        page_number=2,
    )

    assert criteria == expected


@mark.unit_testing
def test_body_to_criteria_converter_with_null_filters() -> None:
    """
    Test BodyToCriteriaConverter class with null filters.
    """
    body = {
        'filters': [
            {'field': 'deleted_datetime', 'operator': 'IS_NULL'},
            {'field': 'archived_datetime', 'operator': 'IS_NOT_NULL', 'value': True},
        ],
    }
    criteria = BodyToCriteriaConverter.convert(
        body=body,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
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
def test_body_to_criteria_converter_with_list_filters() -> None:
    """
    Test BodyToCriteriaConverter class with list-valued filters.
    """
    body = {
        'filters': [
            {'field': 'status', 'operator': 'IN', 'value': ['ACTIVE', 'PENDING']},
            {'field': 'category', 'operator': 'NOT_IN', 'value': ('archived', 'deleted')},
            {'field': 'price', 'operator': 'BETWEEN', 'value': [10, 100]},
            {'field': 'age', 'operator': 'NOT_BETWEEN', 'value': (18, 30)},
        ],
    }
    criteria = BodyToCriteriaConverter.convert(
        body=body,
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected = Criteria(
        filters=[
            Filter(field='status', operator=Operator.IN, value=['ACTIVE', 'PENDING']),
            Filter(field='category', operator=Operator.NOT_IN, value=['archived', 'deleted']),
            Filter(field='price', operator=Operator.BETWEEN, value=[10, 100]),
            Filter(field='age', operator=Operator.NOT_BETWEEN, value=[18, 30]),
        ],
        orders=None,
        page_size=None,
        page_number=None,
    )

    assert criteria == expected


@mark.unit_testing
def test_body_to_criteria_converter_with_custom_operator_mapping() -> None:
    """
    Test BodyToCriteriaConverter class with custom operator mapping.
    """
    body = {'filters': [{'field': 'created_datetime', 'operator': 'after', 'value': '2026-05-18'}]}
    criteria = BodyToCriteriaConverter.convert(
        body=body,
        operator_mapping={'after': Operator.GREATER},
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected = Criteria(
        filters=[Filter(field='created_datetime', operator=Operator.GREATER, value='2026-05-18')],
        orders=None,
        page_size=None,
        page_number=None,
    )

    assert criteria == expected


@mark.unit_testing
def test_body_to_criteria_converter_with_custom_operator_override() -> None:
    """
    Test BodyToCriteriaConverter class with a custom operator override.
    """
    body = {'filters': [{'field': 'name', 'operator': 'equal', 'value': 'Doe'}]}
    criteria = BodyToCriteriaConverter.convert(
        body=body,
        operator_mapping={'EQUAL': Operator.CONTAINS},
        check_field_injection=False,
        check_operator_injection=False,
        check_direction_injection=False,
    )

    expected = Criteria(
        filters=[Filter(field='name', operator=Operator.CONTAINS, value='Doe')],
        orders=None,
        page_size=None,
        page_number=None,
    )

    assert criteria == expected


@mark.unit_testing
def test_body_to_criteria_converter_with_valid_field_operator_direction_and_pagination_checks() -> None:
    """
    Test BodyToCriteriaConverter class with all validation checks enabled.
    """
    body = {
        'filters': [{'field': 'name', 'operator': 'EQUAL', 'value': 'Doe'}],
        'orders': [{'field': 'name', 'direction': 'ASC'}],
        'page_size': 20,
        'page_number': 1,
    }
    criteria = BodyToCriteriaConverter.convert(
        body=body,
        check_field_injection=True,
        check_operator_injection=True,
        check_direction_injection=True,
        check_pagination_bounds=True,
        valid_fields=['name'],
        valid_operators=[Operator.EQUAL],
        valid_directions=[Direction.ASC],
        max_page_size=100,
        max_page_number=10,
    )

    expected = Criteria(
        filters=[Filter(field='name', operator=Operator.EQUAL, value='Doe')],
        orders=[Order(field='name', direction=Direction.ASC)],
        page_size=20,
        page_number=1,
    )

    assert criteria == expected


@mark.unit_testing
def test_body_to_criteria_converter_with_invalid_body_type() -> None:
    """
    Test BodyToCriteriaConverter class with an invalid body type.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match='BodyToCriteriaConverter body <<<\\[\\]>>> must be a mapping. Got <<<list>>> type.',
    ):
        BodyToCriteriaConverter.convert(
            body=cast('Any', []),
            check_field_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
        )


@mark.unit_testing
def test_body_to_criteria_converter_with_non_string_body_key() -> None:
    """
    Test BodyToCriteriaConverter class with a non-string body key.
    """
    body: dict[Any, Any] = {1: []}

    with assert_raises(
        expected_exception=IntegrityError,
        match='BodyToCriteriaConverter body keys <<<1>>> must be strings.',
    ):
        BodyToCriteriaConverter.convert(
            body=body,
            check_field_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
        )


@mark.unit_testing
def test_body_to_criteria_converter_with_unknown_body_key() -> None:
    """
    Test BodyToCriteriaConverter class with an unknown body key.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match='BodyToCriteriaConverter body has unsupported keys <<<limit>>>.',
    ):
        BodyToCriteriaConverter.convert(
            body={'limit': 10},
            check_field_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
        )


@mark.unit_testing
def test_body_to_criteria_converter_with_invalid_filters_type() -> None:
    """
    Test BodyToCriteriaConverter class with invalid filters type.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match='BodyToCriteriaConverter filters <<<invalid>>> must be a list. Got <<<str>>> type.',
    ):
        BodyToCriteriaConverter.convert(
            body={'filters': 'invalid'},
            check_field_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
        )


@mark.unit_testing
def test_body_to_criteria_converter_with_invalid_filter_item_type() -> None:
    """
    Test BodyToCriteriaConverter class with an invalid filter item type.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match='BodyToCriteriaConverter filters\\[0\\] <<<invalid>>> must be a mapping. Got <<<str>>> type.',
    ):
        BodyToCriteriaConverter.convert(
            body={'filters': ['invalid']},
            check_field_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
        )


@mark.unit_testing
def test_body_to_criteria_converter_with_non_string_filter_key() -> None:
    """
    Test BodyToCriteriaConverter class with a non-string filter key.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match='BodyToCriteriaConverter filters\\[0\\] keys <<<1>>> must be strings.',
    ):
        BodyToCriteriaConverter.convert(
            body={'filters': [{1: 'name'}]},
            check_field_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
        )


@mark.unit_testing
def test_body_to_criteria_converter_with_missing_filter_field() -> None:
    """
    Test BodyToCriteriaConverter class with missing filter field.
    """
    body = {'filters': [{'operator': 'EQUAL', 'value': 'Doe'}]}

    with assert_raises(
        expected_exception=IntegrityError,
        match='BodyToCriteriaConverter filters\\[0\\] has missing keys <<<field>>>.',
    ):
        BodyToCriteriaConverter.convert(
            body=body,
            check_field_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
        )


@mark.unit_testing
def test_body_to_criteria_converter_with_extra_filter_key() -> None:
    """
    Test BodyToCriteriaConverter class with an extra filter key.
    """
    body = {'filters': [{'field': 'name', 'operator': 'EQUAL', 'value': 'Doe', 'extra': True}]}

    with assert_raises(
        expected_exception=IntegrityError,
        match='BodyToCriteriaConverter filters\\[0\\] has unsupported keys <<<extra>>>.',
    ):
        BodyToCriteriaConverter.convert(
            body=body,
            check_field_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
        )


@mark.unit_testing
def test_body_to_criteria_converter_with_unsupported_filter_operator() -> None:
    """
    Test BodyToCriteriaConverter class with unsupported filter operator.
    """
    body = {'filters': [{'field': 'name', 'operator': 'UNKNOWN', 'value': 'Doe'}]}

    with assert_raises(
        expected_exception=IntegrityError,
        match='BodyToCriteriaConverter filter <<<filters\\[0\\]>>> has unsupported operator <<<UNKNOWN>>>.',
    ):
        BodyToCriteriaConverter.convert(
            body=body,
            check_field_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
        )


@mark.unit_testing
def test_body_to_criteria_converter_with_invalid_filter_operator_type() -> None:
    """
    Test BodyToCriteriaConverter class with invalid filter operator type.
    """
    body = {'filters': [{'field': 'name', 'operator': 1, 'value': 'Doe'}]}

    with assert_raises(
        expected_exception=IntegrityError,
        match='BodyToCriteriaConverter filter <<<filters\\[0\\]>>> has unsupported operator <<<1>>>.',
    ):
        BodyToCriteriaConverter.convert(
            body=body,
            check_field_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
        )


@mark.unit_testing
def test_body_to_criteria_converter_with_missing_filter_value() -> None:
    """
    Test BodyToCriteriaConverter class with missing filter value.
    """
    body = {'filters': [{'field': 'name', 'operator': 'EQUAL'}]}

    with assert_raises(
        expected_exception=IntegrityError,
        match='BodyToCriteriaConverter filter <<<filters\\[0\\]>>> has missing value.',
    ):
        BodyToCriteriaConverter.convert(
            body=body,
            check_field_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
        )


@mark.unit_testing
def test_body_to_criteria_converter_with_invalid_between_type() -> None:
    """
    Test BodyToCriteriaConverter class with invalid BETWEEN value type.
    """
    body = {'filters': [{'field': 'price', 'operator': 'BETWEEN', 'value': '10,100'}]}

    with assert_raises(
        expected_exception=IntegrityError,
        match='BodyToCriteriaConverter filter <<<filters\\[0\\]>>> expects exactly two values for BETWEEN operators.',
    ):
        BodyToCriteriaConverter.convert(
            body=body,
            check_field_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
        )


@mark.unit_testing
def test_body_to_criteria_converter_with_invalid_between_length() -> None:
    """
    Test BodyToCriteriaConverter class with invalid BETWEEN value length.
    """
    body = {'filters': [{'field': 'price', 'operator': 'BETWEEN', 'value': [10]}]}

    with assert_raises(
        expected_exception=IntegrityError,
        match='BodyToCriteriaConverter filter <<<filters\\[0\\]>>> expects exactly two values for BETWEEN operators.',
    ):
        BodyToCriteriaConverter.convert(
            body=body,
            check_field_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
        )


@mark.unit_testing
def test_body_to_criteria_converter_with_invalid_in_type() -> None:
    """
    Test BodyToCriteriaConverter class with invalid IN value type.
    """
    body = {'filters': [{'field': 'status', 'operator': 'IN', 'value': 'ACTIVE'}]}

    with assert_raises(
        expected_exception=IntegrityError,
        match='BodyToCriteriaConverter filter <<<filters\\[0\\]>>> expects at least one value for IN operators.',
    ):
        BodyToCriteriaConverter.convert(
            body=body,
            check_field_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
        )


@mark.unit_testing
def test_body_to_criteria_converter_with_empty_in_value() -> None:
    """
    Test BodyToCriteriaConverter class with empty IN value.
    """
    body = {'filters': [{'field': 'status', 'operator': 'IN', 'value': []}]}

    with assert_raises(
        expected_exception=IntegrityError,
        match='BodyToCriteriaConverter filter <<<filters\\[0\\]>>> expects at least one value for IN operators.',
    ):
        BodyToCriteriaConverter.convert(
            body=body,
            check_field_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
        )


@mark.unit_testing
def test_body_to_criteria_converter_with_invalid_orders_type() -> None:
    """
    Test BodyToCriteriaConverter class with invalid orders type.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match='BodyToCriteriaConverter orders <<<invalid>>> must be a list. Got <<<str>>> type.',
    ):
        BodyToCriteriaConverter.convert(
            body={'orders': 'invalid'},
            check_field_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
        )


@mark.unit_testing
def test_body_to_criteria_converter_with_invalid_order_item_type() -> None:
    """
    Test BodyToCriteriaConverter class with an invalid order item type.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match='BodyToCriteriaConverter orders\\[0\\] <<<invalid>>> must be a mapping. Got <<<str>>> type.',
    ):
        BodyToCriteriaConverter.convert(
            body={'orders': ['invalid']},
            check_field_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
        )


@mark.unit_testing
def test_body_to_criteria_converter_with_missing_order_field() -> None:
    """
    Test BodyToCriteriaConverter class with missing order field.
    """
    body = {'orders': [{'direction': 'ASC'}]}

    with assert_raises(
        expected_exception=IntegrityError,
        match='BodyToCriteriaConverter orders\\[0\\] has missing keys <<<field>>>.',
    ):
        BodyToCriteriaConverter.convert(
            body=body,
            check_field_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
        )


@mark.unit_testing
def test_body_to_criteria_converter_with_extra_order_key() -> None:
    """
    Test BodyToCriteriaConverter class with extra order key.
    """
    body = {'orders': [{'field': 'name', 'direction': 'ASC', 'extra': True}]}

    with assert_raises(
        expected_exception=IntegrityError,
        match='BodyToCriteriaConverter orders\\[0\\] has unsupported keys <<<extra>>>.',
    ):
        BodyToCriteriaConverter.convert(
            body=body,
            check_field_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
        )


@mark.unit_testing
def test_body_to_criteria_converter_with_unsupported_order_direction() -> None:
    """
    Test BodyToCriteriaConverter class with unsupported order direction.
    """
    body = {'orders': [{'field': 'name', 'direction': 'UNKNOWN'}]}

    with assert_raises(
        expected_exception=IntegrityError,
        match='BodyToCriteriaConverter order <<<orders\\[0\\]>>> has unsupported direction <<<UNKNOWN>>>.',
    ):
        BodyToCriteriaConverter.convert(
            body=body,
            check_field_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
        )


@mark.unit_testing
def test_body_to_criteria_converter_with_invalid_order_direction_type() -> None:
    """
    Test BodyToCriteriaConverter class with invalid order direction type.
    """
    body = {'orders': [{'field': 'name', 'direction': 1}]}

    with assert_raises(
        expected_exception=IntegrityError,
        match='BodyToCriteriaConverter order <<<orders\\[0\\]>>> has unsupported direction <<<1>>>.',
    ):
        BodyToCriteriaConverter.convert(
            body=body,
            check_field_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
        )


@mark.unit_testing
def test_body_to_criteria_converter_with_invalid_field() -> None:
    """
    Test BodyToCriteriaConverter class with invalid field validation.
    """
    body = {'filters': [{'field': 'invalid', 'operator': 'EQUAL', 'value': 'Doe'}]}

    with assert_raises(
        expected_exception=InvalidColumnError,
        match='Invalid column specified <<<invalid>>>. Valid columns are <<<name>>>.',
    ):
        BodyToCriteriaConverter.convert(
            body=body,
            check_field_injection=True,
            valid_fields=['name'],
            check_operator_injection=False,
            check_direction_injection=False,
        )


@mark.unit_testing
def test_body_to_criteria_converter_with_invalid_order_field() -> None:
    """
    Test BodyToCriteriaConverter class with invalid order field validation.
    """
    body = {'orders': [{'field': 'invalid', 'direction': 'ASC'}]}

    with assert_raises(
        expected_exception=InvalidColumnError,
        match='Invalid column specified <<<invalid>>>. Valid columns are <<<name>>>.',
    ):
        BodyToCriteriaConverter.convert(
            body=body,
            check_field_injection=True,
            valid_fields=['name'],
            check_operator_injection=False,
            check_direction_injection=False,
        )


@mark.unit_testing
def test_body_to_criteria_converter_with_invalid_operator_validation() -> None:
    """
    Test BodyToCriteriaConverter class with invalid operator validation.
    """
    body = {'filters': [{'field': 'name', 'operator': 'EQUAL', 'value': 'Doe'}]}

    with assert_raises(
        expected_exception=InvalidOperatorError,
        match='Invalid operator specified <<<EQUAL>>>. Valid operators are <<<GREATER>>>.',
    ):
        BodyToCriteriaConverter.convert(
            body=body,
            check_operator_injection=True,
            valid_operators=[Operator.GREATER],
            check_field_injection=False,
            check_direction_injection=False,
        )


@mark.unit_testing
def test_body_to_criteria_converter_with_invalid_direction_validation() -> None:
    """
    Test BodyToCriteriaConverter class with invalid direction validation.
    """
    body = {'orders': [{'field': 'name', 'direction': 'DESC'}]}

    with assert_raises(
        expected_exception=InvalidDirectionError,
        match='Invalid direction specified <<<DESC>>>. Valid directions are <<<ASC>>>.',
    ):
        BodyToCriteriaConverter.convert(
            body=body,
            check_direction_injection=True,
            valid_directions=[Direction.ASC],
            check_field_injection=False,
            check_operator_injection=False,
        )


@mark.unit_testing
def test_body_to_criteria_converter_with_page_size_bounds_exceeded() -> None:
    """
    Test BodyToCriteriaConverter class with page_size bounds exceeded.
    """
    body = {'page_size': 50000, 'page_number': 1}

    with assert_raises(
        expected_exception=PaginationBoundsError,
        match='Pagination <<<page_size>>> <<<50000>>> exceeds maximum allowed value <<<10000>>>.',
    ):
        BodyToCriteriaConverter.convert(
            body=body,
            check_pagination_bounds=True,
            max_page_size=10000,
            check_field_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
        )


@mark.unit_testing
def test_body_to_criteria_converter_with_page_number_bounds_exceeded() -> None:
    """
    Test BodyToCriteriaConverter class with page_number bounds exceeded.
    """
    body = {'page_size': 10, 'page_number': 2000000}

    with assert_raises(
        expected_exception=PaginationBoundsError,
        match='Pagination <<<page_number>>> <<<2000000>>> exceeds maximum allowed value <<<1000000>>>.',
    ):
        BodyToCriteriaConverter.convert(
            body=body,
            check_pagination_bounds=True,
            max_page_number=1000000,
            check_field_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
        )


@mark.unit_testing
def test_body_to_criteria_converter_with_page_number_without_page_size() -> None:
    """
    Test BodyToCriteriaConverter class with page_number but no page_size.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match='Criteria page_number <<<2>>> cannot be provided without page_size.',
    ):
        BodyToCriteriaConverter.convert(
            body={'page_number': 2},
            check_field_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
        )


@mark.unit_testing
def test_body_to_criteria_converter_with_non_integer_page_size() -> None:
    """
    Test BodyToCriteriaConverter class with a non-integer page_size.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match='Criteria page_size <<<20>>> must be an integer.',
    ):
        BodyToCriteriaConverter.convert(
            body={'page_size': '20'},
            check_field_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
        )


@mark.unit_testing
def test_body_to_criteria_converter_rejects_too_many_filters() -> None:
    """
    Test body converter rejects filter lists above the configured maximum.
    """
    body = {
        'filters': [
            {'field': f'field_{index}', 'operator': 'EQUAL', 'value': index}
            for index in range(BodyToCriteriaConverter.DEFAULT_MAX_FILTERS + 1)
        ],
    }

    with assert_raises(
        expected_exception=IntegrityError,
        match='BodyToCriteriaConverter filters exceeds maximum limit',
    ):
        BodyToCriteriaConverter.convert(
            body=body,
            max_filters=BodyToCriteriaConverter.DEFAULT_MAX_FILTERS,
            check_field_injection=False,
            check_operator_injection=False,
            check_direction_injection=False,
        )


@mark.unit_testing
def test_body_to_criteria_converter_rejects_large_in_list() -> None:
    """
    Test body converter rejects IN lists above the configured maximum.
    """
    body = {
        'filters': [
            {
                'field': 'status',
                'operator': 'IN',
                'value': list(range(BodyToCriteriaConverter.DEFAULT_MAX_IN_VALUES + 1)),
            },
        ],
    }

    with assert_raises(
        expected_exception=IntegrityError,
        match='IN values for filter',
    ):
        BodyToCriteriaConverter.convert(
            body=body,
            valid_fields=['status'],
            valid_operators=[Operator.IN],
        )


@mark.unit_testing
def test_body_to_criteria_converter_rejects_large_operator_allowlist() -> None:
    """
    Test body converter rejects explicit operator allowlists above the configured maximum.
    """
    operators = [Operator.EQUAL] * (BodyToCriteriaConverter.DEFAULT_MAX_OPERATOR_ALLOWLIST + 1)

    with assert_raises(
        expected_exception=IntegrityError,
        match='valid_operators exceeds maximum limit',
    ):
        BodyToCriteriaConverter.convert(
            body={'filters': [{'field': 'name', 'operator': 'EQUAL', 'value': 'Doe'}]},
            valid_fields=['name'],
            valid_operators=operators,
        )


@mark.unit_testing
def test_body_to_criteria_converter_export() -> None:
    """
    Test BodyToCriteriaConverter class export.
    """
    from criteria_pattern.converters import BodyToCriteriaConverter as ExportedBodyToCriteriaConverter

    assert ExportedBodyToCriteriaConverter is BodyToCriteriaConverter


@mark.unit_testing
def test_body_to_criteria_array_overlap_filters_with_overlaps() -> None:
    """
    Test body to criteria array overlap filters with overlaps.
    """
    criteria = BodyToCriteriaConverter.convert(
        body={'filters': [{'field': 'regions', 'operator': Operator.OVERLAPS.value, 'value': ['spain', 'andorra']}]},
        valid_fields=['regions'],
        valid_operators=[Operator.OVERLAPS],
    )

    assert criteria.filters[0].field == 'regions'
    assert criteria.filters[0].operator == Operator.OVERLAPS
    assert criteria.filters[0].value == ['spain', 'andorra']


@mark.unit_testing
def test_body_to_criteria_array_overlap_filters_with_not_overlaps() -> None:
    """
    Test body to criteria array overlap filters with not overlaps.
    """
    criteria = BodyToCriteriaConverter.convert(
        body={
            'filters': [{'field': 'regions', 'operator': Operator.NOT_OVERLAPS.value, 'value': ['spain', 'andorra']}]
        },
        valid_fields=['regions'],
        valid_operators=[Operator.NOT_OVERLAPS],
    )

    assert criteria.filters[0].field == 'regions'
    assert criteria.filters[0].operator == Operator.NOT_OVERLAPS
    assert criteria.filters[0].value == ['spain', 'andorra']


@mark.unit_testing
def test_body_to_criteria_array_overlap_rejects_mixed_values_and_limits_with_overlaps() -> None:
    """
    Test body to criteria array overlap rejects mixed values and limits with overlaps.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^OVERLAPS and NOT_OVERLAPS require values of one supported scalar type\.$',
    ):
        BodyToCriteriaConverter.convert(
            body={'filters': [{'field': 'regions', 'operator': Operator.OVERLAPS.value, 'value': ['spain', 1]}]},
            valid_fields=['regions'],
            valid_operators=[Operator.OVERLAPS],
        )

    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^BodyToCriteriaConverter IN values for filter <<<filters\[0\]>>> exceeds maximum limit of <<<1>>>\.$',
    ):
        BodyToCriteriaConverter.convert(
            body={
                'filters': [{'field': 'regions', 'operator': Operator.OVERLAPS.value, 'value': ['spain', 'andorra']}]
            },
            valid_fields=['regions'],
            valid_operators=[Operator.OVERLAPS],
            max_in_values=1,
        )


@mark.unit_testing
def test_body_to_criteria_array_overlap_rejects_mixed_values_and_limits_with_not_overlaps() -> None:
    """
    Test body to criteria array overlap rejects mixed values and limits with not overlaps.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^OVERLAPS and NOT_OVERLAPS require values of one supported scalar type\.$',
    ):
        BodyToCriteriaConverter.convert(
            body={'filters': [{'field': 'regions', 'operator': Operator.NOT_OVERLAPS.value, 'value': ['spain', 1]}]},
            valid_fields=['regions'],
            valid_operators=[Operator.NOT_OVERLAPS],
        )

    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^BodyToCriteriaConverter IN values for filter <<<filters\[0\]>>> exceeds maximum limit of <<<1>>>\.$',
    ):
        BodyToCriteriaConverter.convert(
            body={
                'filters': [
                    {'field': 'regions', 'operator': Operator.NOT_OVERLAPS.value, 'value': ['spain', 'andorra']}
                ]
            },
            valid_fields=['regions'],
            valid_operators=[Operator.NOT_OVERLAPS],
            max_in_values=1,
        )


@mark.unit_testing
def test_body_overlap_validation_rejects_empty_list() -> None:
    """
    Test BodyToCriteriaConverter overlap validation rejects a empty list.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^OVERLAPS and NOT_OVERLAPS require a non-empty list of values\.$',
    ):
        BodyToCriteriaConverter._validate_overlap_values(value=[])


@mark.unit_testing
def test_body_overlap_validation_rejects_non_list() -> None:
    """
    Test BodyToCriteriaConverter overlap validation rejects a non list.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^OVERLAPS and NOT_OVERLAPS require a non-empty list of values\.$',
    ):
        BodyToCriteriaConverter._validate_overlap_values(value='spain')


@mark.unit_testing
def test_body_overlap_rejects_non_finite_values() -> None:
    """
    Test BodyToCriteriaConverter rejects non-finite overlap values.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^OVERLAPS and NOT_OVERLAPS require finite numeric values\.$',
    ):
        BodyToCriteriaConverter.convert(
            body={'filters': [{'field': 'regions', 'operator': 'OVERLAPS', 'value': [float('inf')]}]},
            valid_fields=['regions'],
            valid_operators=[Operator.OVERLAPS],
        )


@mark.unit_testing
def test_nested_where_filters_and_pagination_in_sqlite() -> None:
    """
    Test nested AND, OR, and NOT filters with ordering and pagination in SQLite SQL.
    """
    criteria = BodyToCriteriaConverter.convert(
        body={
            'where': {
                'and': [
                    {'field': 'state', 'operator': 'eq', 'value': 'ACTIVE'},
                    {
                        'or': [
                            {'field': 'role', 'operator': 'EQUAL', 'value': 'ADMIN'},
                            {'not': {'field': 'role', 'operator': 'EQUAL', 'value': 'GUEST'}},
                        ]
                    },
                ]
            },
            'orders': [{'field': 'identifier', 'direction': 'DESC'}],
            'page_size': 1,
            'page_number': 2,
        },
        fields_mapping={'state': 'status'},
        valid_fields=['status', 'role', 'identifier'],
        valid_operators=[Operator.EQUAL],
        valid_directions=[Direction.DESC],
    )
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=criteria,
        table='devices',
        valid_columns=['status', 'role', 'identifier'],
        valid_operators=[Operator.EQUAL],
        valid_directions=[Direction.DESC],
    )

    assert query == (
        'SELECT * FROM "devices" WHERE ("status" = :parameter_0 '
        'AND ("role" = :parameter_1 OR NOT ("role" = :parameter_2))) '
        'ORDER BY "identifier" DESC LIMIT :limit_3 OFFSET :offset_4;'
    )
    assert parameters == {
        'parameter_0': 'ACTIVE',
        'parameter_1': 'ADMIN',
        'parameter_2': 'GUEST',
        'limit_3': 1,
        'offset_4': 1,
    }


@mark.unit_testing
def test_nested_single_filter_and_custom_operator_mapping() -> None:
    """
    Test a single nested filter with mapped field and operator aliases.
    """
    criteria = BodyToCriteriaConverter.convert(
        body={'where': {'field': 'external', 'operator': 'after', 'value': 12}},
        fields_mapping={'external': 'age'},
        operator_mapping={'after': Operator.GREATER},
        valid_fields=['age'],
        valid_operators=[Operator.GREATER],
    )

    assert criteria.filters[0].field == 'age'
    assert criteria.filters[0].operator == Operator.GREATER
    assert criteria.filters[0].value == 12


@mark.unit_testing
def test_nested_where_postgresql_conversion_preserves_parameters() -> None:
    """
    Test that nested filter values remain bound parameters in PostgreSQL SQL.
    """
    value = "ADMIN' OR TRUE --"
    criteria = BodyToCriteriaConverter.convert(
        body={
            'where': {
                'or': [
                    {'field': 'role', 'operator': 'EQUAL', 'value': value},
                    {'field': 'role', 'operator': 'EQUAL', 'value': 'OWNER'},
                ]
            }
        },
        valid_fields=['role'],
        valid_operators=[Operator.EQUAL],
    )
    query, parameters = CriteriaToPostgresqlConverter.convert(
        criteria=criteria,
        table='devices',
        valid_columns=['role'],
        valid_operators=[Operator.EQUAL],
    )

    assert query == 'SELECT * FROM "devices" WHERE ("role" = %(parameter_0)s OR "role" = %(parameter_1)s);'
    assert parameters == {'parameter_0': value, 'parameter_1': 'OWNER'}


@mark.unit_testing
def test_nested_where_rejects_null_expression() -> None:
    """
    Test that a null where expression is rejected.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^BodyToCriteriaConverter where must be a mapping\. Got <<<NoneType>>> type\.$',
    ):
        BodyToCriteriaConverter.convert(body={'where': None})


@mark.unit_testing
def test_nested_where_rejects_list_expression() -> None:
    """
    Test that a list is not accepted as a where expression.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^BodyToCriteriaConverter where must be a mapping\. Got <<<list>>> type\.$',
    ):
        BodyToCriteriaConverter.convert(body={'where': []})


@mark.unit_testing
def test_nested_where_rejects_empty_expression() -> None:
    """
    Test that an empty where expression is rejected.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^BodyToCriteriaConverter where has missing keys <<<field, operator>>>\.$',
    ):
        BodyToCriteriaConverter.convert(body={'where': {}})


@mark.unit_testing
def test_nested_where_rejects_empty_and_group() -> None:
    """
    Test that an AND group cannot be empty.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^BodyToCriteriaConverter where\.and must contain a list of at least two expressions\.$',
    ):
        BodyToCriteriaConverter.convert(body={'where': {'and': []}})


@mark.unit_testing
def test_nested_where_rejects_single_or_child() -> None:
    """
    Test that an OR group requires at least two expressions.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^BodyToCriteriaConverter where\.or must contain a list of at least two expressions\.$',
    ):
        BodyToCriteriaConverter.convert(body={'where': {'or': [1]}})


@mark.unit_testing
def test_nested_where_rejects_non_list_or_group() -> None:
    """
    Test that an OR group must contain a list.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^BodyToCriteriaConverter where\.or must contain a list of at least two expressions\.$',
    ):
        BodyToCriteriaConverter.convert(body={'where': {'or': 'bad'}})


@mark.unit_testing
def test_nested_where_rejects_null_not_child() -> None:
    """
    Test that a NOT group cannot contain a null expression.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^BodyToCriteriaConverter where\.not must be a mapping\. Got <<<NoneType>>> type\.$',
    ):
        BodyToCriteriaConverter.convert(body={'where': {'not': None}})


@mark.unit_testing
def test_nested_where_rejects_multiple_group_keys() -> None:
    """
    Test that a group cannot contain both AND and OR keys.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^BodyToCriteriaConverter where groups must contain exactly one group key\.$',
    ):
        BodyToCriteriaConverter.convert(body={'where': {'and': [], 'or': []}})


@mark.unit_testing
def test_nested_where_rejects_group_with_filter_key() -> None:
    """
    Test that a group cannot also contain a filter key.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^BodyToCriteriaConverter where groups must contain exactly one group key\.$',
    ):
        BodyToCriteriaConverter.convert(body={'where': {'not': {}, 'field': 'status'}})


@mark.unit_testing
def test_nested_where_rejects_missing_filter_value() -> None:
    """
    Test that a filter leaf requires a value for equality.
    """
    with assert_raises(
        expected_exception=IntegrityError, match=r'^BodyToCriteriaConverter filter <<<where>>> has missing value\.$'
    ):
        BodyToCriteriaConverter.convert(body={'where': {'field': 'status', 'operator': 'EQUAL'}})


def _assert_nested_where_error_path(*, leaf: object, message: str, max_in_values: int = 2) -> None:
    """
    Assert that a nested expression error identifies the failing request path.
    """
    with assert_raises(expected_exception=IntegrityError, match=rf'where\.and\[1\]\.not.*{escape(message)}'):
        BodyToCriteriaConverter.convert(
            body={
                'where': {
                    'and': [
                        {'field': 'status', 'operator': 'EQUAL', 'value': 'ACTIVE'},
                        {'not': leaf},
                    ]
                }
            },
            max_in_values=max_in_values,
        )


@mark.unit_testing
def test_nested_where_missing_operator_error_identifies_path() -> None:
    """
    Test that a missing operator error identifies the nested filter.
    """
    _assert_nested_where_error_path(leaf={'field': 'status'}, message='missing keys')


@mark.unit_testing
def test_nested_where_invalid_operator_error_identifies_path() -> None:
    """
    Test that an unsupported operator error identifies the nested filter.
    """
    _assert_nested_where_error_path(
        leaf={'field': 'status', 'operator': 'INVALID', 'value': 1}, message='unsupported operator'
    )


@mark.unit_testing
def test_nested_where_missing_value_error_identifies_path() -> None:
    """
    Test that a missing value error identifies the nested filter.
    """
    _assert_nested_where_error_path(leaf={'field': 'status', 'operator': 'EQUAL'}, message='missing value')


@mark.unit_testing
def test_nested_where_invalid_between_error_identifies_path() -> None:
    """
    Test that an invalid BETWEEN value error identifies the nested filter.
    """
    _assert_nested_where_error_path(
        leaf={'field': 'status', 'operator': 'BETWEEN', 'value': [1]}, message='exactly two values'
    )


@mark.unit_testing
def test_nested_where_empty_in_error_identifies_path() -> None:
    """
    Test that an empty IN value error identifies the nested filter.
    """
    _assert_nested_where_error_path(
        leaf={'field': 'status', 'operator': 'IN', 'value': []}, message='at least one value'
    )


@mark.unit_testing
def test_nested_where_large_in_error_identifies_path() -> None:
    """
    Test that an oversized IN value error identifies the nested filter.
    """
    _assert_nested_where_error_path(
        leaf={'field': 'status', 'operator': 'IN', 'value': [1, 2]},
        message='exceeds maximum limit',
        max_in_values=1,
    )


@mark.unit_testing
def test_nested_where_empty_field_error_identifies_path() -> None:
    """
    Test that an empty field error identifies the nested filter.
    """
    _assert_nested_where_error_path(leaf={'field': '', 'operator': 'EQUAL', 'value': 1}, message='empty string')


@mark.unit_testing
def test_nested_where_invalid_overlap_error_identifies_path() -> None:
    """
    Test that an invalid OVERLAPS value error identifies the nested filter.
    """
    _assert_nested_where_error_path(
        leaf={'field': 'status', 'operator': 'OVERLAPS', 'value': [1, 'x']}, message='one supported scalar type'
    )


@mark.unit_testing
def test_nested_where_invalid_node_error_identifies_path() -> None:
    """
    Test that an invalid node error identifies the nested expression.
    """
    _assert_nested_where_error_path(leaf=None, message='must be a mapping')


@mark.unit_testing
def test_nested_where_empty_group_error_identifies_path() -> None:
    """
    Test that an empty OR group error identifies the nested expression.
    """
    _assert_nested_where_error_path(leaf={'or': []}, message='at least two expressions')


@mark.unit_testing
def test_flat_filter_error_retains_request_path() -> None:
    """
    Test that flat filter errors retain their existing filters[index] path.
    """
    with assert_raises(expected_exception=IntegrityError, match=r'filters\[0\].*missing value'):
        BodyToCriteriaConverter.convert(body={'filters': [{'field': 'status', 'operator': 'EQUAL'}]})


@mark.unit_testing
def test_nested_where_invalid_node_does_not_echo_its_contents() -> None:
    """
    Test that invalid nested node errors report the type without echoing submitted values.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^BodyToCriteriaConverter where\.not must be a mapping\. Got <<<list>>> type\.$',
    ) as error:
        BodyToCriteriaConverter.convert(
            body={'where': {'not': [{'field': 'status', 'operator': 'EQUAL', 'value': 'sensitive-input'}]}}
        )

    assert 'sensitive-input' not in str(error.value)


@mark.unit_testing
def test_flat_filter_model_error_is_unchanged() -> None:
    """
    Test that flat filters preserve the existing value object validation error.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'Filter field <<<>>> is an empty string\. Only non-empty strings are allowed\.$',
    ) as error:
        BodyToCriteriaConverter.convert(body={'filters': [{'field': '', 'operator': 'EQUAL', 'value': 1}]})

    assert 'BodyToCriteriaConverter' not in str(error.value)


@mark.unit_testing
def test_nested_where_rejects_flat_filters_together() -> None:
    """
    Test that a body cannot contain both flat filters and a nested expression.
    """
    with assert_raises(expected_exception=IntegrityError, match='cannot contain both filters and where'):
        BodyToCriteriaConverter.convert(body={'filters': [], 'where': {'field': 'a', 'operator': 'eq', 'value': 1}})


@mark.unit_testing
def test_nested_where_validates_all_leaves_and_orders() -> None:
    """
    Test that nested leaves and orders respect the field, operator, and direction allowlists.
    """
    where = {
        'or': [
            {'field': 'status', 'operator': 'EQUAL', 'value': 'ACTIVE'},
            {'not': {'field': 'role', 'operator': 'CONTAINS', 'value': 'ADMIN'}},
        ]
    }
    with assert_raises(
        expected_exception=InvalidColumnError,
        match=r'^Invalid column specified <<<role>>>\. Valid columns are <<<status>>>\.$',
    ):
        BodyToCriteriaConverter.convert(body={'where': where}, valid_fields=['status'], valid_operators=list(Operator))
    with assert_raises(
        expected_exception=InvalidOperatorError,
        match=r'^Invalid operator specified <<<CONTAINS>>>\. Valid operators are <<<EQUAL>>>\.$',
    ):
        BodyToCriteriaConverter.convert(
            body={'where': where}, valid_fields=['status', 'role'], valid_operators=[Operator.EQUAL]
        )
    with assert_raises(
        expected_exception=InvalidDirectionError,
        match=r'^Invalid direction specified <<<DESC>>>\. Valid directions are <<<>>>\.$',
    ):
        BodyToCriteriaConverter.convert(
            body={'where': where, 'orders': [{'field': 'status', 'direction': 'DESC'}]},
            valid_fields=['status', 'role'],
            valid_operators=[Operator.EQUAL, Operator.CONTAINS],
        )


@mark.unit_testing
def test_nested_where_respects_filter_and_list_limits() -> None:
    """
    Test filter-count and list-value limits across nested expressions.
    """
    with assert_raises(expected_exception=IntegrityError, match='filters exceeds maximum limit'):
        BodyToCriteriaConverter.convert(
            body={
                'where': {
                    'or': [
                        {'field': 'a', 'operator': 'EQUAL', 'value': 1},
                        {'not': {'field': 'b', 'operator': 'EQUAL', 'value': 2}},
                    ]
                }
            },
            max_filters=1,
        )
    with assert_raises(expected_exception=IntegrityError, match='IN values'):
        BodyToCriteriaConverter.convert(
            body={'where': {'not': {'field': 'a', 'operator': 'IN', 'value': [1, 2]}}},
            max_in_values=1,
        )


@mark.unit_testing
def test_nested_where_depth_limits_input_and_generated_tree() -> None:
    """
    Test depth limits on request nesting and the generated criteria tree.
    """
    leaf = {'field': 'a', 'operator': 'EQUAL', 'value': 1}

    with assert_raises(expected_exception=IntegrityError, match='maximum criteria depth'):
        BodyToCriteriaConverter.convert(body={'where': {'not': {'not': leaf}}}, max_criteria_depth=1)
    with assert_raises(expected_exception=IntegrityError, match='maximum criteria depth'):
        BodyToCriteriaConverter.convert(body={'where': {'or': [leaf, leaf, leaf]}}, max_criteria_depth=1)
    with assert_raises(expected_exception=IntegrityError, match='maximum criteria depth'):
        BodyToCriteriaConverter.convert(body={'where': {'not': {'or': [leaf, leaf, leaf]}}}, max_criteria_depth=2)
    with assert_raises(expected_exception=IntegrityError, match='maximum criteria depth'):
        BodyToCriteriaConverter.convert(body={'where': {'not': leaf}, 'page_size': 1}, max_criteria_depth=1)


@mark.unit_testing
def test_nested_where_balances_large_groups() -> None:
    """
    Test that large nested groups fit within the SQL converter's default depth limit.
    """
    criteria = BodyToCriteriaConverter.convert(
        body={'where': {'or': [{'field': 'a', 'operator': 'EQUAL', 'value': i} for i in range(100)]}},
        valid_fields=['a'],
        valid_operators=[Operator.EQUAL],
    )
    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=criteria,
        table='devices',
        valid_columns=['a'],
        valid_operators=[Operator.EQUAL],
    )

    assert query.count(' OR ') == 99
    assert len(parameters) == 100


@mark.unit_testing
def test_body_to_criteria_converter_maps_field_references_in_flat_filters() -> None:
    """
    Test BodyToCriteriaConverter class with mapped field references in flat filters.
    """
    body = {'filters': [{'field': 'completedDatetime', 'operator': 'GREATER', 'value': {'field': 'deadlineDatetime'}}]}
    criteria = BodyToCriteriaConverter.convert(
        body=body,
        allow_field_references=True,
        fields_mapping={'completedDatetime': 'completed_datetime', 'deadlineDatetime': 'deadline_datetime'},
        valid_fields=['completed_datetime', 'deadline_datetime'],
        valid_operators=[Operator.GREATER],
    )

    expected = Criteria(
        filters=[
            Filter(
                field='completed_datetime', operator=Operator.GREATER, value=FieldReference(field='deadline_datetime')
            )
        ]
    )

    assert criteria == expected


@mark.unit_testing
def test_body_to_criteria_converter_maps_field_references_in_nested_filters() -> None:
    """
    Test BodyToCriteriaConverter class with mapped field references in nested filters.
    """
    expression = {'field': 'completedDatetime', 'operator': 'GREATER', 'value': {'field': 'deadlineDatetime'}}
    criteria = BodyToCriteriaConverter.convert(
        body={'where': {'not': {'not': expression}}},
        allow_field_references=True,
        fields_mapping={'completedDatetime': 'completed_datetime', 'deadlineDatetime': 'deadline_datetime'},
        valid_fields=['completed_datetime', 'deadline_datetime'],
        valid_operators=[Operator.GREATER],
    )

    expected = Criteria(
        filters=[
            Filter(
                field='completed_datetime', operator=Operator.GREATER, value=FieldReference(field='deadline_datetime')
            )
        ]
    )

    assert criteria == ~~expected


@mark.unit_testing
def test_body_to_criteria_converter_rejects_a_forbidden_reference_in_a_nested_filter() -> None:
    """
    Test BodyToCriteriaConverter class with a nested reference outside the mapped field allowlist.
    """
    body = {
        'where': {
            'and': [
                {'field': 'status', 'operator': 'EQUAL', 'value': 'done'},
                {'field': 'completedDatetime', 'operator': 'GREATER', 'value': {'field': 'deadlineDatetime'}},
            ],
        },
    }

    with assert_raises(
        expected_exception=InvalidColumnError,
        match=r'^Invalid column specified <<<deadline_datetime>>>\. Valid columns are <<<status, completed_datetime, deadlineDatetime>>>\.$',  # noqa: E501
    ):
        BodyToCriteriaConverter.convert(
            body=body,
            allow_field_references=True,
            fields_mapping={'completedDatetime': 'completed_datetime', 'deadlineDatetime': 'deadline_datetime'},
            valid_fields=['status', 'completed_datetime', 'deadlineDatetime'],
            valid_operators=[Operator.EQUAL, Operator.GREATER],
        )


@mark.unit_testing
def test_body_to_criteria_converter_preserves_a_reference_shaped_dictionary_by_default() -> None:
    """
    Test BodyToCriteriaConverter class with a literal dictionary when field references are disabled.
    """
    value = {'field': 'deadlineDatetime'}

    criteria = BodyToCriteriaConverter.convert(
        body={'filters': [{'field': 'value', 'operator': 'EQUAL', 'value': value}]},
        valid_fields=['value'],
        valid_operators=[Operator.EQUAL],
    )

    expected = Criteria(filters=[Filter(field='value', operator=Operator.EQUAL, value=value)])

    assert criteria == expected


@mark.unit_testing
def test_body_to_criteria_converter_preserves_a_string_when_field_references_are_enabled() -> None:
    """
    Test BodyToCriteriaConverter class with a literal string when field references are enabled.
    """
    criteria = BodyToCriteriaConverter.convert(
        body={'filters': [{'field': 'value', 'operator': 'EQUAL', 'value': 'deadlineDatetime'}]},
        allow_field_references=True,
        valid_fields=['value'],
        valid_operators=[Operator.EQUAL],
    )

    expected = Criteria(filters=[Filter(field='value', operator=Operator.EQUAL, value='deadlineDatetime')])

    assert criteria == expected


@mark.unit_testing
def test_body_to_criteria_converter_preserves_a_dictionary_with_additional_keys() -> None:
    """
    Test BodyToCriteriaConverter class with a dictionary containing keys other than field.
    """
    value = {'field': 'deadlineDatetime', 'format': 'iso'}

    criteria = BodyToCriteriaConverter.convert(
        body={'filters': [{'field': 'value', 'operator': 'EQUAL', 'value': value}]},
        allow_field_references=True,
        valid_fields=['value'],
        valid_operators=[Operator.EQUAL],
    )

    expected = Criteria(filters=[Filter(field='value', operator=Operator.EQUAL, value=value)])

    assert criteria == expected


@mark.unit_testing
def test_body_to_criteria_converter_preserves_a_list_literal_for_equality() -> None:
    """
    Test BodyToCriteriaConverter class with a list of literal dictionaries for EQUAL.
    """
    value = [{'field': 'deadlineDatetime'}]

    criteria = BodyToCriteriaConverter.convert(
        body={'filters': [{'field': 'value', 'operator': 'EQUAL', 'value': value}]},
        allow_field_references=True,
        valid_fields=['value'],
        valid_operators=[Operator.EQUAL],
    )

    expected = Criteria(filters=[Filter(field='value', operator=Operator.EQUAL, value=value)])

    assert criteria == expected


@mark.unit_testing
def test_body_to_criteria_converter_preserves_literal_membership_values() -> None:
    """
    Test BodyToCriteriaConverter class with literal membership values when field references are enabled.
    """
    criteria = BodyToCriteriaConverter.convert(
        body={'filters': [{'field': 'status', 'operator': 'IN', 'value': ['open', 'pending']}]},
        allow_field_references=True,
        valid_fields=['status'],
        valid_operators=[Operator.IN],
    )

    expected = Criteria(filters=[Filter(field='status', operator=Operator.IN, value=['open', 'pending'])])

    assert criteria == expected


@mark.unit_testing
def test_body_to_criteria_converter_preserves_literal_range_bounds() -> None:
    """
    Test BodyToCriteriaConverter class with literal range bounds when field references are enabled.
    """
    criteria = BodyToCriteriaConverter.convert(
        body={'filters': [{'field': 'points', 'operator': 'BETWEEN', 'value': [10, 20]}]},
        allow_field_references=True,
        valid_fields=['points'],
        valid_operators=[Operator.BETWEEN],
    )

    expected = Criteria(filters=[Filter(field='points', operator=Operator.BETWEEN, value=[10, 20])])

    assert criteria == expected


@mark.unit_testing
def test_body_to_criteria_converter_rejects_a_reference_for_a_null_check() -> None:
    """
    Test BodyToCriteriaConverter class raises IntegrityError for a field reference in a null check.
    """
    body = {
        'where': {'not': {'field': 'completed_datetime', 'operator': 'IS_NULL', 'value': {'field': 'due_datetime'}}}
    }

    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^BodyToCriteriaConverter filter <<<where\.not>>>: Operator <<<IS_NULL>>> does not support a FieldReference value\.$',  # noqa: E501
    ):
        BodyToCriteriaConverter.convert(body=body, allow_field_references=True)


@mark.unit_testing
def test_body_to_criteria_converter_checks_the_operator_allowlist_for_field_references() -> None:
    """
    Test BodyToCriteriaConverter class raises InvalidOperatorError for a disallowed field comparison operator.
    """
    body = {'filters': [{'field': 'completed_datetime', 'operator': 'GREATER', 'value': {'field': 'due_datetime'}}]}

    with assert_raises(
        expected_exception=InvalidOperatorError,
        match=r'^Invalid operator specified <<<GREATER>>>\. Valid operators are <<<EQUAL>>>\.$',
    ):
        BodyToCriteriaConverter.convert(
            body=body,
            allow_field_references=True,
            valid_fields=['completed_datetime', 'due_datetime'],
            valid_operators=[Operator.EQUAL],
        )


@mark.unit_testing
def test_body_to_criteria_converter_accepts_a_reference_in_a_between_range() -> None:
    """
    Test BodyToCriteriaConverter class with a mapped field reference as a BETWEEN bound.
    """
    criteria = BodyToCriteriaConverter.convert(
        body={'filters': [{'field': 'points', 'operator': 'BETWEEN', 'value': [10, {'field': 'maxPoints'}]}]},
        allow_field_references=True,
        fields_mapping={'maxPoints': 'maximum'},
        valid_fields=['points', 'maximum'],
        valid_operators=[Operator.BETWEEN],
    )

    expected = Criteria(
        filters=[Filter(field='points', operator=Operator.BETWEEN, value=[10, FieldReference(field='maximum')])]
    )

    assert criteria == expected


@mark.unit_testing
def test_body_to_criteria_converter_accepts_a_reference_in_a_not_between_range() -> None:
    """
    Test BodyToCriteriaConverter class with a mapped field reference as a NOT_BETWEEN bound.
    """
    criteria = BodyToCriteriaConverter.convert(
        body={'filters': [{'field': 'points', 'operator': 'NOT_BETWEEN', 'value': [10, {'field': 'maxPoints'}]}]},
        allow_field_references=True,
        fields_mapping={'maxPoints': 'maximum'},
        valid_fields=['points', 'maximum'],
        valid_operators=[Operator.NOT_BETWEEN],
    )

    expected = Criteria(
        filters=[Filter(field='points', operator=Operator.NOT_BETWEEN, value=[10, FieldReference(field='maximum')])]
    )

    assert criteria == expected


@mark.unit_testing
def test_body_to_criteria_converter_accepts_a_reference_in_an_in_list() -> None:
    """
    Test BodyToCriteriaConverter class with a mapped field reference in an IN list.
    """
    criteria = BodyToCriteriaConverter.convert(
        body={'filters': [{'field': 'points', 'operator': 'IN', 'value': [10, {'field': 'targetPoints'}]}]},
        allow_field_references=True,
        fields_mapping={'targetPoints': 'target'},
        valid_fields=['points', 'target'],
        valid_operators=[Operator.IN],
    )

    expected = Criteria(
        filters=[Filter(field='points', operator=Operator.IN, value=[10, FieldReference(field='target')])]
    )

    assert criteria == expected


@mark.unit_testing
def test_body_to_criteria_converter_accepts_a_reference_in_a_not_in_list() -> None:
    """
    Test BodyToCriteriaConverter class with a mapped field reference in a NOT_IN list.
    """
    criteria = BodyToCriteriaConverter.convert(
        body={'filters': [{'field': 'points', 'operator': 'NOT_IN', 'value': [10, {'field': 'targetPoints'}]}]},
        allow_field_references=True,
        fields_mapping={'targetPoints': 'target'},
        valid_fields=['points', 'target'],
        valid_operators=[Operator.NOT_IN],
    )

    expected = Criteria(
        filters=[Filter(field='points', operator=Operator.NOT_IN, value=[10, FieldReference(field='target')])]
    )

    assert criteria == expected


@mark.unit_testing
def test_body_to_criteria_converter_rejects_a_forbidden_reference_in_a_nested_list() -> None:
    """
    Test BodyToCriteriaConverter class raises InvalidColumnError for a disallowed reference in an IN list.
    """
    body = {'where': {'not': {'field': 'points', 'operator': 'IN', 'value': [10, {'field': 'maxPoints'}]}}}

    with assert_raises(
        expected_exception=InvalidColumnError,
        match=r'^Invalid column specified <<<maximum>>>\. Valid columns are <<<points, maxPoints>>>\.$',
    ):
        BodyToCriteriaConverter.convert(
            body=body,
            allow_field_references=True,
            fields_mapping={'maxPoints': 'maximum'},
            valid_fields=['points', 'maxPoints'],
            valid_operators=[Operator.IN],
        )


@mark.unit_testing
def test_body_to_criteria_converter_accepts_a_single_reference_for_membership() -> None:
    """
    Test BodyToCriteriaConverter class with a field reference as the sole IN operand.
    """
    criteria = BodyToCriteriaConverter.convert(
        body={'filters': [{'field': 'points', 'operator': 'IN', 'value': {'field': 'target'}}]},
        allow_field_references=True,
        valid_fields=['points', 'target'],
        valid_operators=[Operator.IN],
    )

    expected = Criteria(filters=[Filter(field='points', operator=Operator.IN, value=FieldReference(field='target'))])

    assert criteria == expected


@mark.unit_testing
def test_body_to_criteria_converter_counts_a_single_reference_toward_the_membership_limit() -> None:
    """
    Test BodyToCriteriaConverter class raises IntegrityError when a single reference exceeds the IN limit.
    """
    body = {'filters': [{'field': 'points', 'operator': 'IN', 'value': {'field': 'target'}}]}

    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^BodyToCriteriaConverter IN values for filter <<<filters\[0\]>>> exceeds maximum limit of <<<0>>>\.$',
    ):
        BodyToCriteriaConverter.convert(body=body, allow_field_references=True, max_in_values=0)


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
def test_body_to_criteria_converter_field_rule_parses_value() -> None:
    """
    Test a field rule converts a scalar value with parse_value.
    """
    criteria = BodyToCriteriaConverter.convert(
        body={
            'filters': [{'field': 'identifier', 'operator': 'EQUAL', 'value': '3fa85f64-5717-4562-b3fc-2c963f66afa6'}]
        },
        valid_fields=['identifier'],
        valid_operators=[Operator.EQUAL],
        field_rules={'identifier': FilterFieldRule(operators={Operator.EQUAL}, parse_value=UUID)},
    )

    assert criteria.filters == [
        Filter(field='identifier', operator=Operator.EQUAL, value=UUID('3fa85f64-5717-4562-b3fc-2c963f66afa6'))
    ]


@mark.unit_testing
def test_body_to_criteria_converter_field_rule_parses_each_in_value() -> None:
    """
    Test a field rule parses every element of an IN value.
    """
    criteria = BodyToCriteriaConverter.convert(
        body={
            'filters': [
                {
                    'field': 'identifier',
                    'operator': 'IN',
                    'value': ['3fa85f64-5717-4562-b3fc-2c963f66afa6', '6fa459ea-ee8a-3ca4-894e-db77e160355e'],
                }
            ]
        },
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
def test_body_to_criteria_converter_field_rule_parses_each_between_value() -> None:
    """
    Test a field rule parses both bounds of a BETWEEN value.
    """
    criteria = BodyToCriteriaConverter.convert(
        body={'filters': [{'field': 'age', 'operator': 'BETWEEN', 'value': ['18', '65']}]},
        valid_fields=['age'],
        valid_operators=[Operator.BETWEEN],
        field_rules={'age': FilterFieldRule(operators={Operator.BETWEEN}, parse_value=int)},
    )

    assert criteria.filters == [Filter(field='age', operator=Operator.BETWEEN, value=[18, 65])]


@mark.unit_testing
def test_body_to_criteria_converter_field_rule_parses_each_overlap_value() -> None:
    """
    Test a field rule parses every element of an OVERLAPS value.
    """
    criteria = BodyToCriteriaConverter.convert(
        body={'filters': [{'field': 'tags', 'operator': 'OVERLAPS', 'value': ['red', 'blue']}]},
        valid_fields=['tags'],
        valid_operators=[Operator.OVERLAPS],
        field_rules={'tags': FilterFieldRule(operators={Operator.OVERLAPS}, parse_value=str.upper)},
    )

    assert criteria.filters == [Filter(field='tags', operator=Operator.OVERLAPS, value=['RED', 'BLUE'])]


@mark.unit_testing
def test_body_to_criteria_converter_field_rule_skips_parser_for_null_check() -> None:
    """
    Test a field rule does not call its parser for IS_NULL.
    """
    criteria = BodyToCriteriaConverter.convert(
        body={'filters': [{'field': 'deleted_at', 'operator': 'IS_NULL'}]},
        valid_fields=['deleted_at'],
        valid_operators=[Operator.IS_NULL],
        field_rules={
            'deleted_at': FilterFieldRule(operators={Operator.IS_NULL}, parse_value=_parser_must_not_be_called)
        },
    )

    assert criteria.filters == [Filter(field='deleted_at', operator=Operator.IS_NULL, value=None)]


@mark.unit_testing
def test_body_to_criteria_converter_field_rule_parses_each_not_in_value() -> None:
    """
    Test a field rule parses every element of a NOT_IN value.
    """
    criteria = BodyToCriteriaConverter.convert(
        body={'filters': [{'field': 'age', 'operator': 'NOT_IN', 'value': ['18', '65']}]},
        valid_fields=['age'],
        valid_operators=[Operator.NOT_IN],
        field_rules={'age': FilterFieldRule(operators={Operator.NOT_IN}, parse_value=int)},
    )

    assert criteria.filters == [Filter(field='age', operator=Operator.NOT_IN, value=[18, 65])]


@mark.unit_testing
def test_body_to_criteria_converter_field_rule_parses_each_not_between_value() -> None:
    """
    Test a field rule parses both bounds of a NOT_BETWEEN value.
    """
    criteria = BodyToCriteriaConverter.convert(
        body={'filters': [{'field': 'age', 'operator': 'NOT_BETWEEN', 'value': ['18', '65']}]},
        valid_fields=['age'],
        valid_operators=[Operator.NOT_BETWEEN],
        field_rules={'age': FilterFieldRule(operators={Operator.NOT_BETWEEN}, parse_value=int)},
    )

    assert criteria.filters == [Filter(field='age', operator=Operator.NOT_BETWEEN, value=[18, 65])]


@mark.unit_testing
def test_body_to_criteria_converter_field_rule_parses_each_not_overlap_value() -> None:
    """
    Test a field rule parses every element of a NOT_OVERLAPS value.
    """
    criteria = BodyToCriteriaConverter.convert(
        body={'filters': [{'field': 'tags', 'operator': 'NOT_OVERLAPS', 'value': ['red', 'blue']}]},
        valid_fields=['tags'],
        valid_operators=[Operator.NOT_OVERLAPS],
        field_rules={'tags': FilterFieldRule(operators={Operator.NOT_OVERLAPS}, parse_value=str.upper)},
    )

    assert criteria.filters == [Filter(field='tags', operator=Operator.NOT_OVERLAPS, value=['RED', 'BLUE'])]


@mark.unit_testing
def test_body_to_criteria_converter_field_rule_skips_parser_for_not_null_check() -> None:
    """
    Test a field rule does not call its parser for IS_NOT_NULL.
    """
    criteria = BodyToCriteriaConverter.convert(
        body={'filters': [{'field': 'deleted_at', 'operator': 'IS_NOT_NULL'}]},
        valid_fields=['deleted_at'],
        valid_operators=[Operator.IS_NOT_NULL],
        field_rules={
            'deleted_at': FilterFieldRule(operators={Operator.IS_NOT_NULL}, parse_value=_parser_must_not_be_called)
        },
    )

    assert criteria.filters == [Filter(field='deleted_at', operator=Operator.IS_NOT_NULL, value=None)]


@mark.unit_testing
def test_body_to_criteria_converter_field_rule_parses_value_with_ignore_case() -> None:
    """
    Test a field rule parses the value of a case-insensitive filter and keeps ignore_case.
    """
    criteria = BodyToCriteriaConverter.convert(
        body={'filters': [{'field': 'name', 'operator': 'EQUAL', 'value': 'abc', 'ignore_case': True}]},
        allow_ignore_case=True,
        valid_fields=['name'],
        valid_operators=[Operator.EQUAL],
        field_rules={'name': FilterFieldRule(operators={Operator.EQUAL}, parse_value=str.upper)},
    )

    assert criteria.filters == [Filter(field='name', operator=Operator.EQUAL, value='ABC', ignore_case=True)]


@mark.unit_testing
def test_body_to_criteria_converter_field_rule_skips_parser_for_field_reference() -> None:
    """
    Test a field rule does not parse a field reference value.
    """
    criteria = BodyToCriteriaConverter.convert(
        body={'filters': [{'field': 'updated_at', 'operator': 'GREATER', 'value': {'field': 'created_at'}}]},
        allow_field_references=True,
        valid_fields=['updated_at', 'created_at'],
        valid_operators=[Operator.GREATER],
        field_rules={
            'updated_at': FilterFieldRule(operators={Operator.GREATER}, parse_value=_parser_must_not_be_called)
        },
    )

    assert criteria.filters == [
        Filter(field='updated_at', operator=Operator.GREATER, value=FieldReference(field='created_at')),
    ]


@mark.unit_testing
def test_body_to_criteria_converter_field_rule_skips_parser_for_field_reference_list_items() -> None:
    """
    Test a field rule parses literal list items and leaves field reference items unchanged.
    """
    criteria = BodyToCriteriaConverter.convert(
        body={'filters': [{'field': 'score', 'operator': 'IN', 'value': ['10', {'field': 'target_score'}]}]},
        allow_field_references=True,
        valid_fields=['score', 'target_score'],
        valid_operators=[Operator.IN],
        field_rules={'score': FilterFieldRule(operators={Operator.IN}, parse_value=int)},
    )

    assert criteria.filters == [
        Filter(field='score', operator=Operator.IN, value=[10, FieldReference(field='target_score')]),
    ]


@mark.unit_testing
def test_body_to_criteria_converter_field_rule_applies_to_where_leaves() -> None:
    """
    Test field rules apply to every leaf of a nested where expression.
    """
    criteria = BodyToCriteriaConverter.convert(
        body={
            'where': {
                'or': [
                    {'field': 'identifier', 'operator': 'EQUAL', 'value': '3fa85f64-5717-4562-b3fc-2c963f66afa6'},
                    {'field': 'age', 'operator': 'BETWEEN', 'value': ['18', '65']},
                ],
            },
        },
        valid_fields=['identifier', 'age'],
        valid_operators=[Operator.EQUAL, Operator.BETWEEN],
        field_rules={
            'identifier': FilterFieldRule(operators={Operator.EQUAL}, parse_value=UUID),
            'age': FilterFieldRule(operators={Operator.BETWEEN}, parse_value=int),
        },
    )

    assert criteria.filters == [
        Filter(field='identifier', operator=Operator.EQUAL, value=UUID('3fa85f64-5717-4562-b3fc-2c963f66afa6')),
        Filter(field='age', operator=Operator.BETWEEN, value=[18, 65]),
    ]


@mark.unit_testing
def test_body_to_criteria_converter_field_rule_rejects_operator_not_in_rule() -> None:
    """
    Test a field rule rejects an operator it does not list, even when the endpoint allows it.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match='BodyToCriteriaConverter filter field <<<identifier>>> does not allow operator <<<CONTAINS>>>. Allowed operators are <<<EQUAL, IN>>>.',  # noqa: E501
    ):
        BodyToCriteriaConverter.convert(
            body={'filters': [{'field': 'identifier', 'operator': 'CONTAINS', 'value': 'abc'}]},
            valid_fields=['identifier'],
            valid_operators=[Operator.EQUAL, Operator.IN, Operator.CONTAINS],
            field_rules={'identifier': FilterFieldRule(operators={Operator.EQUAL, Operator.IN}, parse_value=UUID)},
        )


@mark.unit_testing
def test_body_to_criteria_converter_field_rule_requires_rule_for_every_field() -> None:
    """
    Test that configured field rules require a rule for every filter field.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match='BodyToCriteriaConverter filter field <<<hostname>>> has no field rule.',
    ):
        BodyToCriteriaConverter.convert(
            body={'filters': [{'field': 'hostname', 'operator': 'EQUAL', 'value': 'example.com'}]},
            valid_fields=['hostname', 'identifier'],
            valid_operators=[Operator.EQUAL],
            field_rules={'identifier': FilterFieldRule(operators={Operator.EQUAL})},
        )


@mark.unit_testing
def test_body_to_criteria_converter_field_rule_reports_invalid_value() -> None:
    """
    Test a value the field rule cannot parse raises IntegrityError with the field name.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match="BodyToCriteriaConverter filter field <<<age>>> has invalid value <<<x>>>: invalid literal for int\\(\\) with base 10: 'x'",  # noqa: E501
    ):
        BodyToCriteriaConverter.convert(
            body={'filters': [{'field': 'age', 'operator': 'BETWEEN', 'value': ['18', 'x']}]},
            valid_fields=['age'],
            valid_operators=[Operator.BETWEEN],
            field_rules={'age': FilterFieldRule(operators={Operator.BETWEEN}, parse_value=int)},
        )


@mark.unit_testing
def test_body_to_criteria_converter_field_rule_resolves_field_alias_before_lookup() -> None:
    """
    Test field rules are looked up by the mapped field name.
    """
    criteria = BodyToCriteriaConverter.convert(
        body={'filters': [{'field': 'id', 'operator': 'EQUAL', 'value': '3fa85f64-5717-4562-b3fc-2c963f66afa6'}]},
        fields_mapping={'id': 'identifier'},
        valid_fields=['identifier'],
        valid_operators=[Operator.EQUAL],
        field_rules={'identifier': FilterFieldRule(operators={Operator.EQUAL}, parse_value=UUID)},
    )

    assert criteria.filters == [
        Filter(field='identifier', operator=Operator.EQUAL, value=UUID('3fa85f64-5717-4562-b3fc-2c963f66afa6'))
    ]


@mark.unit_testing
def test_body_to_criteria_converter_field_rule_uses_value_object() -> None:
    """
    Test a value object class given as parse_value validates and normalizes each value.
    """
    criteria = BodyToCriteriaConverter.convert(
        body={'filters': [{'field': 'country', 'operator': 'IN', 'value': ['es', 'fr']}]},
        valid_fields=['country'],
        valid_operators=[Operator.IN],
        field_rules={'country': FilterFieldRule(operators={Operator.IN}, parse_value=_UppercaseCountryValueObject)},
    )

    assert criteria.filters == [Filter(field='country', operator=Operator.IN, value=['ES', 'FR'])]


@mark.unit_testing
def test_body_to_criteria_converter_field_rule_reports_value_object_error_with_converter_and_field() -> None:
    """
    Test a value object error names the converter and the field instead of the value object class.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match='BodyToCriteriaConverter filter field <<<country>>> has invalid value <<<e1>>>: BodyToCriteriaConverter country <<<e1>>> must be two letters.',  # noqa: E501
    ):
        BodyToCriteriaConverter.convert(
            body={'filters': [{'field': 'country', 'operator': 'EQUAL', 'value': 'e1'}]},
            valid_fields=['country'],
            valid_operators=[Operator.EQUAL],
            field_rules={'country': FilterFieldRule(operators={Operator.EQUAL}, parse_value=_CountryCodeValueObject)},
        )


@mark.unit_testing
def test_body_to_criteria_converter_field_rule_reports_value_object_error_for_list_element() -> None:
    """
    Test a value object error in an IN list names the invalid element.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match='BodyToCriteriaConverter filter field <<<country>>> has invalid value <<<e1>>>: BodyToCriteriaConverter country <<<e1>>> must be two letters.',  # noqa: E501
    ):
        BodyToCriteriaConverter.convert(
            body={'filters': [{'field': 'country', 'operator': 'IN', 'value': ['es', 'e1']}]},
            valid_fields=['country'],
            valid_operators=[Operator.IN],
            field_rules={'country': FilterFieldRule(operators={Operator.IN}, parse_value=_CountryCodeValueObject)},
        )


@mark.unit_testing
def test_body_to_criteria_converter_field_rule_keeps_value_object_name_when_it_does_not_accept_title() -> None:
    """
    Test a value object whose constructor does not accept title and parameter keeps its own name in the error.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match='BodyToCriteriaConverter filter field <<<country>>> has invalid value <<<e1>>>: _ValueOnlyCountryCodeValueObject value <<<e1>>> must be two letters.',  # noqa: E501
    ):
        BodyToCriteriaConverter.convert(
            body={'filters': [{'field': 'country', 'operator': 'EQUAL', 'value': 'e1'}]},
            valid_fields=['country'],
            valid_operators=[Operator.EQUAL],
            field_rules={
                'country': FilterFieldRule(operators={Operator.EQUAL}, parse_value=_ValueOnlyCountryCodeValueObject)
            },
        )


@mark.unit_testing
def test_body_to_criteria_converter_field_rule_reports_value_object_error() -> None:
    """
    Test a value object validation error raises IntegrityError with the field name.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match='BodyToCriteriaConverter filter field <<<country>>> has invalid value <<<34>>>: BodyToCriteriaConverter country <<<34>>> must be a string. Got <<<int>>> type.',  # noqa: E501
    ):
        BodyToCriteriaConverter.convert(
            body={'filters': [{'field': 'country', 'operator': 'EQUAL', 'value': 34}]},
            valid_fields=['country'],
            valid_operators=[Operator.EQUAL],
            field_rules={
                'country': FilterFieldRule(operators={Operator.EQUAL}, parse_value=_UppercaseCountryValueObject)
            },
        )


@mark.unit_testing
def test_body_to_criteria_converter_field_rule_keeps_endpoint_allowlists() -> None:
    """
    Test the endpoint operator allowlist still applies when a field rule allows the operator.
    """
    with assert_raises(
        expected_exception=InvalidOperatorError,
        match='Invalid operator specified <<<IN>>>. Valid operators are <<<EQUAL>>>.',
    ):
        BodyToCriteriaConverter.convert(
            body={
                'filters': [
                    {'field': 'identifier', 'operator': 'IN', 'value': ['3fa85f64-5717-4562-b3fc-2c963f66afa6']}
                ]
            },
            valid_fields=['identifier'],
            valid_operators=[Operator.EQUAL],
            field_rules={'identifier': FilterFieldRule(operators={Operator.EQUAL, Operator.IN}, parse_value=UUID)},
        )


@mark.unit_testing
def test_body_to_criteria_converter_field_rule_without_value_parsing_keeps_value() -> None:
    """
    Test a field rule without parse_value keeps the decoded value.
    """
    criteria = BodyToCriteriaConverter.convert(
        body={'filters': [{'field': 'age', 'operator': 'EQUAL', 'value': 18}]},
        valid_fields=['age'],
        valid_operators=[Operator.EQUAL],
        field_rules={'age': FilterFieldRule(operators={Operator.EQUAL})},
    )

    assert criteria.filters == [Filter(field='age', operator=Operator.EQUAL, value=18)]


@mark.unit_testing
def test_body_to_criteria_converter_field_rule_leaves_invalid_field_to_filter_validation() -> None:
    """
    Test a non-string field is reported by Filter validation instead of the field rule lookup.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match='Filter field <<<42>>> must be a string. Got <<<int>>> type.',
    ):
        BodyToCriteriaConverter.convert(
            body={'filters': [{'field': 42, 'operator': 'EQUAL', 'value': 'a'}]},
            valid_fields=['age'],
            valid_operators=[Operator.EQUAL],
            field_rules={'age': FilterFieldRule(operators={Operator.EQUAL})},
        )
