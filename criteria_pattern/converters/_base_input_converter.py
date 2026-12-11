"""
Shared helpers for converters that build Criteria objects from request input.
"""

from collections.abc import Mapping, Sequence
from typing import Any

from criteria_pattern.errors import IntegrityError

from ._base_converter import BaseConverter


class BaseInputConverter(BaseConverter):
    """
    Provide column mapping and size limit helpers shared by URL and body converters.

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
