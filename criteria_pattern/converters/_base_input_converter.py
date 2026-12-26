"""
Shared helpers for converters that build Criteria objects from request input.
"""

from collections.abc import Callable, Mapping, Sequence
from functools import cache
from typing import Any, ClassVar, cast

from criteria_pattern import Criteria, FieldReference, Filter, Operator
from criteria_pattern.errors import IntegrityError, InvalidColumnError
from criteria_pattern.errors.criteria_pattern_base_error import CriteriaPatternBaseError

from ._base_converter import BaseConverter
from .filter_field_rule import FilterFieldRule


class BaseInputConverter(BaseConverter):
    """
    Provide field validation, column mapping, operator alias, size limit, and field rule helpers shared by URL and body
    converters.

    ***This class is internal. Use the concrete converters exported by `criteria_pattern.converters`.***
    """

    _OPERATOR_MAPPING: ClassVar[dict[str, Operator]] = {
        'EQUAL': Operator.EQUAL,
        'EQ': Operator.EQUAL,
        'NOT_EQUAL': Operator.NOT_EQUAL,
        'NE': Operator.NOT_EQUAL,
        'GREATER': Operator.GREATER,
        'GREATER_THAN': Operator.GREATER,
        'GT': Operator.GREATER,
        'GREATER_OR_EQUAL': Operator.GREATER_OR_EQUAL,
        'GREATER_THAN_OR_EQUAL': Operator.GREATER_OR_EQUAL,
        'GREATER_THAN_OR_EQUALS': Operator.GREATER_OR_EQUAL,
        'GREATER_EQUAL': Operator.GREATER_OR_EQUAL,
        'GTE': Operator.GREATER_OR_EQUAL,
        'GE': Operator.GREATER_OR_EQUAL,
        'LESS': Operator.LESS,
        'LESS_THAN': Operator.LESS,
        'LT': Operator.LESS,
        'LESS_OR_EQUAL': Operator.LESS_OR_EQUAL,
        'LESS_THAN_OR_EQUAL': Operator.LESS_OR_EQUAL,
        'LESS_THAN_OR_EQUALS': Operator.LESS_OR_EQUAL,
        'LESS_EQUAL': Operator.LESS_OR_EQUAL,
        'LTE': Operator.LESS_OR_EQUAL,
        'LE': Operator.LESS_OR_EQUAL,
        'LIKE': Operator.LIKE,
        'NOT_LIKE': Operator.NOT_LIKE,
        'CONTAINS': Operator.CONTAINS,
        'NOT_CONTAINS': Operator.NOT_CONTAINS,
        'STARTS_WITH': Operator.STARTS_WITH,
        'NOT_STARTS_WITH': Operator.NOT_STARTS_WITH,
        'ENDS_WITH': Operator.ENDS_WITH,
        'NOT_ENDS_WITH': Operator.NOT_ENDS_WITH,
        'BETWEEN': Operator.BETWEEN,
        'NOT_BETWEEN': Operator.NOT_BETWEEN,
        'IS_NULL': Operator.IS_NULL,
        'IS_NOT_NULL': Operator.IS_NOT_NULL,
        'IN': Operator.IN,
        'NOT_IN': Operator.NOT_IN,
        'OVERLAPS': Operator.OVERLAPS,
        'NOT_OVERLAPS': Operator.NOT_OVERLAPS,
    }

    @classmethod
    def _build_operator_mapping(cls, *, mapping: Mapping[str, Operator] | None) -> dict[str, Operator]:
        """
        Build the normalized operator alias mapping.

        Args:
            mapping (Mapping[str, Operator], optional): Custom operator mapping.

        Returns:
            dict[str, Operator]: The normalized operator mapping.
        """
        operator_mapping = dict(cls._default_operator_mapping())
        for alias, operator in (mapping or {}).items():
            operator_mapping[cls._normalize_operator_key(operator=alias)] = operator

        return operator_mapping

    @classmethod
    @cache
    def _default_operator_mapping(cls) -> dict[str, Operator]:
        """
        Build the normalized default operator alias mapping once per converter class.

        Callers must copy the returned mapping before changing it, because the cached dictionary is shared.

        Returns:
            dict[str, Operator]: The normalized default operator mapping.
        """
        operator_mapping = {
            cls._normalize_operator_key(operator=operator): operator for operator in cls._OPERATOR_MAPPING.values()
        }
        operator_mapping.update(
            {cls._normalize_operator_key(operator=alias): operator for alias, operator in cls._OPERATOR_MAPPING.items()}
        )

        return operator_mapping

    @staticmethod
    def _normalize_operator_key(*, operator: str) -> str:
        """
        Normalize an operator alias for case-insensitive lookup.

        Args:
            operator (str): The operator key to normalize.

        Returns:
            str: The normalized operator key.
        """
        return operator.strip().upper().replace(' ', '_').replace('-', '_')

    @classmethod
    def _validate_criteria(
        cls,
        *,
        criteria: Criteria,
        columns_mapping: Mapping[str, str],
        valid_columns: Sequence[str],
    ) -> None:
        """
        Validate criteria filter and order fields against an allowlist.

        Filter and order fields are validated after applying `columns_mapping`, so `valid_columns` must contain the SQL
        column names that will appear in the generated query.

        Args:
            criteria (Criteria): Criteria to validate.
            columns_mapping (Mapping[str, str]): Mapping of criteria fields to SQL columns.
            valid_columns (Sequence[str]): Allowed SQL column names.

        Raises:
            InvalidColumnError: If a resolved filter field is not allowed.
            InvalidColumnError: If a resolved order field is not allowed.
        """
        for filter in criteria.filters:
            for field in (filter.field, *filter.referenced_fields()):
                column = cls._resolve_sql_column(field=field, columns_mapping=columns_mapping)
                if column not in valid_columns:
                    raise InvalidColumnError(column=column, valid_columns=valid_columns)

        for order in criteria.orders:
            column = cls._resolve_sql_column(field=order.field, columns_mapping=columns_mapping)
            if column not in valid_columns:
                raise InvalidColumnError(column=column, valid_columns=valid_columns)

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
    def _parse_index_below_limit(cls, *, digits: str, limit: int, resource: str) -> int:
        """
        Parse an ASCII digit string as a zero-based index that stays below a configured maximum.

        The digit count is compared with the limit before conversion, so digit strings longer than Python's integer
        string conversion limit raise the limit error instead of a ValueError.

        Args:
            digits (str): ASCII digit string to parse.
            limit (int): Maximum allowed count for the collection.
            resource (str): Human-readable resource name such as filters or orders.

        Raises:
            IntegrityError: If the index is at least the limit.

        Returns:
            int: The parsed index.
        """
        significant_digits = digits.lstrip('0') or '0'
        if len(significant_digits) > len(str(limit)):
            raise IntegrityError(message=f'{cls.__name__} {resource} exceeds maximum limit of <<<{limit}>>>.')  # noqa: E501  # fmt: skip

        index = int(significant_digits)
        cls._ensure_index_below_limit(index=index, limit=limit, resource=resource)

        return index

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

    @classmethod
    def _apply_field_rule(
        cls,
        *,
        field: object,
        operator: Operator,
        value: object,
        rule: FilterFieldRule | None,
    ) -> object:
        """
        Parse a filter value with its field rule.

        Range, membership, and overlap values are parsed element by element. Null checks, field references, and rules
        without value parsing return the value unchanged.

        Args:
            field (object): Filter field after applying the fields mapping.
            operator (Operator): Filter operator.
            value (object): Filter value after operator-specific shape validation.
            rule (FilterFieldRule | None): Field rule, or `None` when rules are off.

        Raises:
            IntegrityError: If the rule cannot parse a value.

        Returns:
            object: The parsed filter value.
        """
        if (
            rule is None
            or not rule.has_value_parsing()
            or operator.is_null_check()
            or isinstance(value, FieldReference)
        ):
            return value

        if (operator.is_range() or operator.is_membership() or operator.is_overlap()) and isinstance(
            value, (list, tuple)
        ):
            return [
                item
                if isinstance(item, FieldReference)
                else cls._parse_field_rule_value(field=field, value=item, rule=rule)
                for item in value
            ]

        return cls._parse_field_rule_value(field=field, value=value, rule=rule)

    @classmethod
    def _parse_field_rule_value(cls, *, field: object, value: object, rule: FilterFieldRule) -> object:
        """
        Parse one value with a field rule and report failures with the field name. Value object rules receive the
        converter name as `title` and the field as `parameter`, so their messages do not expose the class name.

        Args:
            field (object): Filter field after applying the fields mapping.
            value (object): One raw value.
            rule (FilterFieldRule): Field rule.

        Raises:
            IntegrityError: If the rule raises `ValueError`, `TypeError`, or a package error.

        Returns:
            object: The parsed value.
        """
        try:
            return rule.parse(value=value, title=cls.__name__, parameter=str(field))

        except (TypeError, ValueError, CriteriaPatternBaseError) as error:
            raise IntegrityError(message=f'{cls.__name__} filter field <<<{field}>>> has invalid value <<<{value}>>>: {error}') from error  # noqa: E501  # fmt: skip

    @classmethod
    def _parse_where(
        cls,
        *,
        value: object,
        parse_leaf: Callable[[Mapping[str, Any], str], Filter[Any]],
        max_filters: int,
        max_criteria_depth: int,
        depth: int,
        filter_count: list[int],
        path: str,
    ) -> tuple[Criteria, int]:
        """
        Parse a bounded boolean expression into a criteria tree.

        A node is a filter leaf, an `and` or `or` group containing at least two expressions, or a `not` group containing
        one expression. Leaves are parsed by `parse_leaf`, so each converter keeps its own value parsing.

        Args:
            value (object): The expression to parse.
            parse_leaf (Callable[[Mapping[str, Any], str], Filter[Any]]): Parser for a filter leaf and its path.
            max_filters (int): Maximum number of filter leaves across the expression.
            max_criteria_depth (int): Maximum request nesting and generated criteria depth.
            depth (int): Current request nesting depth, with the root at zero.
            filter_count (list[int]): Shared single-item counter for parsed filter leaves.
            path (str): The expression location in the request.

        Raises:
            IntegrityError: If the expression is malformed or exceeds a structural limit.

        Returns:
            tuple[Criteria, int]: The parsed criteria and its generated tree depth, with a leaf at zero.
        """
        if depth > max_criteria_depth:
            raise IntegrityError(message=f'{cls.__name__} where exceeds maximum criteria depth of <<<{max_criteria_depth}>>>.')  # noqa: E501  # fmt: skip

        if not isinstance(value, Mapping):
            raise IntegrityError(message=f'{cls.__name__} {path} must be a mapping. Got <<<{type(value).__name__}>>> type.')  # noqa: E501  # fmt: skip

        node = cls._ensure_mapping(value=value, path=path)
        group_keys = set(node) & {'and', 'or', 'not'}
        if not group_keys:
            cls._ensure_index_below_limit(index=filter_count[0], limit=max_filters, resource='filters')
            filter = parse_leaf(node, path)
            filter_count[0] += 1

            return Criteria(filters=[filter]), 0

        if len(node) != 1:
            raise IntegrityError(message=f'{cls.__name__} {path} groups must contain exactly one group key.')

        group = next(iter(group_keys))
        if group == 'not':
            child, child_depth = cls._parse_where(
                value=node[group],
                parse_leaf=parse_leaf,
                max_filters=max_filters,
                max_criteria_depth=max_criteria_depth,
                depth=depth + 1,
                filter_count=filter_count,
                path=cls._where_child_path(path=path, group=group, index=None),
            )
            if child_depth + 1 > max_criteria_depth:
                raise IntegrityError(message=f'{cls.__name__} where exceeds maximum criteria depth of <<<{max_criteria_depth}>>>.')  # noqa: E501  # fmt: skip

            return ~child, child_depth + 1

        parsed = [
            cls._parse_where(
                value=child,
                parse_leaf=parse_leaf,
                max_filters=max_filters,
                max_criteria_depth=max_criteria_depth,
                depth=depth + 1,
                filter_count=filter_count,
                path=cls._where_child_path(path=path, group=group, index=index),
            )
            for index, child in cls._where_group_children(children=node[group], path=path, group=group)
        ]

        return cls._combine_where_group(parsed=parsed, group=group, max_criteria_depth=max_criteria_depth)

    @classmethod
    def _where_group_children(cls, *, children: object, path: str, group: str) -> list[tuple[int, object]]:
        """
        Read the children of an `and` or `or` group paired with their request indexes.

        Args:
            children (object): The raw group value, a list of expressions.
            path (str): The group location in the request.
            group (str): The boolean group, either `and` or `or`.

        Raises:
            IntegrityError: If the group is not a list of at least two expressions.

        Returns:
            list[tuple[int, object]]: The children paired with their indexes in request order.
        """
        if not isinstance(children, list) or len(children) < 2:
            raise IntegrityError(message=f'{cls.__name__} {cls._where_child_path(path=path, group=group, index=None)} must contain a list of at least two expressions.')  # noqa: E501  # fmt: skip

        return list(enumerate(children))

    @staticmethod
    def _where_child_path(*, path: str, group: str, index: int | None) -> str:
        """
        Format the location of a group or one of its children for error messages.

        Args:
            path (str): The parent expression location.
            group (str): The boolean group key.
            index (int | None): The child index, or `None` for the group itself and `not` children.

        Returns:
            str: The child location, for example `where.or[1]`.
        """
        return f'{path}.{group}' if index is None else f'{path}.{group}[{index}]'

    @classmethod
    def _combine_where_group(
        cls,
        *,
        parsed: list[tuple[Criteria, int]],
        group: str,
        max_criteria_depth: int,
    ) -> tuple[Criteria, int]:
        """
        Build a balanced binary criteria tree for an `and` or `or` group.

        Args:
            parsed (list[tuple[Criteria, int]]): Parsed children paired with their generated tree depths.
            group (str): The boolean group, either `and` or `or`.
            max_criteria_depth (int): Maximum depth of the generated criteria tree.

        Raises:
            IntegrityError: If the generated tree exceeds its depth limit.

        Returns:
            tuple[Criteria, int]: The combined criteria and its generated tree depth.
        """
        while len(parsed) > 1:
            combined: list[tuple[Criteria, int]] = []
            for index in range(0, len(parsed), 2):
                if index + 1 == len(parsed):
                    combined.append(parsed[index])
                    continue

                left, left_depth = parsed[index]
                right, right_depth = parsed[index + 1]
                combined_depth = max(left_depth, right_depth) + 1
                if combined_depth > max_criteria_depth:
                    raise IntegrityError(message=f'{cls.__name__} where exceeds maximum criteria depth of <<<{max_criteria_depth}>>>.')  # noqa: E501  # fmt: skip

                combined.append((left & right if group == 'and' else left | right, combined_depth))

            parsed = combined

        return parsed[0]

    @classmethod
    def _attach_where(
        cls,
        *,
        criteria: Criteria,
        where: Criteria,
        where_depth: int,
        max_criteria_depth: int,
    ) -> Criteria:
        """
        Combine a parsed `where` expression with the orders and pagination of the request.

        Args:
            criteria (Criteria): Criteria holding the request orders and pagination.
            where (Criteria): The parsed `where` expression.
            where_depth (int): Generated tree depth of the `where` expression.
            max_criteria_depth (int): Maximum depth of the generated criteria tree.

        Raises:
            IntegrityError: If attaching orders or pagination exceeds the depth limit.

        Returns:
            Criteria: The expression, combined with orders and pagination when present.
        """
        if not criteria.has_orders() and not criteria.has_page_size():
            return where

        if where_depth + 1 > max_criteria_depth:
            raise IntegrityError(message=f'{cls.__name__} where exceeds maximum criteria depth of <<<{max_criteria_depth}>>>.')  # noqa: E501  # fmt: skip

        return criteria & where

    @classmethod
    def _ensure_mapping(cls, *, value: object, path: str) -> Mapping[str, Any]:
        """
        Ensure a nested request value is a mapping with string keys.

        Args:
            value (object): The nested value.
            path (str): The nested value location in the request.

        Raises:
            IntegrityError: If the value is not a mapping.
            IntegrityError: If the mapping has non-string keys.

        Returns:
            Mapping[str, Any]: The validated mapping.
        """
        if not isinstance(value, Mapping):
            raise IntegrityError(message=f'{cls.__name__} {path} <<<{value}>>> must be a mapping. Got <<<{type(value).__name__}>>> type.')  # noqa: E501  # fmt: skip

        invalid_keys = [key for key in value if not isinstance(key, str)]
        if invalid_keys:
            raise IntegrityError(message=f'{cls.__name__} {path} keys <<<{", ".join(str(key) for key in invalid_keys)}>>> must be strings.')  # noqa: E501  # fmt: skip

        return cast('Mapping[str, Any]', value)
