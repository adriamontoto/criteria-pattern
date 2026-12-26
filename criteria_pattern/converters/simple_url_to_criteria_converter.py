"""
Converter from flat URL query parameters to Criteria objects.
"""

from collections.abc import Mapping, Sequence
from re import Pattern, compile as re_compile
from typing import Any, ClassVar, cast
from urllib.parse import parse_qs, urlparse

from criteria_pattern import Criteria, Direction, Filter, Operator, Order
from criteria_pattern.errors import IntegrityError

from ._base_url_converter import BaseUrlConverter
from .filter_field_rule import FilterFieldRule


class SimpleUrlToCriteriaConverter(BaseUrlConverter):
    """
    Convert suffix-based URL query parameters into `Criteria` objects.

    Each parameter other than the reserved `page_size`, `page_number`, `ignore_case`, and `order_by` becomes a filter.
    A parameter suffix selects the operator, for example `age_ge=18` becomes `field='age'` with
    `Operator.GREATER_OR_EQUAL`; a parameter with no suffix uses equality.

    Example:
    ```python
    from criteria_pattern import Operator
    from criteria_pattern.converters import SimpleUrlToCriteriaConverter

    url = 'https://api.example.com/users?name=Doe&age_ge=18&page_size=20&page_number=1'
    criteria = SimpleUrlToCriteriaConverter.convert(
        url=url,
        valid_fields=['name', 'age'],
        valid_operators=[Operator.EQUAL, Operator.GREATER_OR_EQUAL],
    )
    print(criteria)
    # >>> Criteria(filters=[Filter(field=FilterField(value='name'), operator=FilterOperator(value=<Operator.EQUAL: 'EQUAL'>), value=FilterValue(value='Doe')), Filter(field=FilterField(value='age'), operator=FilterOperator(value=<Operator.GREATER_OR_EQUAL: 'GREATER_OR_EQUAL'>), value=FilterValue(value=18))], orders=[], page_size=20, page_number=1)
    ```
    """  # noqa: E501  # fmt: skip

    DEFAULT_MAX_FILTERS = 100
    DEFAULT_MAX_ORDERS = 100
    DEFAULT_MAX_IN_VALUES = 100
    DEFAULT_MAX_PAGE_SIZE = 1000
    DEFAULT_MAX_PAGE_NUMBER = 10000
    DEFAULT_MAX_OPERATOR_ALLOWLIST = len(Operator)

    _SUFFIX_OPERATOR_MAPPING: ClassVar[dict[str, Operator]] = {
        '': Operator.EQUAL,
        'eq': Operator.EQUAL,
        'ne': Operator.NOT_EQUAL,
        'gt': Operator.GREATER,
        'ge': Operator.GREATER_OR_EQUAL,
        'gte': Operator.GREATER_OR_EQUAL,
        'lt': Operator.LESS,
        'le': Operator.LESS_OR_EQUAL,
        'lte': Operator.LESS_OR_EQUAL,
        'like': Operator.LIKE,
        'not_like': Operator.NOT_LIKE,
        'contains': Operator.CONTAINS,
        'not_contains': Operator.NOT_CONTAINS,
        'starts_with': Operator.STARTS_WITH,
        'not_starts_with': Operator.NOT_STARTS_WITH,
        'ends_with': Operator.ENDS_WITH,
        'not_ends_with': Operator.NOT_ENDS_WITH,
        'between': Operator.BETWEEN,
        'not_between': Operator.NOT_BETWEEN,
        'is_null': Operator.IS_NULL,
        'is_not_null': Operator.IS_NOT_NULL,
        'in': Operator.IN,
        'not_in': Operator.NOT_IN,
        'overlaps': Operator.OVERLAPS,
        'not_overlaps': Operator.NOT_OVERLAPS,
    }

    _IGNORE_CASE_PARAMETER: ClassVar[str] = 'ignore_case'
    _ORDER_BY_PARAMETER: ClassVar[str] = 'order_by'
    _FIELD_REFERENCE_SUFFIX: ClassVar[str] = '_field'
    _PARAMETER_NAME_REGEX: ClassVar[Pattern[str]] = re_compile(
        pattern=r'^(?P<base>[^\[\]]+)(?:\[(?P<position>[^\[\]]*)])?$'
    )
    _RESERVED_PARAMETERS: ClassVar[set[str]] = {
        BaseUrlConverter._PAGE_SIZE_PARAMETER,
        BaseUrlConverter._PAGE_NUMBER_PARAMETER,
        _IGNORE_CASE_PARAMETER,
        _ORDER_BY_PARAMETER,
    }

    @classmethod
    def convert(
        cls,
        *,
        url: str,
        fields_mapping: Mapping[str, str] | None = None,
        suffix_operator_mapping: Mapping[str, Operator] | None = None,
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
        Convert a URL or bare query string into criteria.

        Validation is on by default. Each `valid_*` allowlist is complete; omitting it or passing `[]` denies that
        dimension. Mapping arguments apply before validation.

        The reserved `order_by` parameter lists sort fields in priority order. A leading `-` sorts a field in
        descending order; otherwise it sorts in ascending order, for example `?order_by=-created_at,name`.

        With `allow_ignore_case=True`, the reserved `ignore_case` parameter lists fields whose filters compare text
        without regard to case, for example `?name_contains=macbook&ignore_case=name`. Values of those filters stay
        literal text. Every listed field must have a filter in the URL.

        With `allow_field_references=True`, a parameter ending in `_field` compares with another field on the same row,
        for example `?updated_at_gt_field=created_at`. Range and list operators take comma-separated field names. To mix
        literals and references, number each operand position: `?price_between[0]=5&price_between_field[1]=max_price`.
        Field mappings and `valid_fields` apply to every referenced field.

        Args:
            url (str): URL or query string; each parameter other than `page_size`, `page_number`, `ignore_case`, and
            `order_by` becomes an `AND` filter.
            fields_mapping (Mapping[str, str], optional): Public field names mapped to internal names.
            suffix_operator_mapping (Mapping[str, Operator], optional): Extra suffix aliases (for example `_gte`).
            allow_field_references (bool, optional): Treat parameters ending in `_field` as field references. Default
            `False`.
            allow_ignore_case (bool, optional): Accept the reserved `ignore_case` parameter. Default `False`.
            ignore_case_fields (Sequence[str], optional): Allowed mapped fields for case-insensitive filters. Omitted
            allows every field. Default `None`.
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
            max_filters (int, optional): Max filter parameters (excluding reserved parameters). Default `100`.
            max_orders (int, optional): Max fields in `order_by`. Default `100`.
            max_in_values (int, optional): Max values per `IN`, `NOT_IN`, `OVERLAPS`, or `NOT_OVERLAPS` list. Default
            `100`.
            max_operator_allowlist (int, optional): Max size of `valid_operators` when set. Default `len(Operator)`.

        Raises:
            IntegrityError: If a parameter cannot be parsed.
            IntegrityError: If a structural limit is exceeded.
            IntegrityError: If a filter field has no rule, its rule rejects the operator, or a value cannot be parsed.
            InvalidColumnError: Field not allowed when `check_field_injection` is enabled.
            InvalidOperatorError: Operator not allowed when `check_operator_injection` is enabled.
            InvalidDirectionError: Direction not allowed when `check_direction_injection` is enabled.
            PaginationBoundsError: If page size exceeds its maximum when bounds checking is enabled.
            PaginationBoundsError: If page number exceeds its maximum when bounds checking is enabled.

        Returns:
            Criteria: Parsed criteria.
        """
        fields_mapping = fields_mapping or {}
        suffix_operator_mapping = cls._build_suffix_operator_mapping(mapping=suffix_operator_mapping)
        query_parameters = cls._parse_query_parameters(url=url)
        case_insensitive_fields = cls._parse_ignore_case_parameter(
            query_parameters=query_parameters,
            fields_mapping=fields_mapping,
            allow_ignore_case=allow_ignore_case,
            ignore_case_fields=ignore_case_fields,
        )
        filters = cls._parse_filters(
            query_parameters=query_parameters,
            fields_mapping=fields_mapping,
            suffix_operator_mapping=suffix_operator_mapping,
            allow_field_references=allow_field_references,
            case_insensitive_fields=case_insensitive_fields,
            field_rules=field_rules,
            max_filters=max_filters,
            max_in_values=max_in_values,
        )
        orders = cls._parse_orders(
            query_parameters=query_parameters,
            fields_mapping=fields_mapping,
            max_orders=max_orders,
        )
        page_size = cls._parse_page_size(query_parameters=query_parameters)
        page_number = cls._parse_page_number(query_parameters=query_parameters)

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
    def _build_suffix_operator_mapping(cls, *, mapping: Mapping[str, Operator] | None) -> dict[str, Operator]:
        """
        Build the normalized suffix-to-operator mapping.

        Args:
            mapping (Mapping[str, Operator], optional): Custom suffix operator mapping.

        Returns:
            dict[str, Operator]: The normalized suffix operator mapping.
        """
        suffix_operator_mapping = {
            cls._normalize_suffix(suffix=suffix): operator for suffix, operator in cls._SUFFIX_OPERATOR_MAPPING.items()
        }

        for suffix, operator in (mapping or {}).items():
            suffix_operator_mapping[cls._normalize_suffix(suffix=suffix)] = operator

        return suffix_operator_mapping

    @staticmethod
    def _normalize_suffix(*, suffix: str) -> str:
        """
        Normalize a suffix key.

        Args:
            suffix (str): The suffix to normalize.

        Returns:
            str: The normalized suffix.
        """
        return suffix.strip().lower().removeprefix('_')

    @staticmethod
    def _parse_query_parameters(*, url: str) -> dict[str, list[str]]:
        """
        Parse query parameters from a URL or a bare query string.

        Args:
            url (str): The URL or query string to parse.

        Returns:
            dict[str, list[str]]: The parsed query parameters.
        """
        query = urlparse(url=url).query
        if query:
            return parse_qs(qs=query, keep_blank_values=True)

        query = url.removeprefix('?').split('#', maxsplit=1)[0]
        if '=' in query or '&' in query:
            return parse_qs(qs=query, keep_blank_values=True)

        return {}

    @classmethod
    def _parse_filters(
        cls,
        *,
        query_parameters: Mapping[str, Sequence[str]],
        fields_mapping: Mapping[str, str],
        suffix_operator_mapping: Mapping[str, Operator],
        allow_field_references: bool,
        case_insensitive_fields: set[str],
        field_rules: Mapping[str, FilterFieldRule] | None,
        max_filters: int,
        max_in_values: int,
    ) -> list[Filter[Any]]:
        """
        Parse simple query parameters into `Filter` objects.

        Args:
            query_parameters (Mapping[str, Sequence[str]]): The query parameters from the URL.
            fields_mapping (Mapping[str, str]): The mapping of external to internal field names.
            suffix_operator_mapping (Mapping[str, Operator]): The suffix operator mapping.
            allow_field_references (bool): Whether `_field` parameters reference other fields.
            case_insensitive_fields (set[str]): Mapped fields whose filters ignore case.
            field_rules (Mapping[str, FilterFieldRule] | None): Per-field rules keyed by mapped field name.

        Raises:
            IntegrityError: If a filter value is invalid for its operator.
            IntegrityError: If a filter combines a value with a field reference incorrectly.
            IntegrityError: If a case-insensitive filter is invalid or an ignore_case field has no filter.
            IntegrityError: If a field rule is missing, rejects the operator, or cannot parse the value.
            IntegrityError: If the number of filters exceeds its limit.
            IntegrityError: If a list value exceeds its size limit.

        Returns:
            list[Filter[Any]]: The parsed filters.
        """
        filters: list[Filter[Any]] = []
        entries = cls._collect_filter_parameters(
            query_parameters=query_parameters,
            allow_field_references=allow_field_references,
            max_filters=max_filters,
            max_in_values=max_in_values,
        )
        for key, entry in entries.items():
            field_name, operator = cls._parse_filter_name(name=key, suffix_operator_mapping=suffix_operator_mapping)
            actual_field = fields_mapping.get(field_name, field_name)
            ignore_case = actual_field in case_insensitive_fields
            rule = cls._resolve_field_rule(field=actual_field, operator=operator, field_rules=field_rules)
            parsed_value = cls._parse_filter_operands(
                key=key,
                entry=entry,
                operator=operator,
                fields_mapping=fields_mapping,
                max_in_values=max_in_values,
                infer_types=not ignore_case and (rule is None or not rule.has_value_parsing()),
            )
            parsed_value = cls._apply_field_rule(field=actual_field, operator=operator, value=parsed_value, rule=rule)
            try:
                filters.append(
                    Filter(
                        field=actual_field,
                        operator=operator,
                        value=parsed_value,
                        ignore_case=ignore_case,
                    )
                )

            except IntegrityError as error:
                if not ignore_case and set(entry) == {'value'} and not isinstance(entry['value'], dict):
                    raise

                raise IntegrityError(message=f'SimpleUrlToCriteriaConverter filter <<<{key}>>>: {error}') from error

        unmatched_fields = sorted(case_insensitive_fields - {filter.field for filter in filters})
        if unmatched_fields:
            raise IntegrityError(message=f'SimpleUrlToCriteriaConverter ignore_case field <<<{unmatched_fields[0]}>>> has no matching filter.')  # noqa: E501  # fmt: skip

        return filters

    @classmethod
    def _collect_filter_parameters(
        cls,
        *,
        query_parameters: Mapping[str, Sequence[str]],
        allow_field_references: bool,
        max_filters: int,
        max_in_values: int,
    ) -> dict[str, dict[str, Any]]:
        """
        Group filter parameters by filter, separating literal values from field references.

        `price_between=5,10` stores a plain `value`, `price_between_field=low,high` stores a plain `value_field` when
        references are allowed, and `price_between[0]=5` or `price_between_field[1]=high` store numbered positions.

        Args:
            query_parameters (Mapping[str, Sequence[str]]): The query parameters from the URL.
            allow_field_references (bool): Whether a `_field` suffix marks a field reference.
            max_filters (int): Maximum number of filters.
            max_in_values (int): Upper bound for a numbered position.

        Raises:
            IntegrityError: If a parameter name has malformed brackets.
            IntegrityError: If the number of filters or a numbered position exceeds its limit.
            IntegrityError: If a value is given both with and without numbered positions.

        Returns:
            dict[str, dict[str, Any]]: Filter entries keyed by parameter name without the `_field` suffix or position.
        """
        entries: dict[str, dict[str, Any]] = {}
        for name, values in query_parameters.items():
            if name in cls._RESERVED_PARAMETERS:
                continue

            match = cls._PARAMETER_NAME_REGEX.match(string=name)
            position_string = match.group('position') if match else None
            if not match or (
                position_string is not None and not (position_string.isascii() and position_string.isdigit())
            ):  # noqa: E501
                raise IntegrityError(message=f'SimpleUrlToCriteriaConverter parameter <<<{name}>>> is malformed.')

            key = match.group('base')
            kind = 'value'
            if allow_field_references and key.lower().endswith(cls._FIELD_REFERENCE_SUFFIX):
                key = key[: -len(cls._FIELD_REFERENCE_SUFFIX)]
                kind = 'value_field'

            if key not in entries:
                cls._ensure_index_below_limit(index=len(entries), limit=max_filters, resource='filters')

            entry = entries.setdefault(key, {})
            if position_string is None:
                if isinstance(entry.get(kind), dict):
                    raise IntegrityError(message=f'SimpleUrlToCriteriaConverter filter <<<{key}>>> cannot mix numbered value positions with comma-separated values.')  # noqa: E501  # fmt: skip

                entry[kind] = list(values)
                continue

            position = cls._parse_index_below_limit(
                digits=position_string,
                limit=max_in_values,
                resource=f'value position <<<{name}>>>',
            )
            positions = entry.setdefault(kind, {})
            if not isinstance(positions, dict):
                raise IntegrityError(message=f'SimpleUrlToCriteriaConverter filter <<<{key}>>> cannot mix numbered value positions with comma-separated values.')  # noqa: E501  # fmt: skip

            positions[position] = values[0]

        return entries

    @classmethod
    def _parse_filter_operands(
        cls,
        *,
        key: str,
        entry: Mapping[str, Any],
        operator: Operator,
        fields_mapping: Mapping[str, str],
        max_in_values: int,
        infer_types: bool,
    ) -> object:
        """
        Build a filter value from its literal values, field references, or numbered positions.

        Args:
            key (str): The filter parameter name without the `_field` suffix, used in error messages.
            entry (Mapping[str, Any]): The collected `value` and `value_field` parameters.
            operator (Operator): The filter operator.
            fields_mapping (Mapping[str, str]): The mapping of external to internal field names.
            max_in_values (int): Maximum number of values in a list.
            infer_types (bool): Convert literal values to primitives; `False` keeps the raw strings.

        Raises:
            IntegrityError: If a value is combined with a field reference incorrectly.
            IntegrityError: If a literal value is invalid for its operator.
            IntegrityError: If a list exceeds its size limit or a referenced field name is invalid.

        Returns:
            object: The filter value.
        """
        values = entry.get('value')
        value_fields = entry.get('value_field')
        if isinstance(values, dict) or isinstance(value_fields, dict):
            if isinstance(values, list) or isinstance(value_fields, list):
                raise IntegrityError(message=f'SimpleUrlToCriteriaConverter filter <<<{key}>>> cannot mix numbered value positions with comma-separated values.')  # noqa: E501  # fmt: skip

            return cls._combine_numbered_operands(
                values=values or {},
                value_fields=value_fields or {},
                operator=operator,
                fields_mapping=fields_mapping,
                max_in_values=max_in_values,
                infer_types=infer_types,
                path=key,
            )

        if values is not None and value_fields is not None:
            raise IntegrityError(message=f'SimpleUrlToCriteriaConverter filter <<<{key}>>> cannot specify both a value and a field reference.')  # noqa: E501  # fmt: skip

        if value_fields is not None:
            if not operator.accepts_reference_list():
                return cls._build_field_reference(name=value_fields[0], fields_mapping=fields_mapping, path=key)

            names = cls._split_values(raw_values=value_fields, keep_empty=True)
            if operator.is_membership():
                cls._ensure_sequence_size(
                    values=names,
                    limit=max_in_values,
                    resource=f'IN values for filter <<<{key}>>>',
                )

            return [cls._build_field_reference(name=name, fields_mapping=fields_mapping, path=key) for name in names]

        raw_values = cast('list[str]', values)
        try:
            return cls._parse_filter_value(
                raw_values=raw_values,
                operator=operator,
                max_in_values=max_in_values,
                infer_types=infer_types,
            )

        except IntegrityError as error:
            if 'exceeds maximum limit' in str(error):
                raise error

            raw_value = ','.join(raw_values)
            raise IntegrityError(message=f'SimpleUrlToCriteriaConverter filter <<<{key}>>> has invalid value <<<{raw_value}>>> for operator <<<{operator.value}>>>.') from error  # noqa: E501  # fmt: skip

    @classmethod
    def _parse_orders(
        cls,
        *,
        query_parameters: Mapping[str, Sequence[str]],
        fields_mapping: Mapping[str, str],
        max_orders: int,
    ) -> list[Order]:
        """
        Parse the reserved `order_by` parameter into orders.

        Args:
            query_parameters (Mapping[str, Sequence[str]]): The query parameters from the URL.
            fields_mapping (Mapping[str, str]): The mapping of external to internal field names.
            max_orders (int): Maximum number of sort fields.

        Raises:
            IntegrityError: If `order_by` contains an empty field.
            IntegrityError: If the number of sort fields exceeds its limit.

        Returns:
            list[Order]: The parsed orders, empty when the parameter is absent.
        """
        raw_values = query_parameters.get(cls._ORDER_BY_PARAMETER)
        if raw_values is None:
            return []

        orders: list[Order] = []
        for index, item in enumerate(cls._split_values(raw_values=raw_values, keep_empty=True)):
            cls._ensure_index_below_limit(index=index, limit=max_orders, resource='order_by fields')
            descending = item.startswith('-')
            field_name = item.removeprefix('-')
            if not field_name:
                raise IntegrityError(message='SimpleUrlToCriteriaConverter parameter <<<order_by>>> contains an empty field.')  # noqa: E501  # fmt: skip

            orders.append(
                Order(
                    field=fields_mapping.get(field_name, field_name),
                    direction=Direction.DESC if descending else Direction.ASC,
                )
            )

        return orders

    @classmethod
    def _parse_ignore_case_parameter(
        cls,
        *,
        query_parameters: Mapping[str, Sequence[str]],
        fields_mapping: Mapping[str, str],
        allow_ignore_case: bool,
        ignore_case_fields: Sequence[str] | None,
    ) -> set[str]:
        """
        Parse the reserved `ignore_case` parameter into mapped field names.

        Args:
            query_parameters (Mapping[str, Sequence[str]]): The query parameters from the URL.
            fields_mapping (Mapping[str, str]): The mapping of external to internal field names.
            allow_ignore_case (bool): Whether the URL may use the `ignore_case` parameter.
            ignore_case_fields (Sequence[str] | None): Allowed mapped fields, or `None` to allow every field.

        Raises:
            IntegrityError: If `ignore_case` is used without `allow_ignore_case`.
            IntegrityError: If `ignore_case` lists no fields.
            IntegrityError: If a listed field is not in `ignore_case_fields`.

        Returns:
            set[str]: Mapped fields whose filters ignore case, empty when the parameter is absent.
        """
        raw_values = query_parameters.get(cls._IGNORE_CASE_PARAMETER)
        if raw_values is None:
            return set()

        if not allow_ignore_case:
            raise IntegrityError(message='SimpleUrlToCriteriaConverter parameter <<<ignore_case>>> cannot be used unless allow_ignore_case is enabled.')  # noqa: E501  # fmt: skip

        names = cls._split_values(raw_values=raw_values, keep_empty=False)
        if not names:
            raise IntegrityError(message='SimpleUrlToCriteriaConverter parameter <<<ignore_case>>> must list at least one field.')  # noqa: E501  # fmt: skip

        fields = {fields_mapping.get(name, name) for name in names}
        for field in sorted(fields):
            if ignore_case_fields is not None and field not in ignore_case_fields:
                raise IntegrityError(message=f'SimpleUrlToCriteriaConverter field <<<{field}>>> does not allow ignore_case.')  # noqa: E501  # fmt: skip

        return fields

    @classmethod
    def _parse_filter_name(
        cls,
        *,
        name: str,
        suffix_operator_mapping: Mapping[str, Operator],
    ) -> tuple[str, Operator]:
        """
        Parse a filter query parameter name into a field and operator.

        Args:
            name (str): The query parameter name.
            suffix_operator_mapping (Mapping[str, Operator]): The suffix operator mapping.

        Returns:
            tuple[str, Operator]: The field name and operator.
        """
        normalized_name = name.lower()
        for suffix in sorted((suffix for suffix in suffix_operator_mapping if suffix), key=len, reverse=True):
            token = f'_{suffix}'
            if normalized_name.endswith(token):
                return name[: -len(token)], suffix_operator_mapping[suffix]

        return name, suffix_operator_mapping['']

    @classmethod
    def _parse_filter_value(
        cls,
        *,
        raw_values: Sequence[str],
        operator: Operator,
        max_in_values: int,
        infer_types: bool = True,
    ) -> object:
        """
        Parse the raw filter values based on the operator.

        Args:
            raw_values (Sequence[str]): The raw values from the query parameter.
            operator (Operator): The operator to use for parsing.
            max_in_values (int): Maximum number of values allowed in a list.
            infer_types (bool, optional): Convert raw strings to primitives. `False` keeps raw strings for a field rule.
            Default `True`.

        Raises:
            IntegrityError: If a range value does not contain exactly two items.
            IntegrityError: If a list value is empty.
            IntegrityError: If a list value exceeds its size limit.
            IntegrityError: If overlap values are invalid.

        Returns:
            object: The parsed filter value.
        """
        if operator in (Operator.IS_NULL, Operator.IS_NOT_NULL):
            return None

        if operator in (Operator.BETWEEN, Operator.NOT_BETWEEN):
            return cls._parse_between_values(raw_values=raw_values, infer_types=infer_types)

        if operator in (Operator.IN, Operator.NOT_IN):
            return cls._parse_list_values(raw_values=raw_values, max_in_values=max_in_values, infer_types=infer_types)

        if operator in (Operator.OVERLAPS, Operator.NOT_OVERLAPS):
            values = cls._parse_list_values(raw_values=raw_values, max_in_values=max_in_values, infer_types=infer_types)
            return cls._validate_overlap_values(value=values)

        return cls._convert_primitive(value=raw_values[0]) if infer_types else raw_values[0]

    @classmethod
    def _parse_between_values(cls, *, raw_values: Sequence[str], infer_types: bool = True) -> list[Any]:
        """
        Parse between operator values.

        Args:
            raw_values (Sequence[str]): The raw values from the query parameter.
            infer_types (bool, optional): Convert raw strings to primitives. Default `True`.

        Raises:
            IntegrityError: If exactly two values are not provided.

        Returns:
            list[Any]: The parsed between values.
        """
        parts = cls._split_values(raw_values=raw_values, keep_empty=True)
        if len(parts) != 2:
            raise IntegrityError(message=f'SimpleUrlToCriteriaConverter filter <<<{",".join(raw_values)}>>> expects exactly two values.')  # noqa: E501  # fmt: skip

        return [cls._convert_primitive(value=part) if infer_types else part for part in parts]

    @classmethod
    def _parse_list_values(
        cls,
        *,
        raw_values: Sequence[str],
        max_in_values: int,
        infer_types: bool = True,
    ) -> list[Any]:
        """
        Parse list-valued operator values.

        Args:
            raw_values (Sequence[str]): The raw values from the query parameter.
            max_in_values (int): Maximum number of values allowed.
            infer_types (bool, optional): Convert raw strings to primitives. Default `True`.

        Raises:
            IntegrityError: If the list is empty.
            IntegrityError: If the list exceeds its size limit.

        Returns:
            list[Any]: The parsed list values.
        """
        parts = cls._split_values(raw_values=raw_values, keep_empty=False)
        if not parts:
            raise IntegrityError(message=f'SimpleUrlToCriteriaConverter filter <<<{",".join(raw_values)}>>> expects at least one value.')  # noqa: E501  # fmt: skip

        parsed_values = [cls._convert_primitive(value=part) if infer_types else part for part in parts]
        cls._ensure_sequence_size(
            values=parsed_values,
            limit=max_in_values,
            resource=f'IN values for filter <<<{",".join(raw_values)}>>>',
        )

        return parsed_values

    @staticmethod
    def _split_values(*, raw_values: Sequence[str], keep_empty: bool) -> list[str]:
        """
        Split raw query parameter values by commas.

        Args:
            raw_values (Sequence[str]): The raw values from the query parameter.
            keep_empty (bool): Whether empty values should be kept.

        Returns:
            list[str]: The split values.
        """
        parts: list[str] = []
        for raw_value in raw_values:
            for part in raw_value.split(','):
                stripped_part = part.strip()
                if keep_empty or stripped_part:
                    parts.append(stripped_part)

        return parts
