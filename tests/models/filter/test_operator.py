"""
Test Operator enum and field reference validation for filter operands.
"""

from pytest import mark, raises as assert_raises

from criteria_pattern.converters import BodyToCriteriaConverter
from criteria_pattern.errors import IntegrityError
from criteria_pattern.models.filter import Operator


@mark.unit_testing
def test_operator_is_range_method() -> None:
    """
    Test Operator.is_range identifies both range operators.
    """
    range_operators = {Operator.BETWEEN, Operator.NOT_BETWEEN}

    for operator in Operator:
        assert operator.is_range() is (operator in range_operators)


@mark.unit_testing
def test_operator_is_membership_method() -> None:
    """
    Test Operator.is_membership identifies both membership operators.
    """
    membership_operators = {Operator.IN, Operator.NOT_IN}

    for operator in Operator:
        assert operator.is_membership() is (operator in membership_operators)


@mark.unit_testing
def test_operator_is_overlap_method() -> None:
    """
    Test Operator.is_overlap identifies both array-overlap operators.
    """
    overlap_operators = {Operator.OVERLAPS, Operator.NOT_OVERLAPS}

    for operator in Operator:
        assert operator.is_overlap() is (operator in overlap_operators)


@mark.unit_testing
def test_operator_is_null_check_method() -> None:
    """
    Test Operator.is_null_check identifies both null checks.
    """
    null_check_operators = {Operator.IS_NULL, Operator.IS_NOT_NULL}

    for operator in Operator:
        assert operator.is_null_check() is (operator in null_check_operators)


@mark.unit_testing
def test_operator_accepts_reference_list_method() -> None:
    """
    Test Operator.accepts_reference_list identifies range and membership operators.
    """
    operators_with_reference_lists = {Operator.BETWEEN, Operator.NOT_BETWEEN, Operator.IN, Operator.NOT_IN}

    for operator in Operator:
        assert operator.accepts_reference_list() is (operator in operators_with_reference_lists)


@mark.unit_testing
def test_body_to_criteria_converter_reports_the_path_of_an_invalid_reference() -> None:
    """
    Test BodyToCriteriaConverter class reports the nested path and validation rules for an invalid field name.
    """
    body = {'where': {'not': {'field': 'completed_datetime', 'operator': 'GREATER', 'value': {'field': False}}}}

    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^BodyToCriteriaConverter filter <<<where\.not>>> reference field must be a string that is non-empty, trimmed, and printable\.$',  # noqa: E501
    ):
        BodyToCriteriaConverter.convert(body=body, allow_field_references=True)


@mark.unit_testing
def test_body_to_criteria_converter_reports_the_index_of_an_invalid_reference() -> None:
    """
    Test BodyToCriteriaConverter class reports the invalid operand index without echoing the submitted field name.
    """
    body = {'where': {'not': {'field': 'points', 'operator': 'BETWEEN', 'value': [10, {'field': ' sensitive-input'}]}}}

    with assert_raises(
        expected_exception=IntegrityError,
        match=r'^BodyToCriteriaConverter filter <<<where\.not\.value\[1\]>>> reference field must be a string that is non-empty, trimmed, and printable\.$',  # noqa: E501
    ) as error:
        BodyToCriteriaConverter.convert(body=body, allow_field_references=True)

    assert 'sensitive-input' not in str(error.value)
