"""
Shared validation and column resolution for SQL converters.
"""

from collections.abc import Iterator, Mapping, Sequence
from typing import Any

from criteria_pattern import Criteria, Direction, FieldReference, JsonField, Operator
from criteria_pattern.errors import IntegrityError, InvalidColumnError, InvalidTableError
from criteria_pattern.models.criteria import AndCriteria, NotCriteria, OrCriteria

from ._base_converter import BaseConverter
from .filter_field_rule import FilterFieldRule


class BaseSqlConverter(BaseConverter):
    """
    Provide dialect-independent validation, structural bounds, and column resolution for SQL converters.

    Dialect converters keep their own `convert` signature and SQL rendering.

    ***This class is internal. Use the concrete converters exported by `criteria_pattern.converters`.***
    """

    LIKE_VALUE_OPERATORS = frozenset(
        {
            Operator.LIKE,
            Operator.NOT_LIKE,
            Operator.CONTAINS,
            Operator.NOT_CONTAINS,
            Operator.STARTS_WITH,
            Operator.NOT_STARTS_WITH,
            Operator.ENDS_WITH,
            Operator.NOT_ENDS_WITH,
        }
    )
    SQL_LIKE_ESCAPE_CLAUSE = " ESCAPE '\\'"

    @classmethod
    def _validate_conversion(  # noqa: C901
        cls,
        *,
        criteria: Criteria,
        table: str,
        columns: Sequence[str],
        columns_mapping: Mapping[str, str | JsonField],
        check_table_injection: bool,
        check_column_injection: bool,
        check_criteria_injection: bool,
        check_operator_injection: bool,
        check_direction_injection: bool,
        check_pagination_bounds: bool,
        valid_tables: Sequence[str] | None,
        valid_columns: Sequence[str] | None,
        valid_operators: Sequence[Operator] | None,
        valid_directions: Sequence[Direction] | None,
        max_page_size: int,
        max_page_number: int,
        max_criteria_depth: int,
        max_in_values: int,
        max_operator_allowlist: int,
        field_rules: Mapping[str, FilterFieldRule] | None = None,
    ) -> None:
        """
        Run every enabled validation step for a SQL conversion request.

        See the dialect converter `convert` method for the meaning of each argument and the raised exceptions.

        Raises:
            IntegrityError: If structural bounds or the operator allowlist size are exceeded.
            InvalidTableError: If the table is not allowed.
            InvalidColumnError: If a selected, mapped, or criteria column is not allowed.
            InvalidOperatorError: If an operator is not allowed.
            IntegrityError: If a filter field has no rule or its rule does not allow the operator.
            InvalidDirectionError: If a direction is not allowed.
            PaginationBoundsError: If pagination exceeds its maximum.
        """
        cls._validate_criteria_bounds(
            criteria=criteria,
            max_criteria_depth=max_criteria_depth,
            max_in_values=max_in_values,
        )
        if check_operator_injection and valid_operators is not None:
            cls._ensure_operator_allowlist_size(
                operators=valid_operators,
                limit=max_operator_allowlist,
            )
        if check_table_injection:
            cls._validate_table(
                table=table,
                valid_tables=list(valid_tables) if valid_tables is not None else [table],
            )

        if check_column_injection:
            cls._validate_columns(
                columns=columns,
                columns_mapping=columns_mapping,
                valid_columns=list(valid_columns) if valid_columns is not None else [],
            )

        if check_criteria_injection:
            cls._validate_criteria(
                criteria=criteria,
                columns_mapping=columns_mapping,
                valid_columns=list(valid_columns) if valid_columns is not None else [],
            )

        if check_operator_injection:
            cls._validate_operators(
                criteria=criteria,
                valid_operators=list(valid_operators) if valid_operators is not None else [],
            )

        if field_rules is not None:
            cls._validate_field_rules(criteria=criteria, field_rules=field_rules)

        if check_direction_injection:
            cls._validate_directions(
                criteria=criteria,
                valid_directions=list(valid_directions) if valid_directions is not None else [],
            )

        if check_pagination_bounds:
            cls._validate_pagination_bounds(
                criteria=criteria,
                max_page_size=max_page_size,
                max_page_number=max_page_number,
            )

    @classmethod
    def _validate_field_rules(cls, *, criteria: Criteria, field_rules: Mapping[str, FilterFieldRule]) -> None:
        """
        Validate every filter operator against the rule for its criteria field.

        Rules are keyed by criteria field name, before `columns_mapping` is applied, so the same rules can be shared
        with the request converters. Only `FilterFieldRule.operators` is enforced; values are already typed, so
        `parse_value` is not applied.

        Args:
            criteria (Criteria): Criteria tree to validate, including composed criteria.
            field_rules (Mapping[str, FilterFieldRule]): Rules by criteria field name.

        Raises:
            IntegrityError: If a filter field has no rule.
            IntegrityError: If a field rule does not allow the filter operator.
        """
        for filter in cls._iter_criteria_filters(criteria=criteria):
            cls._resolve_field_rule(
                field=filter.field,
                operator=Operator(value=filter.operator),
                field_rules=field_rules,
            )

    @staticmethod
    def _resolve_filter_column(
        *, field: str, columns_mapping: Mapping[str, str | JsonField], allow_json_field: bool = True
    ) -> tuple[str, str | None]:
        """
        Resolve a filter field to its backing SQL column and optional JSON key.

        Args:
            field (str): Criteria filter field name.
            columns_mapping (Mapping[str, str | JsonField]): SQL columns or JSON targets by field.
            allow_json_field (bool): Whether the operand can use a mapped JSON key.

        Raises:
            IntegrityError: If the operand maps to a JSON field and requires an ordinary SQL column.

        Returns:
            tuple[str, str | None]: The resolved SQL column name and the literal key for a JSON target. The key is
            `None` for a regular column.
        """
        target = columns_mapping.get(field, field)
        if isinstance(target, JsonField):
            if not allow_json_field:
                raise IntegrityError(message='FieldReference comparisons require ordinary SQL columns.')

            return target.column, target.key

        return target, None

    @classmethod
    def _validate_table(cls, *, table: str, valid_tables: Sequence[str]) -> None:
        """
        Validate the table name against an allowlist.

        Args:
            table (str): Name of the table to query.
            valid_tables (Sequence[str]): Allowed table names.

        Raises:
            InvalidTableError: If the table is not allowed.
        """
        if table not in valid_tables:
            raise InvalidTableError(table=table, valid_tables=valid_tables)

    @classmethod
    def _validate_columns(
        cls,
        *,
        columns: Sequence[str],
        columns_mapping: Mapping[str, str | JsonField],
        valid_columns: Sequence[str],
    ) -> None:
        """
        Validate selected and mapped column names against an allowlist.

        Args:
            columns (Sequence[str]): SQL columns to select. A `'*'` entry skips its own allowlist check.
            columns_mapping (Mapping[str, str | JsonField]): SQL columns or JSON targets by field.
            valid_columns (Sequence[str]): Allowed SQL column names, including backing columns for JSON targets.

        Raises:
            InvalidColumnError: If a selected column is not allowed.
            InvalidColumnError: If a mapped column is not allowed.
        """
        for column in columns:
            if column == '*':
                continue

            if column not in valid_columns:
                raise InvalidColumnError(column=column, valid_columns=valid_columns)

        for target in columns_mapping.values():
            column = target.column if isinstance(target, JsonField) else target
            if column not in valid_columns:
                raise InvalidColumnError(column=column, valid_columns=valid_columns)

    @classmethod
    def _validate_criteria(
        cls,
        *,
        criteria: Criteria,
        columns_mapping: Mapping[str, str | JsonField],
        valid_columns: Sequence[str],
    ) -> None:
        """
        Validate criteria filter and order fields against an allowlist.

        Args:
            criteria (Criteria): Criteria to validate.
            columns_mapping (Mapping[str, str | JsonField]): SQL columns or JSON targets by field.
            valid_columns (Sequence[str]): Allowed SQL column names.

        Raises:
            InvalidColumnError: If a resolved filter field is not allowed.
            InvalidColumnError: If a resolved order field is not allowed.
        """
        for filter in criteria.filters:
            for field in (filter.field, *filter.referenced_fields()):
                column, _ = cls._resolve_filter_column(field=field, columns_mapping=columns_mapping)
                if column not in valid_columns:
                    raise InvalidColumnError(column=column, valid_columns=valid_columns)

        for order in criteria.orders:
            column, _ = cls._resolve_filter_column(field=order.field, columns_mapping=columns_mapping)
            if column not in valid_columns:
                raise InvalidColumnError(column=column, valid_columns=valid_columns)

    @classmethod
    def _criteria_composition_depth(cls, *, criteria: Criteria) -> int:
        """
        Measure the nesting depth of boolean criteria composition.

        Args:
            criteria (Criteria): Criteria tree to measure.

        Returns:
            int: Composition depth where plain criteria leaves are zero.
        """
        if isinstance(criteria, AndCriteria | OrCriteria):
            return 1 + max(
                cls._criteria_composition_depth(criteria=criteria.left),
                cls._criteria_composition_depth(criteria=criteria.right),
            )

        if isinstance(criteria, NotCriteria):
            return 1 + cls._criteria_composition_depth(criteria=criteria.criteria)

        return 0

    @classmethod
    def _ensure_criteria_composition_depth(cls, *, criteria: Criteria, limit: int) -> None:
        """
        Ensure boolean criteria composition does not exceed a configured depth.

        Args:
            criteria (Criteria): Criteria tree to validate.
            limit (int): Maximum allowed composition depth.

        Raises:
            IntegrityError: If composition depth exceeds the limit.
        """
        depth = cls._criteria_composition_depth(criteria=criteria)
        if depth > limit:
            raise IntegrityError(message=f'{cls.__name__} criteria composition depth <<<{depth}>>> exceeds maximum limit of <<<{limit}>>>.')  # noqa: E501  # fmt: skip

    @classmethod
    def _iter_criteria_filters(cls, *, criteria: Criteria) -> Iterator[Any]:
        """
        Yield every filter in a criteria tree, including composed criteria.

        Args:
            criteria (Criteria): Criteria tree to traverse.

        Yields:
            Filter: Each filter contained in the tree.
        """
        if isinstance(criteria, AndCriteria | OrCriteria):
            yield from cls._iter_criteria_filters(criteria=criteria.left)
            yield from cls._iter_criteria_filters(criteria=criteria.right)
            return

        if isinstance(criteria, NotCriteria):
            yield from cls._iter_criteria_filters(criteria=criteria.criteria)
            return

        yield from criteria.filters

    @classmethod
    def _ensure_criteria_in_list_sizes(cls, *, criteria: Criteria, limit: int) -> None:
        """
        Ensure IN and NOT IN filter values do not exceed a configured maximum.

        Args:
            criteria (Criteria): Criteria tree to validate.
            limit (int): Maximum allowed values per IN list.

        Raises:
            IntegrityError: If any IN list exceeds the limit.
        """
        for filter in cls._iter_criteria_filters(criteria=criteria):
            operator = Operator(value=filter.operator)
            if not (operator.is_membership() or operator.is_overlap()):
                continue

            if isinstance(filter.value, (list, tuple)):
                size = len(filter.value)

            elif operator.is_membership() and isinstance(filter.value, FieldReference):
                size = 1

            else:
                continue

            if size > limit:
                raise IntegrityError(message=f'{cls.__name__} IN values for field <<<{filter.field}>>> exceeds maximum limit of <<<{limit}>>>.')  # noqa: E501  # fmt: skip

    @classmethod
    def _validate_criteria_bounds(
        cls,
        *,
        criteria: Criteria,
        max_criteria_depth: int,
        max_in_values: int,
    ) -> None:
        """
        Validate structural bounds for SQL conversion input.

        Args:
            criteria (Criteria): Criteria tree to validate.
            max_criteria_depth (int): Maximum allowed composition depth.
            max_in_values (int): Maximum allowed values per IN list.

        Raises:
            IntegrityError: If criteria nesting exceeds its limit.
            IntegrityError: If a list exceeds its size limit.
        """
        cls._ensure_criteria_composition_depth(criteria=criteria, limit=max_criteria_depth)
        cls._ensure_criteria_in_list_sizes(criteria=criteria, limit=max_in_values)
