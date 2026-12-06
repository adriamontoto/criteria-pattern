"""
Filter model for one field/operator/value condition.

Filters are storage-agnostic. They describe the requested comparison and leave dialect-specific rendering to converter
classes.
"""

from typing import Generic, TypeVar

from value_object_pattern import BaseModel

from criteria_pattern.errors import IntegrityError

from .field_reference import FieldReference
from .filter_field import FilterField
from .filter_ignore_case import FilterIgnoreCase
from .filter_operator import FilterOperator
from .filter_value import FilterValue

T = TypeVar('T')


class Filter(BaseModel, Generic[T]):  # noqa: UP046
    """
    Represent a single filtering condition.

    The operator determines the shape of the value. Use a `FieldReference` to read another field on the same row,
    including as a bound in a range or as an item in a membership list.

    Example:
    ```python
    from criteria_pattern import Filter

    filter = Filter(field='name', operator='EQUAL', value='John')
    print(filter)
    # >>> Filter(field=name, operator=EQUAL, value=John)
    ```
    """

    _field: FilterField
    _operator: FilterOperator
    _value: FilterValue[T]
    _ignore_case: FilterIgnoreCase

    def __init__(self, *, field: str, operator: str, value: T, ignore_case: bool = False) -> None:  # noqa: C901
        """
        Initialize a filter condition.

        Args:
            field (str): Field name to filter. It must be a non-empty, trimmed, printable string.
            operator (str): Operator name or `Operator` value to apply to the field.
            value (T): Comparison value to pass through to converters.
            ignore_case (bool, optional): Compare literal text without regard to case. Default `False`.

        Raises:
            IntegrityError: If the provided `field` is not a string.
            IntegrityError: If the provided `field` is empty.
            IntegrityError: If the provided `field` is not trimmed.
            IntegrityError: If the provided `field` is not alphanumeric.
            IntegrityError: If the provided `operator` is not an Operator.
            IntegrityError: If the provided `value` is not of type `T`.
            IntegrityError: If `ignore_case` is not a boolean or the comparison does not support it.

        Example:
        ```python
        from criteria_pattern import Filter

        filter = Filter(field='name', operator='EQUAL', value='John')
        print(filter)
        # >>> Filter(field=name, operator=EQUAL, value=John)
        ```
        """
        self._field = FilterField(value=field, title='Filter', parameter='field')
        self._operator = FilterOperator(value=operator, title='Filter', parameter='operator')
        self._value = FilterValue(value=value, title='Filter', parameter='value')
        self._ignore_case = FilterIgnoreCase(value=ignore_case, title='Filter', parameter='ignore_case')

        if self._ignore_case.value:
            if not self._operator.value.supports_ignore_case():
                raise IntegrityError(message=f'Operator <<<{self._operator.value}>>> does not support ignore_case.')

            if self._operator.value.is_membership() or self._operator.value.is_overlap():
                if not isinstance(self.value, (list, tuple)) or not self.value:
                    raise IntegrityError(message=f'Operator <<<{self._operator.value}>>> with ignore_case requires a non-empty list or tuple of strings.')  # noqa: E501  # fmt: skip

                if not all(isinstance(item, str) for item in self.value):
                    raise IntegrityError(message=f'Operator <<<{self._operator.value}>>> with ignore_case requires a list or tuple of strings.')  # noqa: E501  # fmt: skip

            elif not isinstance(self.value, str):
                raise IntegrityError(message=f'Operator <<<{self._operator.value}>>> with ignore_case requires a string.')  # noqa: E501  # fmt: skip

        if self.referenced_fields():
            if self._operator.value.is_null_check():
                raise IntegrityError(message=f'Operator <<<{operator}>>> does not support a FieldReference value.')

            if self._operator.value.is_range() and (not isinstance(value, (list, tuple)) or len(value) != 2):
                raise IntegrityError(message=f'Operator <<<{operator}>>> requires exactly two operands.')

            if not isinstance(value, FieldReference) and not self._operator.value.accepts_reference_list():
                raise IntegrityError(message=f'Operator <<<{operator}>>> requires a FieldReference as the whole value.')

    @property
    def field(self) -> str:
        """
        Get the validated field name.

        Returns:
            str: Field name.

        Example:
        ```python
        from criteria_pattern import Filter

        filter = Filter(field='name', operator='EQUAL', value='John')
        print(filter.field)
        # >>> name
        ```
        """
        return self._field.value

    @property
    def operator(self) -> str:
        """
        Get the validated operator value.

        Returns:
            str: Filter operator.

        Example:
        ```python
        from criteria_pattern import Filter

        filter = Filter(field='name', operator='EQUAL', value='John')
        print(filter.operator)
        # >>> EQUAL
        ```
        """
        return self._operator.value.value

    @property
    def value(self) -> T:
        """
        Get the original comparison value.

        Returns:
            T: Filter value.

        Example:
        ```python
        from criteria_pattern import Filter

        filter = Filter(field='name', operator='EQUAL', value='John')
        print(filter.value)
        # >>> John
        ```
        """
        return self._value.value

    @property
    def ignore_case(self) -> bool:
        """
        Get the case-insensitive matching flag for this filter.

        Returns:
            bool: `True` to compare literal text without regard to case. The default `False` uses the converter's usual
            comparison rules, which may depend on database collation.

        Example:
        ```python
        from criteria_pattern import Filter, Operator

        filter = Filter(field='name', operator=Operator.CONTAINS, value='macbook', ignore_case=True)
        assert filter.ignore_case is True
        ```
        """
        return self._ignore_case.value

    def referenced_fields(self) -> tuple[str, ...]:
        """
        Get the names of fields used as operands of this filter.

        Returns:
            tuple[str, ...]: Referenced field names in operand order. Empty when all operands are literals.

        Example:
        ```python
        from criteria_pattern import FieldReference, Filter, Operator

        filter = Filter(field='completed_datetime', operator=Operator.GREATER, value=FieldReference(field='due_datetime'))
        print(filter.referenced_fields())
        # >>> ('due_datetime',)
        ```
        """  # noqa: E501
        if isinstance(self.value, FieldReference):
            return (self.value.field,)

        if isinstance(self.value, (list, tuple)):
            return tuple(item.field for item in self.value if isinstance(item, FieldReference))

        return ()
