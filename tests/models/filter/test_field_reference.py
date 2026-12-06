"""
Test FieldReference model.
"""

from object_mother_pattern import StringMother
from pytest import mark, raises as assert_raises

from criteria_pattern.errors import IntegrityError
from criteria_pattern.models.filter import FieldReference


@mark.unit_testing
def test_field_reference_model_round_trips_primitives() -> None:
    """
    Test FieldReference model uses the field name for primitive conversion.
    """
    primitives = {'field': 'deadline_datetime'}
    reference = FieldReference.from_primitives(primitives=primitives)

    assert reference == FieldReference(field='deadline_datetime')
    assert reference.field == 'deadline_datetime'
    assert reference.to_primitives() == primitives


@mark.unit_testing
def test_field_reference_model_field_invalid_type() -> None:
    """
    Test FieldReference model raises IntegrityError when field is not a string.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'(?s)^FieldReference field <<<.*>>> must be a string\. Got <<<.*>>> type\.$',
    ):
        FieldReference(field=StringMother.invalid_type())


@mark.unit_testing
def test_field_reference_model_field_empty_value() -> None:
    """
    Test FieldReference model raises IntegrityError when field is empty.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'field <<<>>> is an empty string\. Only non-empty strings are allowed\.$',
    ):
        FieldReference(field=StringMother.empty())
