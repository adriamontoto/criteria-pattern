"""
Converter from structured URL query parameters to Criteria objects.
"""

from collections.abc import Mapping, Sequence
from re import Pattern, compile as re_compile
from sys import version_info

if version_info >= (3, 12):
    from typing import override  # pragma: no cover
else:
    from typing_extensions import override  # pragma: no cover

from typing import Any, ClassVar, cast
from urllib.parse import parse_qs, urlparse

from criteria_pattern import Criteria, Direction, FieldReference, Filter, Operator, Order
from criteria_pattern.errors import IntegrityError

from ._base_url_converter import BaseUrlConverter
from .filter_field_rule import FilterFieldRule


class UrlToCriteriaConverter(BaseUrlConverter):
    """
    Convert structured URL query parameters into `Criteria` objects.

    The converter expects bracketed parameter names such as `filters[0][field]`, `filters[0][operator]`,
    `filters[0][value]`, `orders[0][field]`, and `orders[0][direction]`. Nested `and`, `or`, and `not` expressions use
    bracketed `where[...]` parameters instead of `filters`. Values are parsed into Python primitives where possible before
    filters are created.

    Example:
    ```python
    from criteria_pattern import Direction, Operator
    from criteria_pattern.converters import UrlToCriteriaConverter

    url = 'https://api.example.com/users?filters[0][field]=name&filters[0][operator]=EQUAL&filters[0][value]=Doe&filters[1][field]=age&filters[1][operator]=GREATER_OR_EQUAL&filters[1][value]=18&orders[1][field]=age&orders[1][direction]=DESC'
    criteria = UrlToCriteriaConverter.convert(
        url=url,
        valid_fields=['name', 'age'],
        valid_operators=[Operator.EQUAL, Operator.GREATER_OR_EQUAL],
        valid_directions=[Direction.DESC],
    )
    print(criteria)
    # >>> Criteria(filters=[Filter(field=FilterField(value='name'), operator=FilterOperator(value=<Operator.EQUAL: 'EQUAL'>), value=FilterValue(value='Doe')), Filter(field=FilterField(value='age'), operator=FilterOperator(value=<Operator.GREATER_OR_EQUAL: 'GREATER OR EQUAL'>), value=FilterValue(value=18))], orders=[Order(direction=OrderDirection(value=<Direction.DESC: 'DESC'>), field=OrderField(value='age'))], page_number=None, page_size=None)
    ```
    """  # noqa: E501  # fmt: skip

    DEFAULT_MAX_FILTERS = 100
    DEFAULT_MAX_ORDERS = 100
    DEFAULT_MAX_IN_VALUES = 100
    DEFAULT_MAX_PAGE_SIZE = 1000
    DEFAULT_MAX_PAGE_NUMBER = 10000
    DEFAULT_MAX_OPERATOR_ALLOWLIST = len(Operator)
    DEFAULT_MAX_CRITERIA_DEPTH = 32

    _DIRECTION_MAPPING: ClassVar[dict[str, Direction]] = {
        'ASC': Direction.ASC,
        'DESC': Direction.DESC,
    }

    _FILTERS_REGEX: ClassVar[Pattern[str]] = re_compile(pattern=r'^filters\[(\w+)]\[(\w+)](?:\[(\w+)])?$')
    _ORDERS_REGEX: ClassVar[Pattern[str]] = re_compile(pattern=r'^orders\[(\w+)]\[(\w+)]$')
    _WHERE_REGEX: ClassVar[Pattern[str]] = re_compile(pattern=r'^where((?:\[[^\[\]]+])+)$')
    _WHERE_SEGMENT_REGEX: ClassVar[Pattern[str]] = re_compile(pattern=r'\[([^\[\]]+)]')
    _FILTER_KEYS: ClassVar[frozenset[str]] = frozenset({'field', 'operator', 'value', 'value_field', 'ignore_case'})
    _NUMBERED_KEYS: ClassVar[frozenset[str]] = frozenset({'value', 'value_field'})
    _ORDER_KEYS: ClassVar[frozenset[str]] = frozenset({'field', 'direction'})

    @classmethod
    def convert(
        cls,
        *,
        url: str,
        fields_mapping: Mapping[str, str] | None = None,
        operator_mapping: Mapping[str, Operator] | None = None,
        allow_field_references: bool = False,
        allow_ignore_case: bool = False,
        ignore_case_fields: Sequence[str] | None = None,
        field_rules: Mapping[str, FilterFieldRule] | None = None,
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
        Convert a URL containing structured query parameters into criteria.

        Validation is on by default. Each `valid_*` allowlist is complete; omitting it or passing `[]` denies that
        dimension. `fields_mapping` and `operator_mapping` are applied before validation.

        Operator names are matched without regard to case, spaces, or hyphens. Besides the canonical `Operator` names,
        the converter accepts the same built-in aliases as `BodyToCriteriaConverter`, such as `GT`, `GTE`, and `NE`.

        With `allow_field_references=True`, a filter can send `filters[n][value_field]` instead of `filters[n][value]`
        to compare against another field on the same row. Range and membership operators take comma-separated field
        names. To mix literals and references, number each operand position instead, for example
        `filters[n][value][0]=5&filters[n][value_field][1]=max_price`. Field mappings and `valid_fields` apply to every
        referenced field.

        Nested boolean expressions use bracketed `where` parameters instead of `filters`, for example
        `where[or][0][field]=role` or `where[or][1][not][field]=status`. An `and` or `or` group holds at least two
        numbered expressions and a `not` group holds one. Each group acts as a pair of parentheses, and every leaf
        accepts the same keys as a `filters[n]` entry. A URL cannot contain both `filters` and `where`; orders and
        pagination apply to the whole expression.

        Args:
            url (str): URL with bracketed parameters (`filters[n][field]`, `orders[n][direction]`, etc.).
            fields_mapping (Mapping[str, str], optional): Public field names mapped to internal names.
            operator_mapping (Mapping[str, Operator], optional): Extra operator aliases for the URL parser.
            allow_field_references (bool, optional): Accept `filters[n][value_field]` as a field reference operand.
            Default `False`.
            allow_ignore_case (bool): Accept the ignore_case flag. Default False.
            ignore_case_fields (Sequence[str], optional): Allowed mapped fields for case-insensitive filters.
            field_rules (Mapping[str, FilterFieldRule], optional): Per-field operators and value parsing, keyed by
            mapped field name. When set, every filter field needs a rule and the `valid_*` allowlists still
            apply. Fields whose rule parses values receive the raw query string instead of an inferred type.
            Default `None`.
            check_field_injection (bool, optional): Validate fields against `valid_fields`. Default `True`.
            check_operator_injection (bool, optional): Validate operators against `valid_operators`. Default `True`.
            check_direction_injection (bool, optional): Validate directions against `valid_directions`. Default `True`.
            check_pagination_bounds (bool, optional): Cap `page_size` and `page_number`. Default `True`.
            valid_fields (Sequence[str], optional): Allowed field names after mapping; omitted or `[]` allows none.
            valid_operators (Sequence[Operator], optional): Allowed operators; omitted or `[]` allows none.
            valid_directions (Sequence[Direction], optional): Allowed directions; omitted or `[]` allows none.
            max_page_size (int, optional): Max `page_size`. Default `1000`.
            max_page_number (int, optional): Max `page_number`. Default `10000`.
            max_filters (int, optional): Max filters, including all `where` leaves; also caps each `where` index.
            Default `100`.
            max_orders (int, optional): Max `orders[n]` entries. Default `100`.
            max_in_values (int, optional): Max values per `IN`, `NOT_IN`, `OVERLAPS`, or `NOT_OVERLAPS` list. Default
            `100`.
            max_operator_allowlist (int, optional): Max size of `valid_operators` when set. Default `len(Operator)`.
            max_criteria_depth (int, optional): Max request nesting and generated criteria depth for `where`. The
            generated depth includes the node used to attach orders or pagination when present. Default `32`.

        Raises:
            IntegrityError: If the query is malformed.
            IntegrityError: If a structural limit is exceeded.
            IntegrityError: If a filter field has no rule, its rule rejects the operator, or a value cannot be parsed.
            InvalidColumnError: Field not allowed when `check_field_injection` is enabled.
            InvalidOperatorError: Operator not allowed when `check_operator_injection` is enabled.
            InvalidDirectionError: Direction not allowed when `check_direction_injection` is enabled.
            PaginationBoundsError: If page size exceeds its maximum when bounds checking is enabled.
            PaginationBoundsError: If page number exceeds its maximum when bounds checking is enabled.

        Returns:
            Criteria: Parsed criteria.

        Example:
        ```python
        from criteria_pattern import Direction, Operator
        from criteria_pattern.converters import UrlToCriteriaConverter

        url = 'https://api.example.com/users?filters[0][field]=name&filters[0][operator]=EQUAL&filters[0][value]=Doe&filters[1][field]=age&filters[1][operator]=GREATER_OR_EQUAL&filters[1][value]=18&orders[1][field]=age&orders[1][direction]=DESC'
        criteria = UrlToCriteriaConverter.convert(
            url=url,
            valid_fields=['name', 'age'],
            valid_operators=[Operator.EQUAL, Operator.GREATER_OR_EQUAL],
            valid_directions=[Direction.DESC],
        )
        print(criteria)
        # >>> Criteria(filters=[Filter(field=FilterField(value='name'), operator=FilterOperator(value=<Operator.EQUAL: 'EQUAL'>), value=FilterValue(value='Doe')), Filter(field=FilterField(value='age'), operator=FilterOperator(value=<Operator.GREATER_OR_EQUAL: 'GREATER OR EQUAL'>), value=FilterValue(value=18))], orders=[Order(direction=OrderDirection(value=<Direction.DESC: 'DESC'>), field=OrderField(value='age'))], page_number=None, page_size=None)
        ```
        """  # noqa: E501  # fmt: skip
        fields_mapping = fields_mapping or {}
        operator_mapping = cls._build_operator_mapping(mapping=operator_mapping)
        query_params = parse_qs(qs=urlparse(url=url).query, keep_blank_values=True)
        where_tree = cls._parse_where_parameters(
            query_parameters=query_params,
            max_filters=max_filters,
            max_criteria_depth=max_criteria_depth,
        )
        if where_tree is not None and any(cls._FILTERS_REGEX.match(string=name) for name in query_params):
            raise IntegrityError(message='UrlToCriteriaConverter URL cannot contain both filters and where.')

        filters = cls._parse_filters(
            query_parameters=query_params,
            fields_mapping=fields_mapping,
            operator_mapping=operator_mapping,
            allow_field_references=allow_field_references,
            allow_ignore_case=allow_ignore_case,
            ignore_case_fields=ignore_case_fields,
            field_rules=field_rules,
            max_filters=max_filters,
            max_in_values=max_in_values,
        )
        orders = cls._parse_orders(
            query_parameters=query_params,
            fields_mapping=fields_mapping,
            max_orders=max_orders,
        )
        page_size = cls._parse_page_size(query_parameters=query_params)
        page_number = cls._parse_page_number(query_parameters=query_params)

        criteria = Criteria(
            filters=filters or None,
            orders=orders or None,
            page_size=page_size,
            page_number=page_number,
        )

        if where_tree is not None:

            def parse_leaf(node: Mapping[str, Any], path: str) -> Filter[Any]:
                return cls._parse_filter(
                    entry=node,
                    path=path,
                    fields_mapping=fields_mapping,
                    operator_mapping=operator_mapping,
                    allow_field_references=allow_field_references,
                    allow_ignore_case=allow_ignore_case,
                    ignore_case_fields=ignore_case_fields,
                    field_rules=field_rules,
                    max_in_values=max_in_values,
                )

            where, where_depth = cls._parse_where(
                value=where_tree,
                parse_leaf=parse_leaf,
                max_filters=max_filters,
                max_criteria_depth=max_criteria_depth,
                depth=0,
                filter_count=[0],
                path='where',
            )
            criteria = cls._attach_where(
                criteria=criteria,
                where=where,
                where_depth=where_depth,
                max_criteria_depth=max_criteria_depth,
            )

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
    def _parse_filters(
        cls,
        *,
        query_parameters: Mapping[str, Sequence[str]],
        fields_mapping: Mapping[str, str],
        operator_mapping: Mapping[str, Operator],
        allow_field_references: bool,
        allow_ignore_case: bool,
        ignore_case_fields: Sequence[str] | None,
        field_rules: Mapping[str, FilterFieldRule] | None,
        max_filters: int,
        max_in_values: int,
    ) -> list[Filter[Any]]:
        """
        Parse bracketed filter query parameters into `Filter` objects.

        Args:
            query_parameters (Mapping[str, Sequence[str]]): The query parameters from the URL.
            fields_mapping (Mapping[str, str]): The mapping of external to internal field names.
            operator_mapping (Mapping[str, Operator]): Normalized operator aliases mapped to operators.
            allow_field_references (bool): Whether URL filters may specify value_field.
            allow_ignore_case (bool): Whether URL filters may specify ignore_case.
            ignore_case_fields (Sequence[str] | None): Allowed mapped fields for case-insensitive filters.
            field_rules (Mapping[str, FilterFieldRule] | None): Per-field rules keyed by mapped field name.

        Raises:
            IntegrityError: If a filter parameter name is malformed or mixes numbered and comma-separated values.
            IntegrityError: If the filter index is not an integer.
            IntegrityError: If the filter index is at least its limit.
            IntegrityError: If the filter has a missing field.
            IntegrityError: If the filter has a missing operator.
            IntegrityError: If the filter has an unsupported operator.
            IntegrityError: If the filter has a missing value.
            IntegrityError: If value_field is disabled, combined with value, or names an invalid field.
            IntegrityError: If numbered value positions are invalid or mixed with comma-separated values.
            IntegrityError: If ignore_case is disabled, invalid, or unsupported for the field or operator.
            IntegrityError: If the filter value is invalid.
            IntegrityError: If a list value exceeds its size limit.
            IntegrityError: If a field rule is missing, rejects the operator, or cannot parse the value.

        Returns:
            list[Filter]: The parsed list of filter criteria.
        """
        bucket: dict[int, dict[str, Any]] = {}

        for name, values in query_parameters.items():
            if name != 'filters' and not name.startswith('filters['):
                continue

            match = cls._FILTERS_REGEX.match(string=name)
            if not match:
                raise IntegrityError(message=f'UrlToCriteriaConverter filter parameter <<<{name}>>> is malformed.')

            index_string, key, position_string = match.groups()
            try:
                index = int(index_string)

            except ValueError as error:
                raise IntegrityError(message=f'UrlToCriteriaConverter filter <<<filters[{index_string}]>>> must be an integer.') from error  # noqa: E501  # fmt: skip

            cls._ensure_index_below_limit(
                index=index,
                limit=max_filters,
                resource=f'filter <<<filters[{index}]>>>',
            )

            cls._store_filter_parameter(
                entry=bucket.setdefault(index, {}),
                name=name,
                key=key,
                position_string=position_string,
                value=values[0],
                max_in_values=max_in_values,
                path=f'filters[{index}]',
            )

        return [
            cls._parse_filter(
                entry=bucket[idx],
                path=f'filters[{idx}]',
                fields_mapping=fields_mapping,
                operator_mapping=operator_mapping,
                allow_field_references=allow_field_references,
                allow_ignore_case=allow_ignore_case,
                ignore_case_fields=ignore_case_fields,
                field_rules=field_rules,
                max_in_values=max_in_values,
            )
            for idx in sorted(bucket)
        ]

    @classmethod
    def _store_filter_parameter(
        cls,
        *,
        entry: dict[str, Any],
        name: str,
        key: str,
        position_string: str | None,
        value: str,
        max_in_values: int,
        path: str,
    ) -> None:
        """
        Store one `filters[n][key]` or numbered `filters[n][key][i]` parameter in its filter entry.

        Args:
            entry (dict[str, Any]): The filter entry being collected.
            name (str): The full parameter name, used in error messages.
            key (str): The filter key, such as `field` or `value`.
            position_string (str | None): The numbered position, or `None` for a plain key.
            value (str): The raw query value.
            max_in_values (int): Upper bound for a numbered position.
            path (str): The filter location in the URL, used in error messages.

        Raises:
            IntegrityError: If a numbered position is used on a key other than `value` or `value_field`, or is not a
            non-negative integer.
            IntegrityError: If a numbered position exceeds its limit.
            IntegrityError: If a key is used both with and without numbered positions.
        """
        if position_string is None:
            if isinstance(entry.get(key), dict):
                raise IntegrityError(message=f'UrlToCriteriaConverter filter <<<{path}>>> cannot mix numbered value positions with comma-separated values.')  # noqa: E501  # fmt: skip

            entry[key] = value
            return

        if key not in cls._NUMBERED_KEYS or not (position_string.isascii() and position_string.isdigit()):
            raise IntegrityError(message=f'UrlToCriteriaConverter filter parameter <<<{name}>>> is malformed.')

        position = int(position_string)
        cls._ensure_index_below_limit(index=position, limit=max_in_values, resource=f'value position <<<{name}>>>')
        positions = entry.setdefault(key, {})
        if not isinstance(positions, dict):
            raise IntegrityError(message=f'UrlToCriteriaConverter filter <<<{path}>>> cannot mix numbered value positions with comma-separated values.')  # noqa: E501  # fmt: skip

        positions[position] = value

    @classmethod
    def _parse_filter(  # noqa: C901
        cls,
        *,
        entry: Mapping[str, Any],
        path: str,
        fields_mapping: Mapping[str, str],
        operator_mapping: Mapping[str, Operator],
        allow_field_references: bool,
        allow_ignore_case: bool,
        ignore_case_fields: Sequence[str] | None,
        field_rules: Mapping[str, FilterFieldRule] | None,
        max_in_values: int,
    ) -> Filter[Any]:
        """
        Parse one filter's raw query values using its request path for error messages.

        Args:
            entry (Mapping[str, Any]): The filter keys (`field`, `operator`, `value`, ...) and raw query values.
            `value` and `value_field` may instead hold numbered positions mapped to raw values.
            path (str): The filter location in the URL, such as `filters[0]` or `where[or][1]`.
            fields_mapping (Mapping[str, str]): The mapping of external to internal field names.
            operator_mapping (Mapping[str, Operator]): Normalized operator aliases mapped to operators.
            allow_field_references (bool): Whether the filter may specify value_field.
            allow_ignore_case (bool): Whether the filter may specify ignore_case.
            ignore_case_fields (Sequence[str] | None): Allowed mapped fields for case-insensitive filters.
            field_rules (Mapping[str, FilterFieldRule] | None): Per-field rules keyed by mapped field name.
            max_in_values (int): Maximum number of values in a membership or overlap filter.

        Raises:
            IntegrityError: If the filter has unsupported keys.
            IntegrityError: If the filter has a missing field, operator, or value.
            IntegrityError: If the filter has an unsupported operator.
            IntegrityError: If value_field is disabled, combined with value, or names an invalid field.
            IntegrityError: If numbered value positions are invalid or mixed with comma-separated values.
            IntegrityError: If ignore_case is disabled, invalid, or unsupported for the field or operator.
            IntegrityError: If the filter value is invalid or a list value exceeds its size limit.
            IntegrityError: If a field rule is missing, rejects the operator, or cannot parse the value.

        Returns:
            Filter[Any]: The parsed filter.
        """
        unsupported_keys = sorted(set(entry) - cls._FILTER_KEYS)
        if unsupported_keys:
            raise IntegrityError(message=f'UrlToCriteriaConverter filter <<<{path}>>> has unsupported keys <<<{", ".join(unsupported_keys)}>>>.')  # noqa: E501  # fmt: skip

        cls._validate_filter_entry_shape(entry=entry, path=path)
        field_name = entry.get('field')
        if field_name is None:
            raise IntegrityError(message=f'UrlToCriteriaConverter filter <<<{path}>>> has missing field.')

        operator_raw = entry.get('operator')
        if operator_raw is None:
            raise IntegrityError(message=f'UrlToCriteriaConverter filter <<<{path}>>> has missing operator.')  # noqa: E501  # fmt: skip

        value_raw = entry.get('value')
        value_field_raw = entry.get('value_field')
        if value_field_raw is not None and not allow_field_references:
            raise IntegrityError(message=f'UrlToCriteriaConverter filter <<<{path}>>> cannot specify value_field unless allow_field_references is enabled.')  # noqa: E501  # fmt: skip

        numbered = isinstance(value_raw, Mapping) or isinstance(value_field_raw, Mapping)
        if numbered and (isinstance(value_raw, str) or isinstance(value_field_raw, str)):
            raise IntegrityError(message=f'UrlToCriteriaConverter filter <<<{path}>>> cannot mix numbered value positions with comma-separated values.')  # noqa: E501  # fmt: skip

        if not numbered and value_raw is not None and value_field_raw is not None:
            raise IntegrityError(message=f'UrlToCriteriaConverter filter <<<{path}>>> cannot specify both value and value_field.')  # noqa: E501  # fmt: skip

        if value_raw is None and value_field_raw is None:
            raise IntegrityError(message=f'UrlToCriteriaConverter filter <<<{path}>>> has missing value.')

        operator = operator_mapping.get(cls._normalize_operator_key(operator=operator_raw))
        if not operator:
            raise IntegrityError(message=f'UrlToCriteriaConverter filter <<<{path}>>> has unsupported operator <<<{operator_raw}>>>.')  # noqa: E501  # fmt: skip

        flag = entry.get('ignore_case')
        if flag is not None and not allow_ignore_case:
            raise IntegrityError(message=f'UrlToCriteriaConverter filter <<<{path}>>> cannot specify ignore_case unless allow_ignore_case is enabled.')  # noqa: E501  # fmt: skip

        if flag is not None and flag not in ('true', 'false'):
            raise IntegrityError(message=f'UrlToCriteriaConverter filter <<<{path}>>> has invalid ignore_case value <<<{flag}>>>; expected <<<true>>> or <<<false>>>.')  # noqa: E501  # fmt: skip

        ignore_case = flag == 'true'
        actual_field = fields_mapping.get(field_name, field_name)
        if ignore_case and ignore_case_fields is not None and actual_field not in ignore_case_fields:
            raise IntegrityError(message=f'UrlToCriteriaConverter filter <<<{path}>>> field <<<{actual_field}>>> does not allow ignore_case.')  # noqa: E501  # fmt: skip

        rule = cls._resolve_field_rule(field=actual_field, operator=operator, field_rules=field_rules)
        parsed_value: object
        if numbered:
            parsed_value = cls._combine_numbered_operands(
                values=value_raw or {},
                value_fields=value_field_raw or {},
                operator=operator,
                fields_mapping=fields_mapping,
                max_in_values=max_in_values,
                infer_types=not ignore_case and (rule is None or not rule.has_value_parsing()),
                path=path,
            )

        elif value_field_raw is not None:
            parsed_value = cls._parse_field_references(
                raw_value=value_field_raw,
                operator=operator,
                fields_mapping=fields_mapping,
                max_in_values=max_in_values,
                path=path,
            )

        else:
            value_raw = cast('str', value_raw)
            try:
                parsed_value = cls._parse_filter_value(
                    raw_value=value_raw,
                    operator=operator,
                    max_in_values=max_in_values,
                    infer_types=rule is None or not rule.has_value_parsing(),
                )

            except IntegrityError as error:
                if 'exceeds maximum limit' in str(error):
                    raise error

                raise IntegrityError(message=f'UrlToCriteriaConverter filter <<<{path}>>> has invalid value <<<{value_raw}>>> for operator <<<{operator.value}>>>.') from error  # noqa: E501  # fmt: skip

            if ignore_case:
                if operator.is_membership() or operator.is_overlap():
                    parsed_value = [part.strip() for part in value_raw.split(',') if part.strip()]

                else:
                    parsed_value = value_raw

        parsed_value = cls._apply_field_rule(field=actual_field, operator=operator, value=parsed_value, rule=rule)
        try:
            return Filter(field=actual_field, operator=operator, value=parsed_value, ignore_case=ignore_case)

        except IntegrityError as error:
            if not ignore_case and value_field_raw is None and not numbered:
                raise
            raise IntegrityError(message=f'UrlToCriteriaConverter filter <<<{path}>>>: {error}') from error

    @classmethod
    def _parse_where_parameters(
        cls,
        *,
        query_parameters: Mapping[str, Sequence[str]],
        max_filters: int,
        max_criteria_depth: int,
    ) -> dict[str | int, Any] | None:
        """
        Decode bracketed `where` query parameters into a nested expression.

        Numeric segments become integer keys and other segments become string keys, so
        `where[or][1][not][field]=status` becomes `{'or': {1: {'not': {'field': 'status'}}}}`. Every parameter named
        `where` or starting with `where[` must follow this shape, so a malformed expression is never ignored.

        Args:
            query_parameters (Mapping[str, Sequence[str]]): The query parameters from the URL.
            max_filters (int): Upper bound for each numeric index.
            max_criteria_depth (int): Maximum criteria depth, used to bound the number of segments.

        Raises:
            IntegrityError: If a `where` parameter is malformed or too deep.
            IntegrityError: If an index exceeds its limit.
            IntegrityError: If a level mixes numbered and named keys.
            IntegrityError: If a parameter is both a value and a nested expression.

        Returns:
            dict[str | int, Any] | None: The nested expression, or `None` when the URL has no `where` parameters.
        """
        root: dict[str | int, Any] = {}
        found = False
        for name, values in query_parameters.items():
            if name != 'where' and not name.startswith('where['):
                continue

            match = cls._WHERE_REGEX.match(string=name)
            if not match:
                raise IntegrityError(message=f'UrlToCriteriaConverter where parameter <<<{name}>>> is malformed.')

            segments = cls._WHERE_SEGMENT_REGEX.findall(string=match.group(1))
            if len(segments) > 2 * max_criteria_depth + 2:
                raise IntegrityError(message=f'UrlToCriteriaConverter where exceeds maximum criteria depth of <<<{max_criteria_depth}>>>.')  # noqa: E501  # fmt: skip

            found = True
            node = root
            for position, segment in enumerate(segments):
                key = cls._parse_where_key(segment=segment, name=name, max_filters=max_filters)
                if node and isinstance(key, int) != isinstance(next(iter(node)), int):
                    raise IntegrityError(message=f'UrlToCriteriaConverter where parameter <<<{name}>>> mixes numbered and named keys at the same level.')  # noqa: E501  # fmt: skip

                if position == len(segments) - 1:
                    if key in node:
                        raise IntegrityError(message=f'UrlToCriteriaConverter where parameter <<<{name}>>> conflicts with a nested where parameter.')  # noqa: E501  # fmt: skip

                    node[key] = values[0]
                    continue

                child = node.setdefault(key, {})
                if not isinstance(child, dict):
                    raise IntegrityError(message=f'UrlToCriteriaConverter where parameter <<<{name}>>> conflicts with a nested where parameter.')  # noqa: E501  # fmt: skip

                node = child

        return root if found else None

    @classmethod
    def _parse_where_key(cls, *, segment: str, name: str, max_filters: int) -> str | int:
        """
        Convert one bracket segment of a `where` parameter into a decoded key.

        Args:
            segment (str): The text inside one pair of brackets.
            name (str): The full parameter name, used in error messages.
            max_filters (int): Upper bound for a numeric index.

        Raises:
            IntegrityError: If a numeric index exceeds its limit.

        Returns:
            str | int: An integer for an ASCII numeric segment, otherwise the segment text.
        """
        if not (segment.isascii() and segment.isdigit()):
            return segment

        index = int(segment)
        cls._ensure_index_below_limit(index=index, limit=max_filters, resource=f'where index <<<{name}>>>')

        return index

    @classmethod
    @override
    def _where_group_children(cls, *, children: object, path: str, group: str) -> list[tuple[int, object]]:
        """
        Read the numbered children of an `and` or `or` group in index order, keeping their URL indexes.

        Args:
            children (object): The decoded group value, keyed by index.
            path (str): The group location in the URL.
            group (str): The boolean group, either `and` or `or`.

        Raises:
            IntegrityError: If the group does not hold at least two numbered expressions.

        Returns:
            list[tuple[int, object]]: The children paired with their URL indexes, sorted by index.
        """
        if (
            not isinstance(children, Mapping)
            or len(children) < 2
            or not all(isinstance(index, int) for index in children)
        ):
            raise IntegrityError(message=f'UrlToCriteriaConverter {path}[{group}] must contain at least two numbered expressions.')  # noqa: E501  # fmt: skip

        return sorted(cast('Mapping[int, object]', children).items())

    @classmethod
    @override
    def _ensure_mapping(cls, *, value: object, path: str) -> Mapping[str, Any]:
        """
        Ensure a decoded `where` node uses named keys, since only `and` and `or` groups hold numbered expressions.

        Args:
            value (object): The decoded node, already known to be a mapping.
            path (str): The node location in the URL.

        Raises:
            IntegrityError: If the node holds numbered keys.

        Returns:
            Mapping[str, Any]: The validated node.
        """
        numbered_keys = [str(key) for key in cast('Mapping[object, Any]', value) if not isinstance(key, str)]
        if numbered_keys:
            raise IntegrityError(message=f'UrlToCriteriaConverter {path} cannot contain numbered keys <<<{", ".join(numbered_keys)}>>>; only and and or groups are numbered.')  # noqa: E501  # fmt: skip

        return cast('Mapping[str, Any]', value)

    @staticmethod
    @override
    def _where_child_path(*, path: str, group: str, index: int | None) -> str:
        """
        Format the location of a group or one of its children in URL bracket notation.

        Args:
            path (str): The parent expression location.
            group (str): The boolean group key.
            index (int | None): The child index, or `None` for the group itself and `not` children.

        Returns:
            str: The child location, for example `where[or][1]`.
        """
        return f'{path}[{group}]' if index is None else f'{path}[{group}][{index}]'

    @classmethod
    def _validate_filter_entry_shape(cls, *, entry: Mapping[str, Any], path: str) -> None:
        """
        Ensure each filter key holds one raw value, or numbered positions for `value` and `value_field`.

        Args:
            entry (Mapping[str, Any]): The filter keys and raw query values.
            path (str): The filter location in the URL, used in error messages.

        Raises:
            IntegrityError: If a key holds a nested value it does not support.
        """
        for key, value in entry.items():
            if isinstance(value, str):
                continue

            if key not in cls._NUMBERED_KEYS:
                raise IntegrityError(message=f'UrlToCriteriaConverter filter <<<{path}>>> key <<<{key}>>> must be a single value.')  # noqa: E501  # fmt: skip

            if not (
                isinstance(value, Mapping)
                and all(isinstance(position, int) for position in value)
                and all(isinstance(item, str) for item in value.values())
            ):
                raise IntegrityError(message=f'UrlToCriteriaConverter filter <<<{path}>>> key <<<{key}>>> must be a single value or numbered positions.')  # noqa: E501  # fmt: skip

    @classmethod
    def _parse_field_references(
        cls,
        *,
        raw_value: str,
        operator: Operator,
        fields_mapping: Mapping[str, str],
        max_in_values: int,
        path: str,
    ) -> FieldReference | list[FieldReference]:
        """
        Parse a `value_field` parameter into field references using the URL field mapping.

        Range and membership operators read comma-separated field names; other operators read one field name.

        Args:
            raw_value (str): The raw value_field string.
            operator (Operator): The filter operator.
            fields_mapping (Mapping[str, str]): The mapping of external to internal field names.
            max_in_values (int): Maximum number of references in a membership list.
            path (str): The filter location in the URL, used in error messages.

        Raises:
            IntegrityError: If a membership list exceeds its size limit.
            IntegrityError: If a referenced field name is invalid.

        Returns:
            FieldReference | list[FieldReference]: One reference, or a list for range and membership operators.
        """
        names = [part.strip() for part in raw_value.split(',')] if operator.accepts_reference_list() else [raw_value]
        if operator.is_membership():
            cls._ensure_sequence_size(
                values=names,
                limit=max_in_values,
                resource=f'IN values for filter <<<{path}>>>',
            )

        references = [cls._build_field_reference(name=name, fields_mapping=fields_mapping, path=path) for name in names]

        return references if operator.accepts_reference_list() else references[0]

    @classmethod
    def _parse_filter_value(
        cls,
        *,
        raw_value: str | None,
        operator: Operator,
        max_in_values: int,
        infer_types: bool = True,
    ) -> object:
        """
        Parse a raw filter value according to operator value-shape requirements.

        Args:
            raw_value (str | None): The raw value from the query parameter.
            operator (Operator): The operator to use for parsing.
            max_in_values (int): Maximum number of values allowed in a list.
            infer_types (bool, optional): Convert raw strings to primitives. `False` keeps raw strings for a field rule.
            Default `True`.

        Raises:
            IntegrityError: If the raw value is missing.
            IntegrityError: If a range value does not contain exactly two items.
            IntegrityError: If a list value is empty.
            IntegrityError: If a list value exceeds its size limit.
            IntegrityError: If overlap values are invalid.

        Returns:
            object: The parsed filter value.
        """
        if operator in (Operator.IS_NULL, Operator.IS_NOT_NULL):
            return None

        if raw_value is None:
            raise IntegrityError(message='UrlToCriteriaConverter filter has missing value.')  # pragma: no cover

        if operator in (Operator.BETWEEN, Operator.NOT_BETWEEN):
            parts = [part.strip() for part in raw_value.split(',')]
            if len(parts) != 2:
                raise IntegrityError(message=f'UrlToCriteriaConverter filter <<<{raw_value}>>> expects exactly two comma-separated values.')  # noqa: E501  # fmt: skip

            return [cls._convert_primitive(value=part) if infer_types else part for part in parts]

        if operator in (Operator.IN, Operator.NOT_IN):
            return cls._parse_list_values(raw_value=raw_value, max_in_values=max_in_values, infer_types=infer_types)

        if operator in (Operator.OVERLAPS, Operator.NOT_OVERLAPS):
            values = cls._parse_list_values(raw_value=raw_value, max_in_values=max_in_values, infer_types=infer_types)
            return cls._validate_overlap_values(value=values)

        return cls._convert_primitive(value=raw_value) if infer_types else raw_value

    @classmethod
    def _parse_list_values(cls, *, raw_value: str, max_in_values: int, infer_types: bool = True) -> list[Any]:
        """
        Parse a comma-separated filter value and enforce the list size limit.

        Args:
            raw_value (str): The raw value from the query parameter.
            max_in_values (int): Maximum number of values allowed.
            infer_types (bool, optional): Convert raw strings to primitives. Default `True`.

        Raises:
            IntegrityError: If the list is empty.
            IntegrityError: If the list exceeds the size limit.

        Returns:
            list[Any]: The parsed list values.
        """
        parts = [part.strip() for part in raw_value.split(',') if part.strip()]
        if not parts:
            raise IntegrityError(message=f'UrlToCriteriaConverter filter <<<{raw_value}>>> expects at least one comma-separated value.')  # noqa: E501  # fmt: skip

        parsed_values = [cls._convert_primitive(value=part) if infer_types else part for part in parts]
        cls._ensure_sequence_size(
            values=parsed_values,
            limit=max_in_values,
            resource=f'IN values for filter <<<{raw_value}>>>',
        )

        return parsed_values

    @classmethod
    def _parse_orders(
        cls,
        *,
        query_parameters: Mapping[str, Sequence[str]],
        fields_mapping: Mapping[str, str],
        max_orders: int,
    ) -> list[Order]:
        """
        Parse the 'orders' query parameters.

        Args:
            query_parameters (Mapping[str, Sequence[str]]): The query parameters from the URL.
            fields_mapping (Mapping[str, str]): The mapping of external to internal field names.

        Raises:
            IntegrityError: If an order parameter name is malformed.
            IntegrityError: If the order index is not an integer.
            IntegrityError: If the order index is at least its limit.
            IntegrityError: If the order has unsupported keys.
            IntegrityError: If the order has a missing field.
            IntegrityError: If the order has a missing direction.
            IntegrityError: If the order has an unsupported direction.

        Returns:
            list[Order]: The parsed list of order criteria.
        """
        orders: list[Order] = []
        bucket: dict[int, dict[str, str]] = {}

        for name, values in query_parameters.items():
            if name != 'orders' and not name.startswith('orders['):
                continue

            match = cls._ORDERS_REGEX.match(string=name)
            if not match:
                raise IntegrityError(message=f'UrlToCriteriaConverter order parameter <<<{name}>>> is malformed.')

            index_string, key = match.groups()
            try:
                index = int(index_string)

            except ValueError as exception:
                raise IntegrityError(message=f'UrlToCriteriaConverter order <<<orders[{index_string}]>>> must be an integer.') from exception  # noqa: E501  # fmt: skip

            cls._ensure_index_below_limit(
                index=index,
                limit=max_orders,
                resource=f'order <<<orders[{index}]>>>',
            )

            bucket.setdefault(index, {})[key] = values[0]

        for idx in sorted(bucket):
            unsupported_keys = sorted(set(bucket[idx]) - cls._ORDER_KEYS)
            if unsupported_keys:
                raise IntegrityError(message=f'UrlToCriteriaConverter order <<<orders[{idx}]>>> has unsupported keys <<<{", ".join(unsupported_keys)}>>>.')  # noqa: E501  # fmt: skip

            field_name = bucket[idx].get('field')
            if field_name is None:
                raise IntegrityError(message=f'UrlToCriteriaConverter order <<<orders[{idx}]>>> has missing field.')

            direction_raw = bucket[idx].get('direction')
            if direction_raw is None:
                raise IntegrityError(message=f'UrlToCriteriaConverter order <<<orders[{idx}]>>> has missing direction.')

            direction_key = direction_raw.upper().strip()
            direction = cls._DIRECTION_MAPPING.get(direction_key)
            if not direction:
                raise IntegrityError(message=f'UrlToCriteriaConverter order <<<orders[{idx}]>>> has unsupported direction <<<{direction_raw}>>>.')  # noqa: E501  # fmt: skip

            actual_field = fields_mapping.get(field_name, field_name)
            orders.append(Order(field=actual_field, direction=direction))

        return orders
