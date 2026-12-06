"""
Reference fields on the same row as filter operands.
"""

from value_object_pattern import BaseModel

from .filter_field import FilterField


class FieldReference(BaseModel):
    """
    Identify a field on the same row by its criteria field name.

    Pass a reference as a filter value to compare two fields. A converter resolves the name through its field mapping
    and applies its allowlist before rendering the comparison.

    Example:
    ```python
    from criteria_pattern import FieldReference, Filter, Operator

    late = Filter(field='completed_datetime', operator=Operator.GREATER, value=FieldReference(field='due_datetime'))
    print(late.value.field)
    # >>> due_datetime
    ```
    """

    _field: FilterField

    def __init__(self, *, field: str) -> None:
        """
        Initialize a reference to a field on the same row.

        Args:
            field (str): The criteria field name. It must be a non-empty, trimmed, printable string.

        Raises:
            IntegrityError: If `field` is not a string, is empty, has surrounding whitespace, or is not printable.

        Example:
        ```python
        from criteria_pattern import FieldReference

        reference = FieldReference(field='due_datetime')
        print(reference)
        # >>> FieldReference(field=due_datetime)
        ```
        """
        self._field = FilterField(value=field, title='FieldReference', parameter='field')

    @property
    def field(self) -> str:
        """
        Get the validated criteria field name.

        Returns:
            str: The field name used to resolve the comparison operand.

        Example:
        ```python
        from criteria_pattern import FieldReference

        reference = FieldReference(field='due_datetime')
        print(reference.field)
        # >>> due_datetime
        ```
        """
        return self._field.value
