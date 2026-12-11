"""
Per-field filter rules for request converters.
"""

from collections.abc import Callable, Iterable
from inspect import Parameter, isclass, signature
from typing import Any

from value_object_pattern import BaseModel, ValueObject

from criteria_pattern import Operator
from criteria_pattern.errors import IntegrityError


class FilterFieldRule(BaseModel):
    """
    Define which operators a filter field accepts and how its values are parsed.

    Request converters (`BodyToCriteriaConverter`, `UrlToCriteriaConverter`, and `SimpleUrlToCriteriaConverter`) accept
    an optional `field_rules` mapping of internal field names to rules. Each filter value, or each element of a list or
    range value, goes through `parse_value`. When `parse_value` is a `value_object_pattern` value object class, it is
    called with `value=` and the filter receives the value object's `.value`. URL converters pass the raw query string
    to the rule instead of inferring a type when the rule has `parse_value`.

    Example:
    ```python
    from uuid import UUID

    from criteria_pattern import Operator
    from criteria_pattern.converters import FilterFieldRule, SimpleUrlToCriteriaConverter

    criteria = SimpleUrlToCriteriaConverter.convert(
        url='identifier=3fa85f64-5717-4562-b3fc-2c963f66afa6&postal_code=00123',
        valid_fields=['identifier', 'postal_code'],
        valid_operators=[Operator.EQUAL],
        field_rules={
            'identifier': FilterFieldRule(operators={Operator.EQUAL}, parse_value=UUID),
            'postal_code': FilterFieldRule(operators={Operator.EQUAL}, parse_value=str),
        },
    )
    print([repr(filter.value) for filter in criteria.filters])
    # >>> ["UUID('3fa85f64-5717-4562-b3fc-2c963f66afa6')", "'00123'"]
    ```
    """

    _operators: frozenset[Operator]
    _parse_value: Callable[[Any], Any] | type[ValueObject[Any]] | None
    _parse_value_accepts_context: bool

    def __init__(
        self,
        *,
        operators: Iterable[Operator],
        parse_value: Callable[[Any], Any] | type[ValueObject[Any]] | None = None,
    ) -> None:
        """
        Set the allowed operators and the optional value parser.

        Args:
            operators (Iterable[Operator]): Operators accepted for this field. Must contain at least one `Operator`.
            parse_value (Callable[[Any], Any] | type[ValueObject[Any]], optional): Callable that converts one raw
            value, such as `UUID`, `int`, or `str`. It should raise `ValueError` or `TypeError` for invalid input. A
            `ValueObject` subclass is also accepted: it is called with `value=` and its `.value` is used. Default
            `None`.

        Raises:
            IntegrityError: If `operators` is not an iterable of `Operator` values.
            IntegrityError: If `operators` is empty.
            IntegrityError: If `parse_value` is not callable.

        Example:
        ```python
        from criteria_pattern import Operator
        from criteria_pattern.converters import FilterFieldRule

        rule = FilterFieldRule(operators={Operator.EQUAL, Operator.IN}, parse_value=int)
        print(sorted(operator.name for operator in rule.operators))
        # >>> ['EQUAL', 'IN']
        ```
        """
        if isinstance(operators, str) or not isinstance(operators, Iterable):
            raise IntegrityError(message=f'FilterFieldRule operators <<<{operators}>>> must be an iterable of Operator values.')  # noqa: E501  # fmt: skip

        operator_set = frozenset(operators)
        if not operator_set:
            raise IntegrityError(message='FilterFieldRule operators must contain at least one Operator.')

        for operator in operator_set:
            if not isinstance(operator, Operator):
                raise IntegrityError(message=f'FilterFieldRule operator <<<{operator}>>> must be an Operator. Got <<<{type(operator).__name__}>>> type.')  # noqa: E501  # fmt: skip

        if parse_value is not None and not callable(parse_value):
            raise IntegrityError(message=f'FilterFieldRule parse_value <<<{parse_value}>>> must be callable.')

        self._operators = operator_set
        self._parse_value = parse_value
        self._parse_value_accepts_context = self._accepts_message_context(parser=parse_value)

    @property
    def operators(self) -> frozenset[Operator]:
        """
        Get the operators accepted for this field.

        Returns:
            frozenset[Operator]: Accepted operators.

        Example:
        ```python
        from criteria_pattern import Operator
        from criteria_pattern.converters import FilterFieldRule

        rule = FilterFieldRule(operators=[Operator.EQUAL])
        print(rule.operators == frozenset({Operator.EQUAL}))
        # >>> True
        ```
        """
        return self._operators

    @property
    def parse_value(self) -> Callable[[Any], Any] | type[ValueObject[Any]] | None:
        """
        Get the callable that converts one raw value.

        Returns:
            Callable[[Any], Any] | type[ValueObject[Any]] | None: The value parser, or `None` when the rule does not
            parse values.

        Example:
        ```python
        from criteria_pattern import Operator
        from criteria_pattern.converters import FilterFieldRule

        rule = FilterFieldRule(operators=[Operator.EQUAL], parse_value=int)
        print(rule.parse_value is int)
        # >>> True
        ```
        """
        return self._parse_value

    def has_value_parsing(self) -> bool:
        """
        Check whether the rule converts or validates values.

        Returns:
            bool: True when the rule has `parse_value`, False otherwise.

        Example:
        ```python
        from criteria_pattern import Operator
        from criteria_pattern.converters import FilterFieldRule

        print(FilterFieldRule(operators=[Operator.EQUAL]).has_value_parsing())
        # >>> False
        ```
        """
        return self._parse_value is not None

    def parse(self, *, value: object, title: str | None = None, parameter: str | None = None) -> object:
        """
        Parse one value with `parse_value`. When `parse_value` is a `ValueObject` subclass, it is called with `value=`
        and its `.value` is used. `title` and `parameter` are passed to the value object so its error messages name
        them instead of the value object class and `value`; they are not passed when its constructor does not accept
        them, and other callables ignore them.

        Args:
            value (object): One raw value.
            title (str | None, optional): Name used at the start of value object error messages, such as the converter
            name. Default `None`, which keeps the value object class name.
            parameter (str | None, optional): Name of the value in value object error messages, such as the filter
            field. Default `None`, which keeps `value`.

        Raises:
            Exception: Any error raised by `parse_value`. Request converters turn `ValueError`,
            `TypeError`, and package errors into `IntegrityError` with the field name.

        Returns:
            object: The parsed value, or the value unchanged when the rule has no `parse_value`. For a `ValueObject`
            subclass, its `.value`.

        Example:
        ```python
        from criteria_pattern import Operator
        from criteria_pattern.converters import FilterFieldRule

        rule = FilterFieldRule(operators=[Operator.EQUAL], parse_value=int)
        print(rule.parse(value='42'))
        # >>> 42
        ```
        """
        if self._parse_value is None:
            return value

        if isclass(self._parse_value) and issubclass(self._parse_value, ValueObject):
            if self._parse_value_accepts_context:
                return self._parse_value(value=value, title=title, parameter=parameter).value

            return self._parse_value(value=value).value

        return self._parse_value(value)

    @staticmethod
    def _accepts_message_context(*, parser: Callable[[Any], Any] | type[ValueObject[Any]] | None) -> bool:
        """
        Check whether the parser is a `ValueObject` subclass whose constructor accepts `title` and `parameter`.

        Args:
            parser (Callable[[Any], Any] | type[ValueObject[Any]] | None): The value parser.

        Returns:
            bool: True when `title` and `parameter` can be passed to the parser, False otherwise.
        """
        if not (isclass(parser) and issubclass(parser, ValueObject)):
            return False

        parameters = signature(parser).parameters.values()
        if any(parameter.kind is Parameter.VAR_KEYWORD for parameter in parameters):
            return True

        names = {parameter.name for parameter in parameters}
        return 'title' in names and 'parameter' in names
