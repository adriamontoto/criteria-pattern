from typing import Any

from object_mother_pattern import StringMother
from object_mother_pattern.models import BaseMother
from pytest import mark, raises as assert_raises

from criteria_pattern.errors import IntegrityError
from criteria_pattern.models.filter import FieldReference, Filter, Operator
from criteria_pattern.models.testing.mothers import FilterMother
from criteria_pattern.models.testing.mothers.filter import FilterFieldMother, FilterOperatorMother, FilterValueMother


@mark.unit_testing
def test_filter_model_referenced_fields_with_a_literal_value() -> None:
    filter = Filter(field='score', operator=Operator.EQUAL, value='target')

    assert filter.referenced_fields() == ()


@mark.unit_testing
def test_filter_model_referenced_fields_with_one_reference() -> None:
    filter = Filter(field='score', operator=Operator.EQUAL, value=FieldReference(field='target'))

    assert filter.referenced_fields() == ('target',)


@mark.unit_testing
def test_filter_model_referenced_fields_with_a_membership_list() -> None:
    filter = Filter(
        field='score',
        operator=Operator.IN,
        value=[FieldReference(field='target'), 10, FieldReference(field='fallback')],
    )

    assert filter.referenced_fields() == ('target', 'fallback')


@mark.unit_testing
def test_filter_model_referenced_fields_with_a_range_tuple() -> None:
    filter = Filter(
        field='score',
        operator=Operator.BETWEEN,
        value=(FieldReference(field='minimum'), FieldReference(field='maximum')),
    )

    assert filter.referenced_fields() == ('minimum', 'maximum')


@mark.unit_testing
def test_filter_model_rejects_field_reference_with_is_null() -> None:
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^Operator <<<IS_NULL>>> does not support a FieldReference value\.$',
    ):
        Filter(field='completed_datetime', operator=Operator.IS_NULL, value=FieldReference(field='due_datetime'))


@mark.unit_testing
def test_filter_model_rejects_field_reference_with_is_not_null() -> None:
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^Operator <<<IS_NOT_NULL>>> does not support a FieldReference value\.$',
    ):
        Filter(field='completed_datetime', operator=Operator.IS_NOT_NULL, value=FieldReference(field='due_datetime'))


@mark.unit_testing
def test_filter_model_rejects_field_reference_inside_an_equality_list() -> None:
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^Operator <<<EQUAL>>> requires a FieldReference as the whole value\.$',
    ):
        Filter(field='status', operator=Operator.EQUAL, value=['done', FieldReference(field='expected_status')])


@mark.unit_testing
def test_filter_model_rejects_field_reference_inside_an_overlap_list() -> None:
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^Operator <<<OVERLAPS>>> requires a FieldReference as the whole value\.$',
    ):
        Filter(field='tags', operator=Operator.OVERLAPS, value=['urgent', FieldReference(field='wanted_tags')])


@mark.unit_testing
def test_filter_model_rejects_field_reference_as_the_range_value() -> None:
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^Operator <<<BETWEEN>>> requires exactly two operands\.$',
    ):
        Filter(field='completed_datetime', operator=Operator.BETWEEN, value=FieldReference(field='due_datetime'))


@mark.unit_testing
def test_filter_model_rejects_a_range_list_with_one_field_reference() -> None:
    reference = FieldReference(field='due_datetime')

    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^Operator <<<BETWEEN>>> requires exactly two operands\.$',
    ):
        Filter(field='completed_datetime', operator=Operator.BETWEEN, value=[reference])


@mark.unit_testing
def test_filter_model_happy_path() -> None:
    filter_value: Filter[Any] = FilterMother.create()
    filter = Filter(field=filter_value.field, operator=filter_value.operator, value=filter_value.value)

    assert type(filter.field) is str
    assert type(filter.operator) is str
    assert filter.field == filter_value.field
    assert filter.operator == filter_value.operator
    assert filter.value == filter_value.value


@mark.unit_testing
def test_filter_model_repr_method_happy_path() -> None:
    filter = Filter(field='name', operator=Operator.EQUAL, value='John')

    assert repr(filter) == "Filter(field=FilterField(value='name'), ignore_case=FilterIgnoreCase(value=False), operator=FilterOperator(value=<Operator.EQUAL: 'EQUAL'>), value=FilterValue(value='John'))"  # noqa: E501  # fmt: skip


@mark.unit_testing
def test_filter_model_str_method_happy_path() -> None:
    filter = Filter(field='name', operator=Operator.EQUAL, value='John')

    assert str(filter) == 'Filter(field=name, ignore_case=False, operator=EQUAL, value=John)'


@mark.unit_testing
def test_filter_model_eq_method_returns_true_if_the_two_filters_are_equal() -> None:
    filter_value: Filter[Any] = FilterMother.create()
    filter1 = Filter(field=filter_value.field, operator=filter_value.operator, value=filter_value.value)
    filter2 = Filter(field=filter_value.field, operator=filter_value.operator, value=filter_value.value)

    assert filter1 == filter2


@mark.unit_testing
def test_filter_model_eq_method_returns_false_if_the_two_filters_are_not_equal() -> None:
    filter1: Filter[Any] = FilterMother.create()
    filter2: Filter[Any] = FilterMother.create()

    assert filter1 != filter2


@mark.unit_testing
def test_filter_model_eq_method_returns_false_if_the_compared_object_is_not_a_filter() -> None:
    filter: Filter[Any] = FilterMother.create()
    not_a_filter = BaseMother.invalid_type()

    assert filter != not_a_filter


@mark.unit_testing
def test_filter_model_from_primitives_method_happy_path() -> None:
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
    filter = Filter(field='name', operator=Operator.EQUAL, value='John')
    primitives = {
        'field': 'name',
        'operator': Operator.EQUAL,
        'value': 'John',
        'ignore_case': False,
    }

    assert filter.to_primitives() == primitives


@mark.unit_testing
def test_filter_model_ignore_case_property_defaults_to_false() -> None:
    filter: Filter[Any] = FilterMother.create()

    assert filter.ignore_case is False


@mark.unit_testing
def test_filter_model_eq_method_returns_false_if_ignore_case_differs() -> None:
    filter1 = FilterMother.create(field='name', operator=Operator.EQUAL, value='John')
    filter2 = Filter(field='name', operator=Operator.EQUAL, value='John', ignore_case=True)

    assert filter1 != filter2


@mark.unit_testing
def test_filter_model_from_primitives_method_with_ignore_case_enabled() -> None:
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
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^Filter ignore_case must be a boolean\. Got <<<str>>> type\.$',
    ):
        Filter.from_primitives(
            primitives={'field': 'name', 'operator': Operator.EQUAL, 'value': 'John', 'ignore_case': 'false'},
        )


@mark.unit_testing
def test_filter_model_ignore_case_invalid_int_type() -> None:
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^Filter ignore_case must be a boolean\. Got <<<int>>> type\.$',
    ):
        Filter.from_primitives(
            primitives={'field': 'name', 'operator': Operator.EQUAL, 'value': 'John', 'ignore_case': 0},
        )


@mark.unit_testing
def test_filter_model_ignore_case_invalid_with_null_check() -> None:
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^Operator <<<IS_NULL>>> does not support ignore_case\.$',
    ):
        Filter(field='name', operator=Operator.IS_NULL, value=None, ignore_case=True)


@mark.unit_testing
def test_filter_model_ignore_case_invalid_with_like() -> None:
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^Operator <<<LIKE>>> does not support ignore_case\.$',
    ):
        Filter(field='name', operator=Operator.LIKE, value='John', ignore_case=True)


@mark.unit_testing
def test_filter_model_ignore_case_invalid_with_ordered_comparison() -> None:
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^Operator <<<GREATER>>> does not support ignore_case\.$',
    ):
        Filter(field='name', operator=Operator.GREATER, value='John', ignore_case=True)


@mark.unit_testing
def test_filter_model_ignore_case_invalid_with_numeric_scalar() -> None:
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^Operator <<<EQUAL>>> with ignore_case requires a string\.$',
    ):
        Filter(field='name', operator=Operator.EQUAL, value=1, ignore_case=True)


@mark.unit_testing
def test_filter_model_ignore_case_invalid_with_field_reference() -> None:
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^Operator <<<CONTAINS>>> with ignore_case requires a string\.$',
    ):
        Filter(field='name', operator=Operator.CONTAINS, value=FieldReference(field='other'), ignore_case=True)


@mark.unit_testing
def test_filter_model_ignore_case_invalid_with_scalar_membership_value() -> None:
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^Operator <<<IN>>> with ignore_case requires a non-empty list or tuple of strings\.$',
    ):
        Filter(field='name', operator=Operator.IN, value='John', ignore_case=True)


@mark.unit_testing
def test_filter_model_ignore_case_invalid_with_empty_membership_list() -> None:
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^Operator <<<NOT_IN>>> with ignore_case requires a non-empty list or tuple of strings\.$',
    ):
        Filter(field='name', operator=Operator.NOT_IN, value=[], ignore_case=True)


@mark.unit_testing
def test_filter_model_ignore_case_invalid_with_field_reference_in_membership_list() -> None:
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^Operator <<<IN>>> with ignore_case requires a list or tuple of strings\.$',
    ):
        Filter(field='name', operator=Operator.IN, value=['John', FieldReference(field='other')], ignore_case=True)


@mark.unit_testing
def test_filter_model_ignore_case_invalid_with_non_string_overlap_value() -> None:
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^Operator <<<OVERLAPS>>> with ignore_case requires a list or tuple of strings\.$',
    ):
        Filter(field='name', operator=Operator.OVERLAPS, value=[1, 'John'], ignore_case=True)


@mark.unit_testing
def test_filter_model_ignore_case_invalid_with_null_overlap_value() -> None:
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^Operator <<<NOT_OVERLAPS>>> with ignore_case requires a list or tuple of strings\.$',
    ):
        Filter(field='name', operator=Operator.NOT_OVERLAPS, value=[None], ignore_case=True)


@mark.unit_testing
def test_filter_model_field_invalid_type() -> None:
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
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'Filter operator <<<.*>>> must be from the enumeration <<<Operator>>>. Got <<<.*>>> type.',
    ):
        Filter(
            field=FilterFieldMother.create().value,
            operator=StringMother.invalid_type(),
            value=FilterValueMother.create().value,
        )
