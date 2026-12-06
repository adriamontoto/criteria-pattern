"""
Test Filter model.
"""

from typing import Any

from object_mother_pattern import StringMother
from object_mother_pattern.models import BaseMother
from pytest import mark, raises as assert_raises

from criteria_pattern.errors import IntegrityError
from criteria_pattern.models.filter import (
    FieldReference,
    Filter,
    FilterField,
    FilterOperator,
    FilterValue,
    Operator,
)
from criteria_pattern.models.testing.mothers import FilterMother
from criteria_pattern.models.testing.mothers.filter import FilterFieldMother, FilterOperatorMother, FilterValueMother


@mark.unit_testing
def test_filter_model_referenced_fields_with_a_literal_value() -> None:
    """
    Test Filter model returns no referenced fields for a literal value.
    """
    filter = Filter(field='score', operator=Operator.EQUAL, value='target')

    assert filter.referenced_fields() == ()


@mark.unit_testing
def test_filter_model_referenced_fields_with_one_reference() -> None:
    """
    Test Filter model returns the right operand's field name.
    """
    filter = Filter(field='score', operator=Operator.EQUAL, value=FieldReference(field='target'))

    assert filter.referenced_fields() == ('target',)


@mark.unit_testing
def test_filter_model_referenced_fields_with_a_membership_list() -> None:
    """
    Test Filter model returns membership references in operand order.
    """
    filter = Filter(
        field='score',
        operator=Operator.IN,
        value=[FieldReference(field='target'), 10, FieldReference(field='fallback')],
    )

    assert filter.referenced_fields() == ('target', 'fallback')


@mark.unit_testing
def test_filter_model_referenced_fields_with_a_range_tuple() -> None:
    """
    Test Filter model returns references from both bounds of a range tuple.
    """
    filter = Filter(
        field='score',
        operator=Operator.BETWEEN,
        value=(FieldReference(field='minimum'), FieldReference(field='maximum')),
    )

    assert filter.referenced_fields() == ('minimum', 'maximum')


@mark.unit_testing
def test_filter_model_rejects_field_reference_with_is_null() -> None:
    """
    Test Filter model raises IntegrityError when IS NULL receives a reference.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^Operator <<<IS_NULL>>> does not support a FieldReference value\.$',
    ):
        Filter(field='completed_datetime', operator=Operator.IS_NULL, value=FieldReference(field='due_datetime'))


@mark.unit_testing
def test_filter_model_rejects_field_reference_with_is_not_null() -> None:
    """
    Test Filter model raises IntegrityError when IS NOT NULL receives a reference.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^Operator <<<IS_NOT_NULL>>> does not support a FieldReference value\.$',
    ):
        Filter(field='completed_datetime', operator=Operator.IS_NOT_NULL, value=FieldReference(field='due_datetime'))


@mark.unit_testing
def test_filter_model_rejects_field_reference_inside_an_equality_list() -> None:
    """
    Test Filter model raises IntegrityError when an equality list contains a reference.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^Operator <<<EQUAL>>> requires a FieldReference as the whole value\.$',
    ):
        Filter(field='status', operator=Operator.EQUAL, value=['done', FieldReference(field='expected_status')])


@mark.unit_testing
def test_filter_model_rejects_field_reference_inside_an_overlap_list() -> None:
    """
    Test Filter model raises IntegrityError when an overlap list contains a reference.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^Operator <<<OVERLAPS>>> requires a FieldReference as the whole value\.$',
    ):
        Filter(field='tags', operator=Operator.OVERLAPS, value=['urgent', FieldReference(field='wanted_tags')])


@mark.unit_testing
def test_filter_model_rejects_field_reference_as_the_range_value() -> None:
    """
    Test Filter model raises IntegrityError when a range receives a single reference.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^Operator <<<BETWEEN>>> requires exactly two operands\.$',
    ):
        Filter(field='completed_datetime', operator=Operator.BETWEEN, value=FieldReference(field='due_datetime'))


@mark.unit_testing
def test_filter_model_rejects_a_range_list_with_one_field_reference() -> None:
    """
    Test Filter model raises IntegrityError when a range list contains only one reference.
    """
    reference = FieldReference(field='due_datetime')

    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^Operator <<<BETWEEN>>> requires exactly two operands\.$',
    ):
        Filter(field='completed_datetime', operator=Operator.BETWEEN, value=[reference])


@mark.unit_testing
def test_filter_model_happy_path() -> None:
    """
    Test Filter model happy path.
    """
    filter_value: Filter[Any] = FilterMother.create()
    filter = Filter(field=filter_value.field, operator=filter_value.operator, value=filter_value.value)

    assert type(filter.field) is str
    assert type(filter.operator) is str
    assert filter.field == filter_value.field
    assert filter.operator == filter_value.operator
    assert filter.value == filter_value.value


@mark.unit_testing
def test_filter_model_repr_method_happy_path() -> None:
    """
    Test Filter model repr method happy path.
    """
    filter_value: Filter[Any] = FilterMother.create()
    filter = Filter(field=filter_value.field, operator=filter_value.operator, value=filter_value.value)

    assert repr(filter) == f'Filter(field={FilterField(value=filter_value.field)!r}, operator={FilterOperator(value=filter_value.operator)!r}, value={FilterValue(value=filter_value.value)!r})'  # noqa: E501  # fmt: skip


@mark.unit_testing
def test_filter_model_str_method_happy_path() -> None:
    """
    Test Filter model str method happy path.
    """
    filter = Filter(field='name', operator=Operator.EQUAL, value='John')

    assert str(filter) == 'Filter(field=name, operator=EQUAL, value=John)'


@mark.unit_testing
def test_filter_model_eq_method_returns_true_if_the_two_filters_are_equal() -> None:
    """
    Test Filter model eq method returns True if the two filters are equal.
    """
    filter_value: Filter[Any] = FilterMother.create()
    filter1 = Filter(field=filter_value.field, operator=filter_value.operator, value=filter_value.value)
    filter2 = Filter(field=filter_value.field, operator=filter_value.operator, value=filter_value.value)

    assert filter1 == filter2


@mark.unit_testing
def test_filter_model_eq_method_returns_false_if_the_two_filters_are_not_equal() -> None:
    """
    Test Filter model eq method returns False if the two filters are not equal.
    """
    filter1: Filter[Any] = FilterMother.create()
    filter2: Filter[Any] = FilterMother.create()

    assert filter1 != filter2


@mark.unit_testing
def test_filter_model_eq_method_returns_false_if_the_compared_object_is_not_a_filter() -> None:
    """
    Test Filter model eq method returns False if the compared object is not a Filter.
    """
    filter: Filter[Any] = FilterMother.create()
    not_a_filter = BaseMother.invalid_type()

    assert filter != not_a_filter


@mark.unit_testing
def test_filter_model_from_primitives_method_happy_path() -> None:
    """
    Test Filter model from primitives method happy path.
    """
    filter_value: Filter[Any] = FilterMother.create()
    filter: Filter[Any] = Filter.from_primitives(
        primitives={
            'field': filter_value.field,
            'operator': filter_value.operator,
            'value': filter_value.value,
        }
    )

    assert filter == filter_value


@mark.unit_testing
def test_filter_model_to_primitives_method_happy_path() -> None:
    """
    Test Filter model to primitives method happy path.
    """
    filter = Filter(field='name', operator=Operator.EQUAL, value='John')
    primitives = {
        'field': 'name',
        'operator': Operator.EQUAL,
        'value': 'John',
    }

    assert filter.to_primitives() == primitives


@mark.unit_testing
def test_filter_model_ignore_case_property_defaults_to_false() -> None:
    """
    Test Filter model ignore_case property when the flag is omitted.
    """
    filter: Filter[Any] = FilterMother.create()

    assert filter.ignore_case is False


@mark.unit_testing
def test_filter_model_eq_method_returns_false_if_ignore_case_differs() -> None:
    """
    Test Filter model eq method returns False if the case matching options differ.
    """
    filter1 = FilterMother.create(field='name', operator=Operator.EQUAL, value='John')
    filter2 = Filter(field='name', operator=Operator.EQUAL, value='John', ignore_case=True)

    assert filter1 != filter2


@mark.unit_testing
def test_filter_model_from_primitives_method_with_ignore_case_enabled() -> None:
    """
    Test Filter model from primitives method with ignore_case enabled.
    """
    filter: Filter[Any] = Filter.from_primitives(
        primitives={
            'field': 'name',
            'operator': Operator.EQUAL,
            'value': 'John',
            'ignore_case': True,
        }
    )
    expected = Filter(field='name', operator=Operator.EQUAL, value='John', ignore_case=True)

    assert filter == expected


@mark.unit_testing
def test_filter_model_from_primitives_method_with_ignore_case_disabled() -> None:
    """
    Test Filter model from primitives method with an explicit false flag.
    """
    filter: Filter[Any] = Filter.from_primitives(
        primitives={
            'field': 'name',
            'operator': Operator.EQUAL,
            'value': 'John',
            'ignore_case': False,
        }
    )
    expected = FilterMother.create(field='name', operator=Operator.EQUAL, value='John')

    assert filter == expected


@mark.unit_testing
def test_filter_model_to_primitives_method_with_ignore_case_enabled() -> None:
    """
    Test Filter model to primitives method includes the enabled case matching flag.
    """
    filter = Filter(field='name', operator=Operator.EQUAL, value='John', ignore_case=True)
    primitives = {
        'field': 'name',
        'operator': Operator.EQUAL,
        'value': 'John',
        'ignore_case': True,
    }

    assert filter.to_primitives() == primitives


@mark.unit_testing
def test_filter_model_ignore_case_invalid_str_type() -> None:
    """
    Test Filter model raises IntegrityError when ignore_case is a str.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^Filter ignore_case must be a boolean\. Got <<<str>>> type\.$',
    ):
        Filter.from_primitives(
            primitives={'field': 'name', 'operator': Operator.EQUAL, 'value': 'John', 'ignore_case': 'false'},
        )


@mark.unit_testing
def test_filter_model_ignore_case_invalid_int_type() -> None:
    """
    Test Filter model raises IntegrityError when ignore_case is a int.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^Filter ignore_case must be a boolean\. Got <<<int>>> type\.$',
    ):
        Filter.from_primitives(
            primitives={'field': 'name', 'operator': Operator.EQUAL, 'value': 'John', 'ignore_case': 0},
        )


@mark.unit_testing
def test_filter_model_ignore_case_invalid_with_null_check() -> None:
    """
    Test Filter model raises IntegrityError when a null check uses ignore_case.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^Operator <<<IS_NULL>>> does not support ignore_case\.$',
    ):
        Filter(field='name', operator=Operator.IS_NULL, value=None, ignore_case=True)


@mark.unit_testing
def test_filter_model_ignore_case_invalid_with_like() -> None:
    """
    Test Filter model raises IntegrityError when LIKE uses ignore_case.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^Operator <<<LIKE>>> does not support ignore_case\.$',
    ):
        Filter(field='name', operator=Operator.LIKE, value='John', ignore_case=True)


@mark.unit_testing
def test_filter_model_ignore_case_invalid_with_ordered_comparison() -> None:
    """
    Test Filter model raises IntegrityError when an ordered comparison uses ignore_case.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^Operator <<<GREATER>>> does not support ignore_case\.$',
    ):
        Filter(field='name', operator=Operator.GREATER, value='John', ignore_case=True)


@mark.unit_testing
def test_filter_model_ignore_case_invalid_with_numeric_scalar() -> None:
    """
    Test Filter model raises IntegrityError when a case-insensitive scalar operand is numeric.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^Operator <<<EQUAL>>> with ignore_case requires a string\.$',
    ):
        Filter(field='name', operator=Operator.EQUAL, value=1, ignore_case=True)


@mark.unit_testing
def test_filter_model_ignore_case_invalid_with_field_reference() -> None:
    """
    Test Filter model raises IntegrityError when a case-insensitive scalar operand is a field reference.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^Operator <<<CONTAINS>>> with ignore_case requires a string\.$',
    ):
        Filter(field='name', operator=Operator.CONTAINS, value=FieldReference(field='other'), ignore_case=True)


@mark.unit_testing
def test_filter_model_ignore_case_invalid_with_scalar_membership_value() -> None:
    """
    Test Filter model raises IntegrityError when case-insensitive membership receives a scalar value.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^Operator <<<IN>>> with ignore_case requires a non-empty list or tuple of strings\.$',
    ):
        Filter(field='name', operator=Operator.IN, value='John', ignore_case=True)


@mark.unit_testing
def test_filter_model_ignore_case_invalid_with_empty_membership_list() -> None:
    """
    Test Filter model raises IntegrityError when case-insensitive membership receives an empty list.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^Operator <<<NOT_IN>>> with ignore_case requires a non-empty list or tuple of strings\.$',
    ):
        Filter(field='name', operator=Operator.NOT_IN, value=[], ignore_case=True)


@mark.unit_testing
def test_filter_model_ignore_case_invalid_with_field_reference_in_membership_list() -> None:
    """
    Test Filter model raises IntegrityError when a case-insensitive membership list contains a field reference.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^Operator <<<IN>>> with ignore_case requires a list or tuple of strings\.$',
    ):
        Filter(field='name', operator=Operator.IN, value=['John', FieldReference(field='other')], ignore_case=True)


@mark.unit_testing
def test_filter_model_ignore_case_invalid_with_non_string_overlap_value() -> None:
    """
    Test Filter model raises IntegrityError when a case-insensitive overlap list contains a number.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^Operator <<<OVERLAPS>>> with ignore_case requires a list or tuple of strings\.$',
    ):
        Filter(field='name', operator=Operator.OVERLAPS, value=[1, 'John'], ignore_case=True)


@mark.unit_testing
def test_filter_model_ignore_case_invalid_with_null_overlap_value() -> None:
    """
    Test Filter model raises IntegrityError when a case-insensitive overlap list contains null.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^Operator <<<NOT_OVERLAPS>>> with ignore_case requires a list or tuple of strings\.$',
    ):
        Filter(field='name', operator=Operator.NOT_OVERLAPS, value=[None], ignore_case=True)


@mark.unit_testing
def test_filter_model_field_invalid_type() -> None:
    """
    Test Filter model raises IntegrityError when field is not a string.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'Filter field <<<.*>>> must be a string. Got <<<.*>>> type.',
    ):
        Filter(
            field=StringMother.invalid_type(),
            operator=FilterOperatorMother.create().value.value,
            value=FilterValueMother.create().value,
        )


@mark.unit_testing
def test_filter_model_field_empty_value() -> None:
    """
    Test Filter model raises IntegrityError when field is empty.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'Filter field <<<>>> is an empty string. Only non-empty strings are allowed.',
    ):
        Filter(
            field=StringMother.empty(),
            operator=FilterOperatorMother.create().value.value,
            value=FilterValueMother.create().value,
        )


@mark.unit_testing
def test_filter_model_field_not_trimmed() -> None:
    """
    Test Filter model raises IntegrityError when field has leading/trailing whitespace.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'Filter field <<<.*>>> contains leading or trailing whitespaces. Only trimmed values are allowed.',
    ):
        Filter(
            field=StringMother.not_trimmed(),
            operator=FilterOperatorMother.create().value.value,
            value=FilterValueMother.create().value,
        )


@mark.unit_testing
def test_filter_model_field_non_printable() -> None:
    """
    Test Filter model raises IntegrityError when field contains non-printable characters.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'Filter field <<<.*>>> contains invalid characters. Only printable characters are allowed.',
    ):
        Filter(
            field=StringMother.invalid_value(),
            operator=FilterOperatorMother.create().value.value,
            value=FilterValueMother.create().value,
        )


@mark.unit_testing
def test_filter_model_operator_invalid_type() -> None:
    """
    Test Filter model raises IntegrityError when operator is not a valid type.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'Filter operator <<<.*>>> must be from the enumeration <<<Operator>>>. Got <<<.*>>> type.',
    ):
        Filter(
            field=FilterFieldMother.create().value,
            operator=StringMother.invalid_type(),
            value=FilterValueMother.create().value,
        )
