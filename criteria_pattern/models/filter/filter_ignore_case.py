"""
Validated case-sensitivity option for filters.
"""

from sys import version_info
from typing import Any, NoReturn

from value_object_pattern.usables import BooleanValueObject

from criteria_pattern.errors import IntegrityError

if version_info >= (3, 12):
    from typing import override  # pragma: no cover
else:
    from typing_extensions import override  # pragma: no cover


class FilterIgnoreCase(BooleanValueObject):
    """
    Store a strict boolean that controls case-insensitive literal text matching.

    A true value enables case-insensitive comparison. A false value delegates ordinary comparison behavior to the
    converter. The filter validates which operators and operands support the option.

    Example:
    ```python
    from criteria_pattern.models.filter import FilterIgnoreCase

    option = FilterIgnoreCase(value=True)
    assert option.value is True
    ```
    """

    @override
    def _raise_value_is_not_boolean(self, value: Any) -> NoReturn:
        """
        Raises a IntegrityError if the value object `value` is not a boolean.

        Args:
            value (Any): The provided value.

        Raises:
            IntegrityError: If the `value` is not a boolean.
        """
        raise IntegrityError(message=f'Filter ignore_case must be a boolean. Got <<<{type(value).__name__}>>> type.')
