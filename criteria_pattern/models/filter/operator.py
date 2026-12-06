"""
Filter operators supported by Criteria Pattern converters.
"""

from enum import StrEnum, unique


@unique
class Operator(StrEnum):
    """
    Enumerate all comparison operators supported by filters.

    SQL converters translate these values into the dialect-specific predicates and parameter bindings. Range operators
    expect two values, list operators expect one or more values, and null operators ignore the filter value.

    Example:
    ```python
    from criteria_pattern import Operator

    operator = Operator.EQUAL
    print(operator)
    # >>> EQUAL
    ```
    """

    EQUAL = 'EQUAL'
    NOT_EQUAL = 'NOT_EQUAL'
    GREATER = 'GREATER'
    GREATER_OR_EQUAL = 'GREATER_OR_EQUAL'
    LESS = 'LESS'
    LESS_OR_EQUAL = 'LESS_OR_EQUAL'
    LIKE = 'LIKE'
    NOT_LIKE = 'NOT_LIKE'
    CONTAINS = 'CONTAINS'  # LIKE '%value%'
    NOT_CONTAINS = 'NOT_CONTAINS'  # NOT LIKE '%value%'
    STARTS_WITH = 'STARTS_WITH'  # LIKE 'value%'
    NOT_STARTS_WITH = 'NOT_STARTS_WITH'  # NOT LIKE 'value%'
    ENDS_WITH = 'ENDS_WITH'  # LIKE '%value'
    NOT_ENDS_WITH = 'NOT_ENDS_WITH'  # NOT LIKE '%value'
    BETWEEN = 'BETWEEN'
    NOT_BETWEEN = 'NOT_BETWEEN'
    IS_NULL = 'IS_NULL'
    IS_NOT_NULL = 'IS_NOT_NULL'
    IN = 'IN'
    NOT_IN = 'NOT_IN'
    OVERLAPS = 'OVERLAPS'
    NOT_OVERLAPS = 'NOT_OVERLAPS'

    def supports_ignore_case(self) -> bool:
        """
        Return whether the operator supports case-insensitive literal text matching.

        This includes equality, substring, prefix, suffix, membership, and array overlap and their negations.
        The filter validates the required operand shape when enabling the option.
        """
        return (
            self
            in (
                Operator.EQUAL,
                Operator.NOT_EQUAL,
                Operator.CONTAINS,
                Operator.NOT_CONTAINS,
                Operator.STARTS_WITH,
                Operator.NOT_STARTS_WITH,
                Operator.ENDS_WITH,
                Operator.NOT_ENDS_WITH,
            )
            or self.is_membership()
            or self.is_overlap()
        )

    def is_range(self) -> bool:
        """
        Check whether the operator expects a lower bound and an upper bound.

        Returns:
            bool: `True` for `BETWEEN` and `NOT_BETWEEN`.

        Example:
        ```python
        from criteria_pattern import Operator

        print(Operator.BETWEEN.is_range())
        # >>> True
        ```
        """
        return self in (Operator.BETWEEN, Operator.NOT_BETWEEN)

    def is_membership(self) -> bool:
        """
        Check whether the operator compares the field against a list of candidates.

        Returns:
            bool: `True` for `IN` and `NOT_IN`.

        Example:
        ```python
        from criteria_pattern import Operator

        print(Operator.NOT_IN.is_membership())
        # >>> True
        ```
        """
        return self in (Operator.IN, Operator.NOT_IN)

    def is_overlap(self) -> bool:
        """
        Check whether the operator compares two arrays for shared elements.

        Returns:
            bool: `True` for `OVERLAPS` and `NOT_OVERLAPS`.

        Example:
        ```python
        from criteria_pattern import Operator

        print(Operator.OVERLAPS.is_overlap())
        # >>> True
        ```
        """
        return self in (Operator.OVERLAPS, Operator.NOT_OVERLAPS)

    def is_null_check(self) -> bool:
        """
        Check whether the operator tests the field for null without a comparison operand.

        Returns:
            bool: `True` for `IS_NULL` and `IS_NOT_NULL`.

        Example:
        ```python
        from criteria_pattern import Operator

        print(Operator.IS_NOT_NULL.is_null_check())
        # >>> True
        ```
        """
        return self in (Operator.IS_NULL, Operator.IS_NOT_NULL)

    def accepts_reference_list(self) -> bool:
        """
        Check whether a list of operands can mix field references with literal values.

        Returns:
            bool: `True` for range and membership operators.

        Example:
        ```python
        from criteria_pattern import Operator

        print(Operator.IN.accepts_reference_list())
        # >>> True
        print(Operator.OVERLAPS.accepts_reference_list())
        # >>> False
        ```
        """
        return self.is_range() or self.is_membership()
