from object_mother_pattern import StringMother
from pytest import mark, raises as assert_raises

from criteria_pattern.errors import IntegrityError
from criteria_pattern.models.filter import FilterField
from criteria_pattern.models.testing.mothers.filter import FilterFieldMother


@mark.unit_testing
def test_filter_field_value_object_happy_path() -> None:
    field_value = FilterFieldMother.create().value
    field = FilterField(value=field_value)

    assert type(field.value) is str
    assert field.value == field_value


@mark.unit_testing
def test_filter_field_value_object_invalid_type() -> None:
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'FilterField value <<<.*>>> must be a string. Got <<<.*>>> type.',
    ):
        FilterField(value=StringMother.invalid_type())


@mark.unit_testing
def test_filter_field_value_object_invalid_empty_value() -> None:
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'FilterField value <<<>>> is an empty string. Only non-empty strings are allowed.',
    ):
        FilterField(value=StringMother.empty())


@mark.unit_testing
def test_filter_field_value_object_invalid_trimmed_value() -> None:
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'FilterField value <<<.*>>> contains leading or trailing whitespaces. Only trimmed values are allowed.',  # noqa: E501
    ):
        FilterField(value=StringMother.not_trimmed())


@mark.unit_testing
def test_filter_field_value_object_invalid_non_printable_value() -> None:
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'FilterField value <<<.*>>> contains invalid characters. Only printable characters are allowed.',
    ):
        FilterField(value=StringMother.invalid_value())
