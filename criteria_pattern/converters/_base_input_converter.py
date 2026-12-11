"""
Shared helpers for converters that build Criteria objects from request input.
"""

from collections.abc import Mapping, Sequence
from typing import Any

from criteria_pattern import FieldReference, Operator
from criteria_pattern.errors import IntegrityError
from criteria_pattern.errors.criteria_pattern_base_error import CriteriaPatternBaseError

from ._base_converter import BaseConverter
from .filter_field_rule import FilterFieldRule


class BaseInputConverter(BaseConverter):
    """
    Provide column mapping, size limit, and field rule helpers shared by URL and body converters.

    ***This class is internal. Use the concrete converters exported by `criteria_pattern.converters`.***
    """

    @classmethod
    def _resolve_sql_column(cls, *, field: str, columns_mapping: Mapping[str, str]) -> str:
        """
        Resolve a criteria field to the SQL column used in generated queries.

        Args:
            field (str): Criteria field name.
            columns_mapping (Mapping[str, str]): Criteria field to SQL column mapping.

        Returns:
            str: SQL column name.
        """
        return columns_mapping.get(field, field)

    @classmethod
    def _ensure_index_below_limit(cls, *, index: int, limit: int, resource: str) -> None:
        """
        Ensure a zero-based collection index stays below a configured maximum.

        Args:
            index (int): Current index.
            limit (int): Maximum allowed count for the collection.
            resource (str): Human-readable resource name such as filters or orders.

        Raises:
            IntegrityError: If the index is at least the limit.
        """
        if index >= limit:
            raise IntegrityError(message=f'{cls.__name__} {resource} exceeds maximum limit of <<<{limit}>>>.')  # noqa: E501  # fmt: skip

    @classmethod
    def _ensure_sequence_size(cls, *, values: Sequence[Any], limit: int, resource: str) -> None:
        """
        Ensure a sequence does not exceed a configured maximum length.

        Args:
            values (Sequence[Any]): Values to validate.
            limit (int): Maximum allowed length.
            resource (str): Human-readable resource name such as IN values.

        Raises:
            IntegrityError: If the sequence exceeds the limit.
        """
        if len(values) > limit:
            raise IntegrityError(message=f'{cls.__name__} {resource} exceeds maximum limit of <<<{limit}>>>.')  # noqa: E501  # fmt: skip

    @classmethod
    def _apply_field_rule(
        cls,
        *,
        field: object,
        operator: Operator,
        value: object,
        rule: FilterFieldRule | None,
    ) -> object:
        """
        Parse a filter value with its field rule.

        Range, membership, and overlap values are parsed element by element. Null checks, field references, and rules
        without value parsing return the value unchanged.

        Args:
            field (object): Filter field after applying the fields mapping.
            operator (Operator): Filter operator.
            value (object): Filter value after operator-specific shape validation.
            rule (FilterFieldRule | None): Field rule, or `None` when rules are off.

        Raises:
            IntegrityError: If the rule cannot parse a value.

        Returns:
            object: The parsed filter value.
        """
        if (
            rule is None
            or not rule.has_value_parsing()
            or operator.is_null_check()
            or isinstance(value, FieldReference)
        ):
            return value

        if (operator.is_range() or operator.is_membership() or operator.is_overlap()) and isinstance(
            value, (list, tuple)
        ):
            return [
                item
                if isinstance(item, FieldReference)
                else cls._parse_field_rule_value(field=field, value=item, rule=rule)
                for item in value
            ]

        return cls._parse_field_rule_value(field=field, value=value, rule=rule)

    @classmethod
    def _parse_field_rule_value(cls, *, field: object, value: object, rule: FilterFieldRule) -> object:
        """
        Parse one value with a field rule and report failures with the field name. Value object rules receive the
        converter name as `title` and the field as `parameter`, so their messages do not expose the class name.

        Args:
            field (object): Filter field after applying the fields mapping.
            value (object): One raw value.
            rule (FilterFieldRule): Field rule.

        Raises:
            IntegrityError: If the rule raises `ValueError`, `TypeError`, or a package error.

        Returns:
            object: The parsed value.
        """
        try:
            return rule.parse(value=value, title=cls.__name__, parameter=str(field))

        except (TypeError, ValueError, CriteriaPatternBaseError) as error:
            raise IntegrityError(message=f'{cls.__name__} filter field <<<{field}>>> has invalid value <<<{value}>>>: {error}') from error  # noqa: E501  # fmt: skip
