"""
Converter from decoded request bodies to Criteria objects.
"""

from collections.abc import Mapping, Sequence
from math import isfinite
from typing import Any, ClassVar, cast

from criteria_pattern import Criteria, Direction, FieldReference, Filter, Operator, Order
from criteria_pattern.errors import (
    IntegrityError,
    InvalidColumnError,
    InvalidDirectionError,
    InvalidOperatorError,
    PaginationBoundsError,
)


class BodyToCriteriaConverter:
    """
    Convert mapping-based request bodies into `Criteria` objects.

    The expected body shape is a mapping with optional `filters` or `where`, `orders`, `page_size`, and `page_number`.
    Filters and orders are parsed with optional field and operator alias mapping before validation. `where` supports
    nested `and`, `or`, and `not` expressions as an alternative to the flat `filters` list. A request cannot contain
    both `filters` and `where`. Ordering and pagination apply to the complete expression.

    Example:
    ```python
    from criteria_pattern import Operator
    from criteria_pattern.converters import BodyToCriteriaConverter

    body = {
        'filters': [
            {'field': 'name', 'operator': 'EQUAL', 'value': 'Doe'},
            {'field': 'price', 'operator': 'GREATER_THAN', 'value': 10},
        ],
        'page_size': 20,
        'page_number': 1,
    }
    criteria = BodyToCriteriaConverter.convert(
        body=body,
        valid_fields=['name', 'price'],
        valid_operators=[Operator.EQUAL, Operator.GREATER],
    )
    print(criteria)
    # >>> Criteria(filters=[Filter(field=FilterField(value='name'), operator=FilterOperator(value=<Operator.EQUAL: 'EQUAL'>), value=FilterValue(value='Doe')), Filter(field=FilterField(value='price'), operator=FilterOperator(value=<Operator.GREATER: 'GREATER'>), value=FilterValue(value=10))], orders=[], page_size=20, page_number=1)
    ```
    """  # noqa: E501  # fmt: skip

    DEFAULT_MAX_FILTERS = 100
    DEFAULT_MAX_ORDERS = 100
    DEFAULT_MAX_IN_VALUES = 100
    DEFAULT_MAX_PAGE_SIZE = 1000
    DEFAULT_MAX_PAGE_NUMBER = 10000
    DEFAULT_MAX_OPERATOR_ALLOWLIST = len(Operator)
    DEFAULT_MAX_CRITERIA_DEPTH = 32

    _ALLOWED_BODY_KEYS: ClassVar[set[str]] = {'filters', 'where', 'orders', 'page_size', 'page_number'}
    _FILTER_KEYS: ClassVar[set[str]] = {'field', 'operator', 'value'}
    _ORDER_KEYS: ClassVar[set[str]] = {'field', 'direction'}
    _MISSING: ClassVar[object] = object()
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
    _DIRECTION_MAPPING: ClassVar[dict[str, Direction]] = {
        'ASC': Direction.ASC,
        'DESC': Direction.DESC,
    }

    @classmethod
    def convert(
        cls,
        *,
        body: Mapping[str, Any],
        fields_mapping: Mapping[str, str] | None = None,
        operator_mapping: Mapping[str, Operator] | None = None,
        allow_field_references: bool = False,
        allow_ignore_case: bool = False,
        check_field_injection: bool = True,
        check_operator_injection: bool = True,
        check_direction_injection: bool = True,
        check_pagination_bounds: bool = True,
        valid_fields: Sequence[str] | None = None,
        valid_operators: Sequence[Operator] | None = None,
        valid_directions: Sequence[Direction] | None = None,
        max_page_size: int = DEFAULT_MAX_PAGE_SIZE,
        max_page_number: int = DEFAULT_MAX_PAGE_NUMBER,
        max_filters: int = DEFAULT_MAX_FILTERS,
        max_orders: int = DEFAULT_MAX_ORDERS,
        max_in_values: int = DEFAULT_MAX_IN_VALUES,
        max_operator_allowlist: int = DEFAULT_MAX_OPERATOR_ALLOWLIST,
        max_criteria_depth: int = DEFAULT_MAX_CRITERIA_DEPTH,
    ) -> Criteria:
        """
        Convert a decoded body mapping into criteria.

        Validation is on by default. Each `valid_*` allowlist is complete; omitting it or passing `[]` denies that
        dimension. `fields_mapping` and `operator_mapping` are applied before validation.

        A `where` expression is a filter mapping, an `and` or `or` mapping containing at least two expressions, or a
        `not` mapping containing one expression. The mappings and allowlists apply to every filter in the tree. The
        `filters` and `where` keys are mutually exclusive, including when `filters` is empty.

        With `allow_field_references=True`, an operand containing only a `field` key references another field on the
        same row. This also applies to bounds of ranges and items of membership lists. Field mappings and allowlists
        apply to all referenced fields.

        With `allow_ignore_case=True`, leaves in `filters` or `where` can set `ignore_case` to a boolean.
        Field aliases, operator aliases, and their allowlists continue to apply to those leaves.

        Args:
            body (Mapping[str, Any]): Decoded body (`filters` or `where`, `orders`, `page_size`, `page_number`).
            fields_mapping (Mapping[str, str], optional): Public field names mapped to internal names.
            operator_mapping (Mapping[str, Operator], optional): Extra operator aliases for the body parser.
            allow_field_references (bool, optional): Interpret a value containing only `field` as a reference. Default
            `False`.
            allow_ignore_case (bool, optional): Accept an ignore_case boolean on filter leaves. Default `False`.
            check_field_injection (bool, optional): Validate fields against `valid_fields`. Default `True`.
            check_operator_injection (bool, optional): Validate operators against `valid_operators`. Default `True`.
            check_direction_injection (bool, optional): Validate directions against `valid_directions`. Default `True`.
            check_pagination_bounds (bool, optional): Cap `page_size` and `page_number`. Default `True`.
            valid_fields (Sequence[str], optional): Allowed field names after mapping; omitted or `[]` allows none.
            valid_operators (Sequence[Operator], optional): Allowed operators; omitted or `[]` allows none.
            valid_directions (Sequence[Direction], optional): Allowed directions; omitted or `[]` allows none.
            max_page_size (int, optional): Max `page_size`. Default `1000`.
            max_page_number (int, optional): Max `page_number`. Default `10000`.
            max_filters (int, optional): Max filters in the body, including all `where` leaves. Default `100`.
            max_orders (int, optional): Max orders in the body. Default `100`.
            max_in_values (int, optional): Max values per `IN`, `NOT_IN`, `OVERLAPS`, or `NOT_OVERLAPS` list. Default
            `100`.
            max_operator_allowlist (int, optional): Max size of `valid_operators` when set. Default `len(Operator)`.
            max_criteria_depth (int, optional): Max request nesting and generated criteria depth for `where`. The
            generated depth includes the node used to attach orders or pagination when present. Default `32`.

        Raises:
            IntegrityError: If the body is invalid.
            IntegrityError: If a structural limit is exceeded.
            InvalidColumnError: Field not allowed when `check_field_injection` is enabled.
            InvalidOperatorError: Operator not allowed when `check_operator_injection` is enabled.
            InvalidDirectionError: Direction not allowed when `check_direction_injection` is enabled.
            PaginationBoundsError: If page size exceeds `max_page_size` when bounds checking is enabled.
            PaginationBoundsError: If page number exceeds `max_page_number` when bounds checking is enabled.

        Returns:
            Criteria: Parsed criteria.

        Example:
        ```python
        from criteria_pattern import Operator
        from criteria_pattern.converters import BodyToCriteriaConverter

        criteria = BodyToCriteriaConverter.convert(
            body={
                'where': {
                    'and': [
                        {'field': 'status', 'operator': 'EQUAL', 'value': 'ACTIVE'},
                        {
                            'or': [
                                {'field': 'role', 'operator': 'EQUAL', 'value': 'ADMIN'},
                                {'field': 'role', 'operator': 'EQUAL', 'value': 'OWNER'},
                            ]
                        },
                    ],
                },
            },
            valid_fields=['status', 'role'],
            valid_operators=[Operator.EQUAL],
        )
        ```
        """
        fields_mapping = fields_mapping or {}
        operator_mapping = cls._build_operator_mapping(mapping=operator_mapping)
        body_mapping = cls._validate_body(body=body)
        if 'filters' in body_mapping and 'where' in body_mapping:
            raise IntegrityError(message='BodyToCriteriaConverter body cannot contain both filters and where.')

        criteria = Criteria(
            filters=cls._parse_filters(
                value=body_mapping.get('filters'),
                fields_mapping=fields_mapping,
                operator_mapping=operator_mapping,
                allow_field_references=allow_field_references,
                allow_ignore_case=allow_ignore_case,
                max_filters=max_filters,
                max_in_values=max_in_values,
            )
            or None,
            orders=cls._parse_orders(
                value=body_mapping.get('orders'),
                fields_mapping=fields_mapping,
                max_orders=max_orders,
            )
            or None,
            page_size=body_mapping.get('page_size'),
            page_number=body_mapping.get('page_number'),
        )

        if 'where' in body_mapping:
            where, where_depth = cls._parse_where(
                value=body_mapping['where'],
                fields_mapping=fields_mapping,
                operator_mapping=operator_mapping,
                allow_field_references=allow_field_references,
                allow_ignore_case=allow_ignore_case,
                max_filters=max_filters,
                max_in_values=max_in_values,
                max_criteria_depth=max_criteria_depth,
                depth=0,
                filter_count=[0],
                path='where',
            )
            if criteria.has_orders() or criteria.has_page_size():
                if where_depth + 1 > max_criteria_depth:
                    raise IntegrityError(message=f'BodyToCriteriaConverter where exceeds maximum criteria depth of <<<{max_criteria_depth}>>>.')  # noqa: E501  # fmt: skip

                criteria = criteria & where

            else:
                criteria = where

        if check_operator_injection and valid_operators is not None:
            cls._ensure_operator_allowlist_size(
                operators=valid_operators,
                limit=max_operator_allowlist,
            )

        if check_field_injection:
            cls._validate_criteria(
                criteria=criteria,
                columns_mapping={},
                valid_columns=list(valid_fields) if valid_fields is not None else [],
            )

        if check_operator_injection:
            cls._validate_operators(
                criteria=criteria,
                valid_operators=list(valid_operators) if valid_operators is not None else [],
            )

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

        return criteria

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
    def _validate_operators(cls, *, criteria: Criteria, valid_operators: Sequence[Operator]) -> None:
        """
        Validate criteria filter operators against an allowlist.

        Args:
            criteria (Criteria): Criteria to validate.
            valid_operators (Sequence[Operator]): Allowed operators.

        Raises:
            InvalidOperatorError: If an operator is not allowed.
        """
        for filter in criteria.filters:
            if filter.operator not in valid_operators:
                raise InvalidOperatorError(operator=Operator(value=filter.operator), valid_operators=valid_operators)

    @classmethod
    def _validate_directions(cls, *, criteria: Criteria, valid_directions: Sequence[Direction]) -> None:
        """
        Validate criteria order directions against an allowlist.

        Args:
            criteria (Criteria): Criteria to validate.
            valid_directions (Sequence[Direction]): Allowed directions.

        Raises:
            InvalidDirectionError: If a direction is not allowed.
        """
        for order in criteria.orders:
            if order.direction not in valid_directions:
                raise InvalidDirectionError(direction=Direction(value=order.direction), valid_directions=valid_directions)  # noqa: E501  # fmt: skip

    @classmethod
    def _validate_pagination_bounds(cls, *, criteria: Criteria, max_page_size: int, max_page_number: int) -> None:
        """
        Validate pagination parameters against configured maxima.

        Args:
            criteria (Criteria): Criteria to validate.
            max_page_size (int): Maximum allowed page_size.
            max_page_number (int): Maximum allowed page_number.

        Raises:
            PaginationBoundsError: If page size exceeds its maximum.
            PaginationBoundsError: If page number exceeds its maximum.
        """
        if criteria.page_size is not None and criteria.page_size > max_page_size:
            raise PaginationBoundsError(parameter='page_size', value=criteria.page_size, max_value=max_page_size)

        if criteria.page_number is not None and criteria.page_number > max_page_number:
            raise PaginationBoundsError(parameter='page_number', value=criteria.page_number, max_value=max_page_number)

    @classmethod
    def _validate_body(cls, *, body: Mapping[str, Any]) -> Mapping[str, Any]:
        """
        Validate the body mapping.

        Args:
            body (Mapping[str, Any]): The decoded body dictionary.

        Raises:
            IntegrityError: If the body is not a mapping.
            IntegrityError: If the body has non-string keys.
            IntegrityError: If the body has unsupported keys.

        Returns:
            Mapping[str, Any]: The validated body mapping.
        """
        body_object: object = body
        if not isinstance(body_object, Mapping):
            raise IntegrityError(message=f'BodyToCriteriaConverter body <<<{body_object}>>> must be a mapping. Got <<<{type(body_object).__name__}>>> type.')  # noqa: E501  # fmt: skip

        body_mapping = body_object
        invalid_keys = [key for key in body_mapping if not isinstance(key, str)]
        if invalid_keys:
            raise IntegrityError(message=f'BodyToCriteriaConverter body keys <<<{", ".join(str(key) for key in invalid_keys)}>>> must be strings.')  # noqa: E501  # fmt: skip

        typed_body = body_mapping
        cls._validate_keys(
            keys=set(typed_body),
            allowed_keys=cls._ALLOWED_BODY_KEYS,
            required_keys=set(),
            path='body',
        )

        return typed_body

    @classmethod
    def _build_operator_mapping(cls, *, mapping: Mapping[str, Operator] | None) -> dict[str, Operator]:
        """
        Build the normalized operator alias mapping.

        Args:
            mapping (Mapping[str, Operator], optional): Custom operator mapping.

        Returns:
            dict[str, Operator]: The normalized operator mapping.
        """
        operator_mapping = {
            cls._normalize_operator_key(operator=operator): operator for operator in cls._OPERATOR_MAPPING.values()
        }
        operator_mapping.update(
            {cls._normalize_operator_key(operator=alias): operator for alias, operator in cls._OPERATOR_MAPPING.items()}
        )

        for alias, operator in (mapping or {}).items():
            operator_mapping[cls._normalize_operator_key(operator=alias)] = operator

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
    def _parse_filters(
        cls,
        *,
        value: object,
        fields_mapping: Mapping[str, str],
        operator_mapping: Mapping[str, Operator],
        allow_field_references: bool,
        allow_ignore_case: bool,
        max_filters: int,
        max_in_values: int,
    ) -> list[Filter[Any]]:
        """
        Parse body filters into `Filter` objects.

        Args:
            value (object): The raw filters body value.
            fields_mapping (Mapping[str, str]): The mapping of external to internal field names.
            operator_mapping (Mapping[str, Operator]): The operator mapping.
            allow_field_references (bool): Interpret reference-shaped values as field references.
            allow_ignore_case (bool): Accept the ignore_case key on filter leaves.
            max_filters (int): Maximum number of filters.
            max_in_values (int): Maximum number of values in a membership or overlap filter.

        Raises:
            IntegrityError: If filters are not a list.
            IntegrityError: If the number of filters exceeds its limit.
            IntegrityError: If a filter body is not a mapping.
            IntegrityError: If a filter body has invalid keys.
            IntegrityError: If a filter operator is unsupported.
            IntegrityError: If a filter field is invalid.
            IntegrityError: If a filter value is invalid.
            IntegrityError: If a filter value exceeds its size limit.

        Returns:
            list[Filter[Any]]: The parsed filters.
        """
        if value is None:
            return []

        if not isinstance(value, list):
            raise IntegrityError(message=f'BodyToCriteriaConverter filters <<<{value}>>> must be a list. Got <<<{type(value).__name__}>>> type.')  # noqa: E501 # fmt: skip

        filters: list[Filter[Any]] = []
        for index, item in enumerate(value):
            cls._ensure_index_below_limit(
                index=index,
                limit=max_filters,
                resource='filters',
            )
            filters.append(
                cls._parse_filter(
                    value=item,
                    path=f'filters[{index}]',
                    fields_mapping=fields_mapping,
                    operator_mapping=operator_mapping,
                    allow_field_references=allow_field_references,
                    allow_ignore_case=allow_ignore_case,
                    max_in_values=max_in_values,
                )
            )

        return filters

    @classmethod
    def _parse_filter(
        cls,
        *,
        value: object,
        path: str,
        fields_mapping: Mapping[str, str],
        operator_mapping: Mapping[str, Operator],
        allow_field_references: bool,
        allow_ignore_case: bool,
        max_in_values: int,
    ) -> Filter[Any]:
        """
        Parse one filter using its body path for validation errors.

        Args:
            value (object): The raw filter mapping.
            path (str): The filter location in the request body.
            fields_mapping (Mapping[str, str]): External field names mapped to internal names.
            operator_mapping (Mapping[str, Operator]): Operator aliases mapped to operators.
            allow_field_references (bool): Interpret reference-shaped values as field references.
            allow_ignore_case (bool): Accept the ignore_case key on filter leaves.
            max_in_values (int): Maximum number of values in a membership or overlap filter.

        Raises:
            IntegrityError: If the filter or its values are invalid.

        Returns:
            Filter[Any]: The parsed filter.
        """
        filter_body = cls._validate_filter_body(value=value, path=path, allow_ignore_case=allow_ignore_case)
        operator = cls._parse_operator(value=filter_body['operator'], path=path, operator_mapping=operator_mapping)
        raw_field = filter_body['field']
        field = fields_mapping.get(raw_field, raw_field) if isinstance(raw_field, str) else raw_field
        raw_value = filter_body.get('value', cls._MISSING)
        if allow_field_references:
            raw_value = cls._parse_field_reference(value=raw_value, fields_mapping=fields_mapping, path=path)

        if isinstance(raw_value, FieldReference):
            if operator.is_membership():
                cls._ensure_sequence_size(
                    values=[raw_value],
                    limit=max_in_values,
                    resource=f'IN values for filter <<<{path}>>>',
                )

            parsed_value = raw_value

        else:
            parsed_value = cls._parse_filter_value(
                value=raw_value,
                operator=operator,
                path=path,
                max_in_values=max_in_values,
            )

            if allow_field_references and operator.accepts_reference_list():
                parsed_value = [
                    cls._parse_field_reference(value=item, fields_mapping=fields_mapping, path=f'{path}.value[{index}]')
                    for index, item in enumerate(cast('list[object]', parsed_value))
                ]

        try:
            return Filter.from_primitives(
                primitives={
                    'field': field,
                    'operator': operator,
                    'value': parsed_value,
                    'ignore_case': filter_body.get('ignore_case', False),
                },
            )

        except IntegrityError as error:
            if path.startswith('where'):
                raise IntegrityError(message=f'BodyToCriteriaConverter filter <<<{path}>>>: {error}') from error

            raise error

    @staticmethod
    def _parse_field_reference(*, value: object, fields_mapping: Mapping[str, str], path: str) -> object:
        """
        Decode an opted-in `{'field': name}` operand using the request field mapping.

        Args:
            value (object): Decoded filter operand.
            fields_mapping (Mapping[str, str]): Public field names mapped to internal names.
            path (str): Location of the operand in the request body.

        Raises:
            IntegrityError: If the reference field is invalid. The message includes the request path and field rules.

        Returns:
            object: A field reference for the opted-in shape, or the original operand.
        """
        if not isinstance(value, Mapping) or value.keys() != {'field'}:
            return value

        raw_field = value['field']
        field = fields_mapping.get(raw_field, raw_field) if isinstance(raw_field, str) else raw_field
        try:
            return FieldReference(field=field)

        except IntegrityError as error:
            raise IntegrityError(message=f'BodyToCriteriaConverter filter <<<{path}>>> reference field must be a string that is non-empty, trimmed, and printable.') from error  # noqa: E501  # fmt: skip

    @classmethod
    def _parse_where(
        cls,
        *,
        value: object,
        fields_mapping: Mapping[str, str],
        operator_mapping: Mapping[str, Operator],
        allow_field_references: bool,
        allow_ignore_case: bool,
        max_filters: int,
        max_in_values: int,
        max_criteria_depth: int,
        depth: int,
        filter_count: list[int],
        path: str,
    ) -> tuple[Criteria, int]:
        """
        Parse a bounded boolean expression into a criteria tree.

        Args:
            value (object): The expression to parse.
            fields_mapping (Mapping[str, str]): External field names mapped to internal names.
            operator_mapping (Mapping[str, Operator]): Operator aliases mapped to operators.
            allow_field_references (bool): Interpret reference-shaped values as field references.
            allow_ignore_case (bool): Accept the ignore_case key on filter leaves.
            max_filters (int): Maximum number of filter leaves across the expression.
            max_in_values (int): Maximum number of values in a membership or overlap filter.
            max_criteria_depth (int): Maximum request nesting and generated criteria depth.
            depth (int): Current request nesting depth, with the root at zero.
            filter_count (list[int]): Shared single-item counter for parsed filter leaves.
            path (str): The expression location in the request body.

        Raises:
            IntegrityError: If the expression is malformed or exceeds a structural limit.

        Returns:
            tuple[Criteria, int]: The parsed criteria and its generated tree depth, with a leaf at zero.
        """
        if depth > max_criteria_depth:
            raise IntegrityError(message=f'BodyToCriteriaConverter where exceeds maximum criteria depth of <<<{max_criteria_depth}>>>.')  # noqa: E501  # fmt: skip

        if not isinstance(value, Mapping):
            raise IntegrityError(message=f'BodyToCriteriaConverter {path} must be a mapping. Got <<<{type(value).__name__}>>> type.')  # noqa: E501  # fmt: skip

        node = cls._ensure_mapping(value=value, path=path)
        group_keys = set(node) & {'and', 'or', 'not'}
        if not group_keys:
            cls._ensure_index_below_limit(index=filter_count[0], limit=max_filters, resource='filters')
            filter = cls._parse_filter(
                value=node,
                path=path,
                fields_mapping=fields_mapping,
                operator_mapping=operator_mapping,
                allow_field_references=allow_field_references,
                allow_ignore_case=allow_ignore_case,
                max_in_values=max_in_values,
            )
            filter_count[0] += 1

            return Criteria(filters=[filter]), 0

        if len(node) != 1:
            raise IntegrityError(message=f'BodyToCriteriaConverter {path} groups must contain exactly one group key.')

        group = next(iter(group_keys))
        if group == 'not':
            child, child_depth = cls._parse_where(
                value=node[group],
                fields_mapping=fields_mapping,
                operator_mapping=operator_mapping,
                allow_field_references=allow_field_references,
                allow_ignore_case=allow_ignore_case,
                max_filters=max_filters,
                max_in_values=max_in_values,
                max_criteria_depth=max_criteria_depth,
                depth=depth + 1,
                filter_count=filter_count,
                path=f'{path}.not',
            )
            if child_depth + 1 > max_criteria_depth:
                raise IntegrityError(message=f'BodyToCriteriaConverter where exceeds maximum criteria depth of <<<{max_criteria_depth}>>>.')  # noqa: E501  # fmt: skip

            return ~child, child_depth + 1

        children = node[group]
        if not isinstance(children, list) or len(children) < 2:
            raise IntegrityError(message=f'BodyToCriteriaConverter {path}.{group} must contain a list of at least two expressions.')  # noqa: E501  # fmt: skip

        parsed = [
            cls._parse_where(
                value=child,
                fields_mapping=fields_mapping,
                operator_mapping=operator_mapping,
                allow_field_references=allow_field_references,
                allow_ignore_case=allow_ignore_case,
                max_filters=max_filters,
                max_in_values=max_in_values,
                max_criteria_depth=max_criteria_depth,
                depth=depth + 1,
                filter_count=filter_count,
                path=f'{path}.{group}[{index}]',
            )
            for index, child in enumerate(children)
        ]

        return cls._combine_where_group(parsed=parsed, group=group, max_criteria_depth=max_criteria_depth)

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
                    raise IntegrityError(message=f'BodyToCriteriaConverter where exceeds maximum criteria depth of <<<{max_criteria_depth}>>>.')  # noqa: E501  # fmt: skip

                combined.append((left & right if group == 'and' else left | right, combined_depth))

            parsed = combined

        return parsed[0]

    @classmethod
    def _validate_filter_body(cls, *, value: object, path: str, allow_ignore_case: bool) -> Mapping[str, Any]:
        """
        Validate a filter body.

        Args:
            value (object): The raw filter body value.
            path (str): The filter body path.
            allow_ignore_case (bool): Accept the ignore_case key.

        Raises:
            IntegrityError: If the filter body is not a mapping.
            IntegrityError: If a key is not a string.
            IntegrityError: If a required key is missing.
            IntegrityError: If an unsupported key is provided.

        Returns:
            Mapping[str, Any]: The validated filter body.
        """
        filter_body = cls._ensure_mapping(value=value, path=path)
        cls._validate_keys(
            keys=set(filter_body),
            allowed_keys=cls._FILTER_KEYS | {'ignore_case'} if allow_ignore_case else cls._FILTER_KEYS,
            required_keys={'field', 'operator'},
            path=path,
        )

        return filter_body

    @classmethod
    def _parse_operator(
        cls,
        *,
        value: object,
        path: str,
        operator_mapping: Mapping[str, Operator],
    ) -> Operator:
        """
        Parse a filter operator.

        Args:
            value (object): The raw operator value.
            path (str): The filter body path.
            operator_mapping (Mapping[str, Operator]): The operator mapping.

        Raises:
            IntegrityError: If the operator has an unsupported type.
            IntegrityError: If the operator string is unsupported.

        Returns:
            Operator: The parsed operator.
        """
        if isinstance(value, Operator):
            return value

        if not isinstance(value, str):
            raise IntegrityError(message=f'BodyToCriteriaConverter filter <<<{path}>>> has unsupported operator <<<{value}>>>.')  # noqa: E501  # fmt: skip

        operator = operator_mapping.get(cls._normalize_operator_key(operator=value))
        if operator is None:
            raise IntegrityError(message=f'BodyToCriteriaConverter filter <<<{path}>>> has unsupported operator <<<{value}>>>.')  # noqa: E501  # fmt: skip

        return operator

    @classmethod
    def _parse_filter_value(cls, *, value: object, operator: Operator, path: str, max_in_values: int) -> object:
        """
        Parse a filter value according to operator value-shape requirements.

        Args:
            value (object): The raw filter value.
            operator (Operator): The parsed operator.
            path (str): The filter body path.
            max_in_values (int): Maximum number of values in a membership or overlap filter.

        Raises:
            IntegrityError: If the filter value is missing.
            IntegrityError: If a range value does not contain exactly two items.
            IntegrityError: If a list value is empty.
            IntegrityError: If a list value has an invalid type.
            IntegrityError: If a list value exceeds its size limit.
            IntegrityError: If overlap values are invalid.

        Returns:
            object: The parsed filter value.
        """
        if operator.is_null_check():
            return None

        if value is cls._MISSING:
            raise IntegrityError(message=f'BodyToCriteriaConverter filter <<<{path}>>> has missing value.')

        if operator.is_range():
            return cls._parse_between_value(value=value, path=path)

        if operator.is_membership():
            return cls._parse_list_value(value=value, path=path, max_in_values=max_in_values)

        if operator.is_overlap():
            values = cls._parse_list_value(value=value, path=path, max_in_values=max_in_values)

            try:
                return cls._validate_overlap_values(value=values)

            except IntegrityError as error:
                if path.startswith('where'):
                    raise IntegrityError(message=f'BodyToCriteriaConverter filter <<<{path}>>>: {error}') from error

                raise

        return value

    @staticmethod
    def _parse_between_value(*, value: object, path: str) -> list[Any]:
        """
        Parse a BETWEEN filter value.

        Args:
            value (object): The raw filter value.
            path (str): The filter body path.

        Raises:
            IntegrityError: If the value is neither a list nor a tuple.
            IntegrityError: If the value does not contain exactly two items.

        Returns:
            list[Any]: The parsed BETWEEN values.
        """
        if not isinstance(value, (list, tuple)) or len(value) != 2:
            raise IntegrityError(message=f'BodyToCriteriaConverter filter <<<{path}>>> expects exactly two values for BETWEEN operators.')  # noqa: E501  # fmt: skip

        return list(value)

    @classmethod
    def _parse_list_value(cls, *, value: object, path: str, max_in_values: int) -> list[Any]:
        """
        Parse a list-valued filter.

        Args:
            value (object): The raw filter value.
            path (str): The filter body path.
            max_in_values (int): Maximum number of values in the list.

        Raises:
            IntegrityError: If the value is neither a list nor a tuple.
            IntegrityError: If the list is empty.
            IntegrityError: If the list exceeds its size limit.

        Returns:
            list[Any]: The parsed list values.
        """
        if not isinstance(value, (list, tuple)) or not value:
            raise IntegrityError(message=f'BodyToCriteriaConverter filter <<<{path}>>> expects at least one value for IN operators.')  # noqa: E501  # fmt: skip

        parsed_values = list(value)
        cls._ensure_sequence_size(
            values=parsed_values,
            limit=max_in_values,
            resource=f'IN values for filter <<<{path}>>>',
        )

        return parsed_values

    @classmethod
    def _parse_orders(cls, *, value: object, fields_mapping: Mapping[str, str], max_orders: int) -> list[Order]:
        """
        Parse body orders into `Order` objects.

        Args:
            value (object): The raw orders body value.
            fields_mapping (Mapping[str, str]): The mapping of external to internal field names.

        Raises:
            IntegrityError: If orders are not a list.
            IntegrityError: If the number of orders exceeds its limit.
            IntegrityError: If an order body is invalid.
            IntegrityError: If an order field is invalid.
            IntegrityError: If an order direction is unsupported.

        Returns:
            list[Order]: The parsed orders.
        """
        if value is None:
            return []

        if not isinstance(value, list):
            raise IntegrityError(message=f'BodyToCriteriaConverter orders <<<{value}>>> must be a list. Got <<<{type(value).__name__}>>> type.')  # noqa: E501  # fmt: skip

        orders: list[Order] = []
        for index, item in enumerate(value):
            cls._ensure_index_below_limit(
                index=index,
                limit=max_orders,
                resource='orders',
            )
            order_body = cls._validate_order_body(value=item, index=index)
            raw_field = order_body['field']
            field = fields_mapping.get(raw_field, raw_field) if isinstance(raw_field, str) else raw_field
            orders.append(
                Order.from_primitives(
                    primitives={
                        'field': field,
                        'direction': cls._parse_direction(value=order_body['direction'], index=index),
                    }
                )
            )

        return orders

    @classmethod
    def _validate_order_body(cls, *, value: object, index: int) -> Mapping[str, Any]:
        """
        Validate an order body.

        Args:
            value (object): The raw order body value.
            index (int): The order index.

        Raises:
            IntegrityError: If the order body is not a mapping.
            IntegrityError: If a key is not a string.
            IntegrityError: If a required key is missing.
            IntegrityError: If an unsupported key is provided.

        Returns:
            Mapping[str, Any]: The validated order body.
        """
        order_body = cls._ensure_mapping(value=value, path=f'orders[{index}]')
        cls._validate_keys(
            keys=set(order_body),
            allowed_keys=cls._ORDER_KEYS,
            required_keys=cls._ORDER_KEYS,
            path=f'orders[{index}]',
        )

        return order_body

    @classmethod
    def _parse_direction(cls, *, value: object, index: int) -> Direction:
        """
        Parse an order direction.

        Args:
            value (object): The raw direction value.
            index (int): The order index.

        Raises:
            IntegrityError: If the direction has an unsupported type.
            IntegrityError: If the direction string is unsupported.

        Returns:
            Direction: The parsed direction.
        """
        if isinstance(value, Direction):
            return value

        if not isinstance(value, str):
            raise IntegrityError(message=f'BodyToCriteriaConverter order <<<orders[{index}]>>> has unsupported direction <<<{value}>>>.')  # noqa: E501  # fmt: skip

        direction = cls._DIRECTION_MAPPING.get(value.strip().upper())
        if direction is None:
            raise IntegrityError(message=f'BodyToCriteriaConverter order <<<orders[{index}]>>> has unsupported direction <<<{value}>>>.')  # noqa: E501  # fmt: skip

        return direction

    @classmethod
    def _ensure_mapping(cls, *, value: object, path: str) -> Mapping[str, Any]:
        """
        Ensure a nested body value is a mapping.

        Args:
            value (object): The nested value.
            path (str): The nested body path.

        Raises:
            IntegrityError: If the value is not a mapping.
            IntegrityError: If the mapping has non-string keys.

        Returns:
            Mapping[str, Any]: The validated mapping.
        """
        if not isinstance(value, Mapping):
            raise IntegrityError(message=f'BodyToCriteriaConverter {path} <<<{value}>>> must be a mapping. Got <<<{type(value).__name__}>>> type.')  # noqa: E501  # fmt: skip

        invalid_keys = [key for key in value if not isinstance(key, str)]
        if invalid_keys:
            raise IntegrityError(message=f'BodyToCriteriaConverter {path} keys <<<{", ".join(str(key) for key in invalid_keys)}>>> must be strings.')  # noqa: E501  # fmt: skip

        return cast(Mapping[str, Any], value)

    @staticmethod
    def _validate_keys(*, keys: set[str], allowed_keys: set[str], required_keys: set[str], path: str) -> None:
        """
        Validate mapping keys.

        Args:
            keys (set[str]): The provided keys.
            allowed_keys (set[str]): The allowed keys.
            required_keys (set[str]): The required keys.
            path (str): The body path.

        Raises:
            IntegrityError: If required keys are missing.
            IntegrityError: If unknown keys are provided.
        """
        missing_keys = required_keys - keys
        if missing_keys:
            raise IntegrityError(message=f'BodyToCriteriaConverter {path} has missing keys <<<{", ".join(sorted(missing_keys))}>>>.')  # noqa: E501  # fmt: skip

        unknown_keys = keys - allowed_keys
        if unknown_keys:
            raise IntegrityError(message=f'BodyToCriteriaConverter {path} has unsupported keys <<<{", ".join(sorted(unknown_keys))}>>>.')  # noqa: E501  # fmt: skip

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

    @classmethod
    def _ensure_operator_allowlist_size(
        cls,
        *,
        operators: Sequence[Operator],
        limit: int,
    ) -> None:
        """
        Ensure an explicit operator allowlist does not exceed a configured maximum.

        Args:
            operators (Sequence[Operator]): Operator allowlist provided by the caller.
            limit (int): Maximum allowed operators in the allowlist.

        Raises:
            IntegrityError: If the allowlist exceeds the limit.
        """
        if len(operators) > limit:
            raise IntegrityError(message=f'{cls.__name__} valid_operators exceeds maximum limit of <<<{limit}>>>.')  # noqa: E501  # fmt: skip

    @staticmethod
    def _validate_overlap_values(*, value: object) -> list[Any]:
        """
        Validate the values supplied to an overlap filter.

        Args:
            value (object): Non-empty list or tuple of strings, integers, finite floats, or booleans of one type.

        Raises:
            IntegrityError: If the value is neither a list nor a tuple.
            IntegrityError: If the list is empty.
            IntegrityError: If values are not all of one supported scalar type.
            IntegrityError: If values are floats and any are not finite.

        Returns:
            list[Any]: Validated values as a list.
        """
        if not isinstance(value, (list, tuple)) or not value:
            raise IntegrityError(message='OVERLAPS and NOT_OVERLAPS require a non-empty list of values.')

        item_type = type(value[0])
        if item_type not in (str, int, float, bool) or any(type(item) is not item_type for item in value):
            raise IntegrityError(message='OVERLAPS and NOT_OVERLAPS require values of one supported scalar type.')

        if item_type is float and not all(isfinite(item) for item in value):
            raise IntegrityError(message='OVERLAPS and NOT_OVERLAPS require finite numeric values.')

        return list(value)
