"""
Shared parsing helpers for URL query parameter converters.
"""

from collections.abc import Mapping, Sequence
from typing import ClassVar

from ._base_input_converter import BaseInputConverter


class BaseUrlConverter(BaseInputConverter):
    """
    Provide primitive conversion and pagination parsing shared by URL converters.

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
            return values[0]  # type: ignore[ty:invalid-return-type]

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
            return values[0]  # type: ignore[ty:invalid-return-type]
