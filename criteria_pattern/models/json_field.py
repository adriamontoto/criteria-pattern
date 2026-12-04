"""
Model the mapping from a filter field to a top-level JSON key.
"""

from value_object_pattern import BaseModel
from value_object_pattern.usables import StringValueObject


class JsonField(BaseModel):
    """
    Map a filter field to a JSON column and a top-level key.
    """

    _column: StringValueObject
    _key: StringValueObject

    def __init__(self, *, column: str, key: str) -> None:
        """
        Set the backing column and the top-level key.

        Args:
            column (str): The backing SQL column name.
            key (str): The top-level JSON key.

        Example:
        ```python
        from criteria_pattern import JsonField

        json_field = JsonField(column='metadata', key='provider')
        print(f'{json_field.column} -> {json_field.key}')
        # >>> metadata -> provider
        ```
        """
        self._column = StringValueObject(value=column, title='JsonField', parameter='column')
        self._key = StringValueObject(value=key, title='JsonField', parameter='key')

    @property
    def column(self) -> str:
        """
        Get the backing SQL column name.

        Returns:
            str: The backing SQL column name.

        Example:
        ```python
        from criteria_pattern import JsonField

        json_field = JsonField(column='metadata', key='provider')
        print(json_field.column)
        # >>> metadata
        ```
        """
        return self._column.value

    @property
    def key(self) -> str:
        """
        Get the top-level JSON key.

        Returns:
            str: The top-level JSON key.

        Example:
        ```python
        from criteria_pattern import JsonField

        json_field = JsonField(column='metadata', key='provider')
        print(json_field.key)
        # >>> provider
        ```
        """
        return self._key.value
