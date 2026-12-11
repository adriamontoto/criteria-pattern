"""
Test FilterFieldRule class.
"""

from uuid import UUID

from pytest import mark, raises as assert_raises
from value_object_pattern import process
from value_object_pattern.usables import StringValueObject

from criteria_pattern import Operator
from criteria_pattern.converters import FilterFieldRule
from criteria_pattern.errors import IntegrityError


class UppercaseStringValueObject(StringValueObject):
    """
    String value object that uppercases its value, used to test value object normalization.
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


class ValueOnlyStringValueObject(StringValueObject):
    """
    String value object whose constructor only accepts value, used to test the message context fallback.
    """

    def __init__(self, *, value: str) -> None:
        """
        Build the value object without title or parameter.

        Args:
            value (str): The value.
        """
        super().__init__(value=value)


class KeywordArgumentsStringValueObject(StringValueObject):
    """
    String value object whose constructor forwards keyword arguments, used to test the message context detection.
    """

    def __init__(self, *, value: str, **kwargs: str | None) -> None:
        """
        Build the value object forwarding title and parameter.

        Args:
            value (str): The value.
            **kwargs (str | None): Title and parameter.
        """
        super().__init__(value=value, **kwargs)  # type: ignore[arg-type]


@mark.unit_testing
def test_filter_field_rule_stores_operators_as_frozenset() -> None:
    """
    Test FilterFieldRule stores the given operators as a frozenset.
    """
    rule = FilterFieldRule(operators=[Operator.EQUAL, Operator.IN, Operator.EQUAL])

    assert rule.operators == frozenset({Operator.EQUAL, Operator.IN})


@mark.unit_testing
def test_filter_field_rule_defaults_to_no_value_parsing() -> None:
    """
    Test FilterFieldRule without parse_value does not parse values.
    """
    rule = FilterFieldRule(operators={Operator.EQUAL})

    assert rule.parse_value is None
    assert rule.has_value_parsing() is False
    assert rule.parse(value='00123') == '00123'


@mark.unit_testing
def test_filter_field_rule_parses_value_with_parse_value() -> None:
    """
    Test FilterFieldRule converts a value with parse_value.
    """
    rule = FilterFieldRule(operators={Operator.EQUAL}, parse_value=UUID)

    assert rule.parse_value is UUID
    assert rule.has_value_parsing() is True
    assert rule.parse(value='3fa85f64-5717-4562-b3fc-2c963f66afa6') == UUID('3fa85f64-5717-4562-b3fc-2c963f66afa6')


@mark.unit_testing
def test_filter_field_rule_rejects_string_operators() -> None:
    """
    Test FilterFieldRule rejects a string instead of an iterable of operators.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match='FilterFieldRule operators <<<EQUAL>>> must be an iterable of Operator values.',
    ):
        FilterFieldRule(operators='EQUAL')  # type: ignore[arg-type, ty:invalid-argument-type]


@mark.unit_testing
def test_filter_field_rule_rejects_non_iterable_operators() -> None:
    """
    Test FilterFieldRule rejects operators that are not iterable.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match='FilterFieldRule operators <<<42>>> must be an iterable of Operator values.',
    ):
        FilterFieldRule(operators=42)  # type: ignore[arg-type, ty:invalid-argument-type]


@mark.unit_testing
def test_filter_field_rule_rejects_empty_operators() -> None:
    """
    Test FilterFieldRule requires at least one operator.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match='FilterFieldRule operators must contain at least one Operator.',
    ):
        FilterFieldRule(operators=[])


@mark.unit_testing
def test_filter_field_rule_rejects_non_operator_items() -> None:
    """
    Test FilterFieldRule rejects operator items that are not Operator values.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match='FilterFieldRule operator <<<EQUAL>>> must be an Operator. Got <<<str>>> type.',
    ):
        FilterFieldRule(operators=['EQUAL'])  # type: ignore[list-item, ty:invalid-argument-type]


@mark.unit_testing
def test_filter_field_rule_rejects_non_callable_parse_value() -> None:
    """
    Test FilterFieldRule requires parse_value to be callable.
    """
    with assert_raises(
        expected_exception=IntegrityError,
        match='FilterFieldRule parse_value <<<int>>> must be callable.',
    ):
        FilterFieldRule(operators={Operator.EQUAL}, parse_value='int')  # type: ignore[arg-type, ty:invalid-argument-type]


@mark.unit_testing
def test_filter_field_rule_accepts_value_object_as_parse_value() -> None:
    """
    Test FilterFieldRule calls a ValueObject subclass given as parse_value with value= and returns its value.
    """
    rule = FilterFieldRule(operators={Operator.EQUAL}, parse_value=UppercaseStringValueObject)

    assert rule.parse_value is UppercaseStringValueObject
    assert rule.has_value_parsing() is True
    assert rule.parse(value='es') == 'ES'


@mark.unit_testing
def test_filter_field_rule_propagates_value_object_errors_from_parse_value() -> None:
    """
    Test FilterFieldRule lets validation errors of a ValueObject subclass given as parse_value propagate.
    """
    rule = FilterFieldRule(operators={Operator.EQUAL}, parse_value=StringValueObject)

    with assert_raises(
        expected_exception=TypeError,
        match='StringValueObject value <<<42>>> must be a string. Got <<<int>>> type.',
    ):
        rule.parse(value=42)


@mark.unit_testing
def test_filter_field_rule_passes_title_and_parameter_to_value_object() -> None:
    """
    Test FilterFieldRule passes title and parameter to a ValueObject subclass so its message names them.
    """
    rule = FilterFieldRule(operators={Operator.EQUAL}, parse_value=StringValueObject)

    with assert_raises(
        expected_exception=TypeError,
        match='BodyToCriteriaConverter country <<<42>>> must be a string. Got <<<int>>> type.',
    ):
        rule.parse(value=42, title='BodyToCriteriaConverter', parameter='country')


@mark.unit_testing
def test_filter_field_rule_passes_title_and_parameter_through_keyword_arguments() -> None:
    """
    Test FilterFieldRule passes title and parameter to a ValueObject subclass that accepts keyword arguments.
    """
    rule = FilterFieldRule(operators={Operator.EQUAL}, parse_value=KeywordArgumentsStringValueObject)

    with assert_raises(
        expected_exception=TypeError,
        match='BodyToCriteriaConverter country <<<42>>> must be a string. Got <<<int>>> type.',
    ):
        rule.parse(value=42, title='BodyToCriteriaConverter', parameter='country')


@mark.unit_testing
def test_filter_field_rule_skips_title_and_parameter_when_value_object_does_not_accept_them() -> None:
    """
    Test FilterFieldRule calls a ValueObject subclass with only value when its constructor does not accept title and
    parameter.
    """
    rule = FilterFieldRule(operators={Operator.EQUAL}, parse_value=ValueOnlyStringValueObject)

    assert rule.parse(value='es', title='BodyToCriteriaConverter', parameter='country') == 'es'
    with assert_raises(
        expected_exception=TypeError,
        match='ValueOnlyStringValueObject value <<<42>>> must be a string. Got <<<int>>> type.',
    ):
        rule.parse(value=42, title='BodyToCriteriaConverter', parameter='country')


@mark.unit_testing
def test_filter_field_rule_ignores_title_and_parameter_for_callables() -> None:
    """
    Test FilterFieldRule does not pass title and parameter to a parse_value that is not a ValueObject subclass.
    """
    rule = FilterFieldRule(operators={Operator.EQUAL}, parse_value=int)

    assert rule.parse(value='42', title='BodyToCriteriaConverter', parameter='age') == 42
