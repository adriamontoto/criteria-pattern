"""
Shared validation helpers for every converter.
"""

from collections.abc import Mapping, Sequence
from math import isfinite
from typing import Any

from criteria_pattern import Criteria, Direction, Operator
from criteria_pattern.errors import IntegrityError, InvalidDirectionError, InvalidOperatorError, PaginationBoundsError

from .filter_field_rule import FilterFieldRule


class BaseConverter:
    """
    Provide allowlist, field rule, pagination, and overlap validation shared by every converter.

    ***This class is internal. Use the concrete converters exported by `criteria_pattern.converters`.***
    """

    @classmethod
    def _validate_operators(cls, *, criteria: Criteria, valid_operators: Sequence[Operator]) -> None:
        """
        Validate criteria filter operators against an allowlist.

        Args:
            criteria (Criteria): Criteria to validate.
            valid_operators (Sequence[Operator]): Allowed operators.

        Raises:
            InvalidOperatorError: If an operator is not allowed.
        """
        for filter in criteria.filters:
            if filter.operator not in valid_operators:
                raise InvalidOperatorError(operator=Operator(value=filter.operator), valid_operators=valid_operators)

    @classmethod
    def _validate_directions(cls, *, criteria: Criteria, valid_directions: Sequence[Direction]) -> None:
        """
        Validate criteria order directions against an allowlist.

        Args:
            criteria (Criteria): Criteria to validate.
            valid_directions (Sequence[Direction]): Allowed directions.

        Raises:
            InvalidDirectionError: If a direction is not allowed.
        """
        for order in criteria.orders:
            if order.direction not in valid_directions:
                raise InvalidDirectionError(direction=Direction(value=order.direction), valid_directions=valid_directions)  # noqa: E501  # fmt: skip

    @classmethod
    def _validate_pagination_bounds(cls, *, criteria: Criteria, max_page_size: int, max_page_number: int) -> None:
        """
        Validate pagination parameters against configured maxima.

        Args:
            criteria (Criteria): Criteria to validate.
            max_page_size (int): Maximum allowed page_size.
            max_page_number (int): Maximum allowed page_number.

        Raises:
            PaginationBoundsError: If page size exceeds its maximum.
            PaginationBoundsError: If page number exceeds its maximum.
        """
        if criteria.page_size is not None and criteria.page_size > max_page_size:
            raise PaginationBoundsError(parameter='page_size', value=criteria.page_size, max_value=max_page_size)

        if criteria.page_number is not None and criteria.page_number > max_page_number:
            raise PaginationBoundsError(parameter='page_number', value=criteria.page_number, max_value=max_page_number)

    @classmethod
    def _ensure_operator_allowlist_size(
        cls,
        *,
        operators: Sequence[Operator],
        limit: int,
    ) -> None:
        """
        Ensure an explicit operator allowlist does not exceed a configured maximum.

        Args:
            operators (Sequence[Operator]): Operator allowlist provided by the caller.
            limit (int): Maximum allowed operators in the allowlist.

        Raises:
            IntegrityError: If the allowlist exceeds the limit.
        """
        if len(operators) > limit:
            raise IntegrityError(message=f'{cls.__name__} valid_operators exceeds maximum limit of <<<{limit}>>>.')  # noqa: E501  # fmt: skip

    @staticmethod
    def _validate_overlap_values(*, value: object) -> list[Any]:
        """
        Validate the values supplied to an overlap filter.

        Args:
            value (object): Non-empty list or tuple of strings, integers, finite floats, or booleans of one type.

        Raises:
            IntegrityError: If the value is neither a list nor a tuple.
            IntegrityError: If the list is empty.
            IntegrityError: If values are not all of one supported scalar type.
            IntegrityError: If values are floats and any are not finite.

        Returns:
            list[Any]: Validated values as a list.
        """
        if not isinstance(value, (list, tuple)) or not value:
            raise IntegrityError(message='OVERLAPS and NOT_OVERLAPS require a non-empty list of values.')

        item_type = type(value[0])
        if item_type not in (str, int, float, bool) or any(type(item) is not item_type for item in value):
            raise IntegrityError(message='OVERLAPS and NOT_OVERLAPS require values of one supported scalar type.')

        if item_type is float and not all(isfinite(item) for item in value):
            raise IntegrityError(message='OVERLAPS and NOT_OVERLAPS require finite numeric values.')

        return list(value)

    @classmethod
    def _resolve_field_rule(
        cls,
        *,
        field: object,
        operator: Operator,
        field_rules: Mapping[str, FilterFieldRule] | None,
    ) -> FilterFieldRule | None:
        """
        Find the rule for a mapped filter field and check that it allows the operator.

        Args:
            field (object): Filter field after applying the fields mapping.
            operator (Operator): Filter operator.
            field_rules (Mapping[str, FilterFieldRule] | None): Rules by mapped field name; `None` turns rules off.

        Raises:
            IntegrityError: If rules are configured and the field has no rule.
            IntegrityError: If the field rule does not allow the operator.

        Returns:
            FilterFieldRule | None: The field rule, or `None` when rules are off or the field is not a string. Invalid
            fields are reported later by `Filter` validation.
        """
        if field_rules is None or not isinstance(field, str):
            return None

        rule = field_rules.get(field)
        if rule is None:
            raise IntegrityError(message=f'{cls.__name__} filter field <<<{field}>>> has no field rule.')

        if operator not in rule.operators:
            allowed_operators = ', '.join(sorted(allowed.name for allowed in rule.operators))
            raise IntegrityError(message=f'{cls.__name__} filter field <<<{field}>>> does not allow operator <<<{operator.name}>>>. Allowed operators are <<<{allowed_operators}>>>.')  # noqa: E501  # fmt: skip

        return rule
