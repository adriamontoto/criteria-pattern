"""
Converter from structured URL query parameters to Criteria objects.
"""

from collections.abc import Mapping, Sequence
from re import Pattern, compile as re_compile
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
    `filters[0][value]`, `orders[0][field]`, and `orders[0][direction]`. Values are parsed into Python primitives where
    possible before filters are created.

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

    _DIRECTION_MAPPING: ClassVar[dict[str, Direction]] = {
        'ASC': Direction.ASC,
        'DESC': Direction.DESC,
    }

    _FILTERS_REGEX: ClassVar[Pattern[str]] = re_compile(pattern=r'^filters\[(\w+)]\[(\w+)]$')
    _ORDERS_REGEX: ClassVar[Pattern[str]] = re_compile(pattern=r'^orders\[(\w+)]\[(\w+)]$')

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
    ) -> Criteria:
        """
        Convert a URL containing structured query parameters into criteria.

        Validation is on by default. Each `valid_*` allowlist is complete; omitting it or passing `[]` denies that
        dimension. `fields_mapping` and `operator_mapping` are applied before validation.

        Operator names are matched without regard to case, spaces, or hyphens. Besides the canonical `Operator` names,
        the converter accepts the same built-in aliases as `BodyToCriteriaConverter`, such as `GT`, `GTE`, and `NE`.

        With `allow_field_references=True`, a filter can send `filters[n][value_field]` instead of `filters[n][value]`
        to compare against another field on the same row. Range and membership operators take comma-separated field
        names. Field mappings and `valid_fields` apply to every referenced field.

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
            max_filters (int, optional): Max `filters[n]` entries. Default `100`.
            max_orders (int, optional): Max `orders[n]` entries. Default `100`.
            max_in_values (int, optional): Max values per `IN` / `NOT_IN` list. Default `100`.
            max_operator_allowlist (int, optional): Max size of `valid_operators` when set. Default `len(Operator)`.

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
    def _parse_filters(  # noqa: C901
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
            IntegrityError: If the filter index is not an integer.
            IntegrityError: If the filter index is at least its limit.
            IntegrityError: If the filter has a missing field.
            IntegrityError: If the filter has a missing operator.
            IntegrityError: If the filter has an unsupported operator.
            IntegrityError: If the filter has a missing value.
            IntegrityError: If value_field is disabled, combined with value, or names an invalid field.
            IntegrityError: If ignore_case is disabled, invalid, or unsupported for the field or operator.
            IntegrityError: If the filter value is invalid.
            IntegrityError: If a list value exceeds its size limit.
            IntegrityError: If a field rule is missing, rejects the operator, or cannot parse the value.

        Returns:
            list[Filter]: The parsed list of filter criteria.
        """
        filters: list[Filter[Any]] = []
        bucket: dict[int, dict[str, str]] = {}

        for name, values in query_parameters.items():
            match = cls._FILTERS_REGEX.match(string=name)
            if not match or not values:
                continue

            index_string, key = match.groups()
            try:
                index = int(index_string)

            except ValueError as error:
                raise IntegrityError(message=f'UrlToCriteriaConverter filter <<<filters[{index_string}]>>> must be an integer.') from error  # noqa: E501  # fmt: skip

            cls._ensure_index_below_limit(
                index=index,
                limit=max_filters,
                resource=f'filter <<<filters[{index}]>>>',
            )

            bucket.setdefault(index, {})[key] = values[0]

        for idx in sorted(bucket):
            field_name = bucket[idx].get('field')
            if field_name is None:
                raise IntegrityError(message=f'UrlToCriteriaConverter filter <<<filters[{idx}]>>> has missing field.')

            operator_raw = bucket[idx].get('operator')
            if operator_raw is None:
                raise IntegrityError(message=f'UrlToCriteriaConverter filter <<<filters[{idx}]>>> has missing operator.')  # noqa: E501  # fmt: skip

            value_raw = bucket[idx].get('value')
            value_field_raw = bucket[idx].get('value_field')
            if value_field_raw is not None and not allow_field_references:
                raise IntegrityError(message=f'UrlToCriteriaConverter filter <<<filters[{idx}]>>> cannot specify value_field unless allow_field_references is enabled.')  # noqa: E501  # fmt: skip

            if value_raw is not None and value_field_raw is not None:
                raise IntegrityError(message=f'UrlToCriteriaConverter filter <<<filters[{idx}]>>> cannot specify both value and value_field.')  # noqa: E501  # fmt: skip

            if value_raw is None and value_field_raw is None:
                raise IntegrityError(message=f'UrlToCriteriaConverter filter <<<filters[{idx}]>>> has missing value.')

            operator = operator_mapping.get(cls._normalize_operator_key(operator=operator_raw))
            if not operator:
                raise IntegrityError(message=f'UrlToCriteriaConverter filter <<<filters[{idx}]>>> has unsupported operator <<<{operator_raw}>>>.')  # noqa: E501  # fmt: skip

            flag = bucket[idx].get('ignore_case')
            if flag is not None and not allow_ignore_case:
                raise IntegrityError(message=f'UrlToCriteriaConverter filter <<<filters[{idx}]>>> cannot specify ignore_case unless allow_ignore_case is enabled.')  # noqa: E501  # fmt: skip

            if flag is not None and flag not in ('true', 'false'):
                raise IntegrityError(message=f'UrlToCriteriaConverter filter <<<filters[{idx}]>>> has invalid ignore_case value <<<{flag}>>>; expected <<<true>>> or <<<false>>>.')  # noqa: E501  # fmt: skip

            ignore_case = flag == 'true'
            actual_field = fields_mapping.get(field_name, field_name)
            if ignore_case and ignore_case_fields is not None and actual_field not in ignore_case_fields:
                raise IntegrityError(message=f'UrlToCriteriaConverter filter <<<filters[{idx}]>>> field <<<{actual_field}>>> does not allow ignore_case.')  # noqa: E501  # fmt: skip

            rule = cls._resolve_field_rule(field=actual_field, operator=operator, field_rules=field_rules)
            parsed_value: object
            if value_field_raw is not None:
                parsed_value = cls._parse_field_references(
                    raw_value=value_field_raw,
                    operator=operator,
                    fields_mapping=fields_mapping,
                    max_in_values=max_in_values,
                    index=idx,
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

                    raise IntegrityError(message=f'UrlToCriteriaConverter filter <<<filters[{idx}]>>> has invalid value <<<{value_raw}>>> for operator <<<{operator.value}>>>.') from error  # noqa: E501  # fmt: skip

                if ignore_case:
                    if operator.is_membership() or operator.is_overlap():
                        parsed_value = [part.strip() for part in value_raw.split(',') if part.strip()]

                    else:
                        parsed_value = value_raw

            parsed_value = cls._apply_field_rule(field=actual_field, operator=operator, value=parsed_value, rule=rule)
            try:
                filters.append(
                    Filter(field=actual_field, operator=operator, value=parsed_value, ignore_case=ignore_case)
                )
            except IntegrityError as error:
                if not ignore_case and value_field_raw is None:
                    raise
                raise IntegrityError(message=f'UrlToCriteriaConverter filter <<<filters[{idx}]>>>: {error}') from error

        return filters

    @classmethod
    def _parse_field_references(
        cls,
        *,
        raw_value: str,
        operator: Operator,
        fields_mapping: Mapping[str, str],
        max_in_values: int,
        index: int,
    ) -> FieldReference | list[FieldReference]:
        """
        Parse a `value_field` parameter into field references using the URL field mapping.

        Range and membership operators read comma-separated field names; other operators read one field name.

        Args:
            raw_value (str): The raw value_field string.
            operator (Operator): The filter operator.
            fields_mapping (Mapping[str, str]): The mapping of external to internal field names.
            max_in_values (int): Maximum number of references in a membership list.
            index (int): The filter index, used in error messages.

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
                resource=f'IN values for filter <<<filters[{index}]>>>',
            )

        references: list[FieldReference] = []
        for name in names:
            try:
                references.append(FieldReference(field=fields_mapping.get(name, name)))

            except IntegrityError as error:
                raise IntegrityError(message=f'UrlToCriteriaConverter filter <<<filters[{index}]>>> reference field must be a string that is non-empty, trimmed, and printable.') from error  # noqa: E501  # fmt: skip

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
            IntegrityError: If the order index is not an integer.
            IntegrityError: If the order index is at least its limit.
            IntegrityError: If the order has a missing field.
            IntegrityError: If the order has a missing direction.
            IntegrityError: If the order has an unsupported direction.

        Returns:
            list[Order]: The parsed list of order criteria.
        """
        orders: list[Order] = []
        bucket: dict[int, dict[str, str]] = {}

        for name, values in query_parameters.items():
            match = cls._ORDERS_REGEX.match(string=name)
            if not match or not values:
                continue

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
