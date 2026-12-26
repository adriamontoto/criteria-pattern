"""
Shared parsing helpers for URL query parameter converters.
"""

from collections.abc import Mapping, Sequence
from typing import Any, ClassVar

from criteria_pattern import FieldReference, Operator
from criteria_pattern.errors import IntegrityError

from ._base_input_converter import BaseInputConverter


class BaseUrlConverter(BaseInputConverter):
    """
    Provide primitive conversion, pagination parsing, and operand helpers shared by URL converters.

    ***This class is internal. Use the concrete converters exported by `criteria_pattern.converters`.***
    """

    _PAGE_SIZE_PARAMETER: ClassVar[str] = 'page_size'
    _PAGE_NUMBER_PARAMETER: ClassVar[str] = 'page_number'

    @staticmethod
    def _convert_primitive(*, value: str) -> object:
        """
        Convert a raw string value to a primitive Python type.

        Args:
            value (str): The raw string value to convert.

        Returns:
            object: The converted primitive value.
        """
        lower_value = value.lower()
        if lower_value in ('true', 'false'):
            return lower_value == 'true'

        if lower_value in ('null', 'none'):
            return None

        if value == '':
            return ''

        try:
            return int(value)

        except ValueError:
            pass

        try:
            return float(value)

        except ValueError:
            pass

        return value

    @classmethod
    def _parse_page_number(cls, *, query_parameters: Mapping[str, Sequence[str]]) -> int | None:
        """
        Parse the 'page_number' query parameter.

        Args:
            query_parameters (Mapping[str, Sequence[str]]): The query parameters from the URL.

        Returns:
            int | None: The parsed page number or None if not present.
        """
        values = query_parameters.get(cls._PAGE_NUMBER_PARAMETER)
        if not values:
            return None

        try:
            return int(values[0])

        except ValueError:
            return values[0]  # type: ignore[ty:invalid-explicit-return]

    @classmethod
    def _parse_page_size(cls, *, query_parameters: Mapping[str, Sequence[str]]) -> int | None:
        """
        Parse the 'page_size' query parameter.

        Args:
            query_parameters (Mapping[str, Sequence[str]]): The query parameters from the URL.

        Returns:
            int | None: The parsed page size or None if not present.
        """
        values = query_parameters.get(cls._PAGE_SIZE_PARAMETER)
        if not values:
            return None

        try:
            return int(values[0])

        except ValueError:
            return values[0]  # type: ignore[ty:invalid-explicit-return]

    @classmethod
    def _build_field_reference(cls, *, name: str, fields_mapping: Mapping[str, str], path: str) -> FieldReference:
        """
        Build a field reference from a public field name using the URL field mapping.

        Args:
            name (str): The public referenced field name.
            fields_mapping (Mapping[str, str]): The mapping of external to internal field names.
            path (str): The filter location in the URL, used in error messages.

        Raises:
            IntegrityError: If the referenced field name is invalid.

        Returns:
            FieldReference: The reference to the mapped field.
        """
        try:
            return FieldReference(field=fields_mapping.get(name, name))

        except IntegrityError as error:
            raise IntegrityError(message=f'{cls.__name__} filter <<<{path}>>> reference field must be a string that is non-empty, trimmed, and printable.') from error  # noqa: E501  # fmt: skip

    @classmethod
    def _combine_numbered_operands(
        cls,
        *,
        values: Mapping[int, str],
        value_fields: Mapping[int, str],
        operator: Operator,
        fields_mapping: Mapping[str, str],
        max_in_values: int,
        infer_types: bool,
        path: str,
    ) -> list[Any]:
        """
        Merge numbered literal and field reference positions into one operand list.

        Each position must be set exactly once across `values` and `value_fields`, and positions must run from 0 without
        gaps, because the position decides the role of an operand (for example, the lower and upper `BETWEEN` bounds).

        Args:
            values (Mapping[int, str]): Raw literal operands by position.
            value_fields (Mapping[int, str]): Referenced public field names by position.
            operator (Operator): The filter operator.
            fields_mapping (Mapping[str, str]): The mapping of external to internal field names.
            max_in_values (int): Maximum number of operands in a membership list.
            infer_types (bool): Convert literal operands to primitives; `False` keeps the raw strings.
            path (str): The filter location in the URL, used in error messages.

        Raises:
            IntegrityError: If the operator does not take a list of operands.
            IntegrityError: If a position is set twice or positions have gaps.
            IntegrityError: If a membership list exceeds its size limit.
            IntegrityError: If a referenced field name is invalid.

        Returns:
            list[Any]: Literal operands and field references in position order.
        """
        if not operator.accepts_reference_list():
            raise IntegrityError(message=f'{cls.__name__} filter <<<{path}>>> numbered value positions require a range or list operator.')  # noqa: E501  # fmt: skip

        shared_positions = sorted(set(values) & set(value_fields))
        if shared_positions:
            raise IntegrityError(message=f'{cls.__name__} filter <<<{path}>>> position <<<{shared_positions[0]}>>> is set in both value and value_field.')  # noqa: E501  # fmt: skip

        positions = sorted({*values, *value_fields})
        if positions != list(range(len(positions))):
            raise IntegrityError(message=f'{cls.__name__} filter <<<{path}>>> value positions must be numbered from 0 without gaps.')  # noqa: E501  # fmt: skip

        if operator.is_membership():
            cls._ensure_sequence_size(
                values=positions,
                limit=max_in_values,
                resource=f'IN values for filter <<<{path}>>>',
            )

        operands: list[Any] = []
        for position in positions:
            if position in value_fields:
                operands.append(
                    cls._build_field_reference(
                        name=value_fields[position],
                        fields_mapping=fields_mapping,
                        path=path,
                    )
                )
                continue

            raw_value = values[position]
            operands.append(cls._convert_primitive(value=raw_value) if infer_types else raw_value)

        return operands
