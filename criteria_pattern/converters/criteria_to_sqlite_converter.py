"""
SQLite SQL converter for Criteria objects.
"""

from collections.abc import Iterable, Mapping, Sequence
from json import dumps
from typing import Any, assert_never, cast

from criteria_pattern import Criteria, Direction, FieldReference, JsonField, Operator
from criteria_pattern.errors import IntegrityError
from criteria_pattern.models.criteria import AndCriteria, NotCriteria, OrCriteria

from ._base_sql_converter import BaseSqlConverter
from .filter_field_rule import FilterFieldRule


class CriteriaToSqliteConverter(BaseSqlConverter):
    r"""
    Convert `Criteria` objects into SQLite `SELECT` statements.

    The converter preserves `AND`, `OR`, and `NOT` criteria composition, quotes selected columns and table identifiers,
    and returns named parameters suitable for SQLite `:name` placeholders. Allowlist checks are enabled by default through the
    `check_*_injection` flags.

    Example:
    ```python
    from criteria_pattern import Criteria, Filter, Operator
    from criteria_pattern.converters import CriteriaToSqliteConverter

    is_adult = Criteria(filters=[Filter(field='age', operator=Operator.GREATER_OR_EQUAL, value=18)])
    email_is_gmail = Criteria(filters=[Filter(field='email', operator=Operator.ENDS_WITH, value='@gmail.com')])
    email_is_yahoo = Criteria(filters=[Filter(field='email', operator=Operator.ENDS_WITH, value='@yahoo.com')])

    query, parameters = CriteriaToSqliteConverter.convert(
        criteria=is_adult & (email_is_gmail | email_is_yahoo),
        table='user',
        valid_columns=['age', 'email'],
        valid_operators=[Operator.GREATER_OR_EQUAL, Operator.ENDS_WITH],
    )
    print(query)
    print(parameters)
    # >>> SELECT * FROM "user" WHERE ("age" >= :parameter_0 AND ("email" LIKE '%' || :parameter_1 ESCAPE '\' OR "email" LIKE '%' || :parameter_2 ESCAPE '\'));
    # >>> {'parameter_0': 18, 'parameter_1': '@gmail.com', 'parameter_2': '@yahoo.com'}
    ```
    """  # noqa: E501  # fmt: skip

    DEFAULT_MAX_CRITERIA_COMPOSITION_DEPTH = 32
    DEFAULT_MAX_IN_VALUES = 100
    DEFAULT_MAX_PAGE_SIZE = 1000
    DEFAULT_MAX_PAGE_NUMBER = 10000
    DEFAULT_MAX_OPERATOR_ALLOWLIST = len(Operator)
    IGNORE_CASE_SUBSTRING_OPERATORS = frozenset(
        {
            Operator.CONTAINS,
            Operator.NOT_CONTAINS,
            Operator.STARTS_WITH,
            Operator.NOT_STARTS_WITH,
            Operator.ENDS_WITH,
            Operator.NOT_ENDS_WITH,
        }
    )

    @classmethod
    def convert(
        cls,
        criteria: Criteria,
        table: str,
        columns: Sequence[str] | None = None,
        columns_mapping: Mapping[str, str | JsonField] | None = None,
        check_table_injection: bool = True,
        check_column_injection: bool = True,
        check_criteria_injection: bool = True,
        check_operator_injection: bool = True,
        check_direction_injection: bool = True,
        check_pagination_bounds: bool = True,
        valid_tables: Sequence[str] | None = None,
        valid_columns: Sequence[str] | None = None,
        valid_operators: Sequence[Operator] | None = None,
        valid_directions: Sequence[Direction] | None = None,
        max_page_size: int = DEFAULT_MAX_PAGE_SIZE,
        max_page_number: int = DEFAULT_MAX_PAGE_NUMBER,
        max_criteria_depth: int = DEFAULT_MAX_CRITERIA_COMPOSITION_DEPTH,
        max_in_values: int = DEFAULT_MAX_IN_VALUES,
        max_operator_allowlist: int = DEFAULT_MAX_OPERATOR_ALLOWLIST,
        field_rules: Mapping[str, FilterFieldRule] | None = None,
    ) -> tuple[str, dict[str, Any]]:
        r"""
        Convert criteria into a SQLite query and parameter mapping.

        The query binds comparison values and JSON keys or paths as parameters. Validation is enabled by default.
        An omitted or empty allowlist denies all entries for its dimension. Omitted `valid_tables` defaults to the
        given `table`.

        Args:
            criteria (Criteria): Criteria to convert.
            table (str): Table to query.
            columns (Sequence[str], optional): Selected columns. Default `['*']` (`'*'` skips column allowlist check).
            columns_mapping (Mapping[str, str | JsonField], optional): Maps criteria field names to SQL column names
            or `JsonField` targets. JSON targets and column names can be used for filters or orders.
            check_table_injection (bool, optional): Validate `table` against `valid_tables`. Default `True`.
            check_column_injection (bool, optional): Validate `columns` and mapping targets. Default `True`.
            check_criteria_injection (bool, optional): Validate criteria fields after mapping. Default `True`.
            check_operator_injection (bool, optional): Validate operators against `valid_operators`. Default `True`.
            check_direction_injection (bool, optional): Validate directions against `valid_directions`. Default `True`.
            check_pagination_bounds (bool, optional): Cap criteria pagination. Default `True`.
            valid_tables (Sequence[str], optional): Allowed tables; omitted allows only `table`.
            valid_columns (Sequence[str], optional): Allowed SQL column names, including backing columns for JSON
            filters, including both operands of field comparisons. An omitted or empty sequence allows no column names.
            valid_operators (Sequence[Operator], optional): Allowed operators; omitted or `[]` allows none.
            valid_directions (Sequence[Direction], optional): Allowed directions; omitted or `[]` allows none.
            max_page_size (int, optional): Max `criteria.page_size`. Default `1000`.
            max_page_number (int, optional): Max `criteria.page_number`. Default `10000`.
            max_criteria_depth (int, optional): Max `AND` / `OR` / `NOT` nesting depth. Default `32`.
            max_in_values (int, optional): Max values per `IN`, `NOT_IN`, `OVERLAPS`, or `NOT_OVERLAPS` list. Default
            `100`.
            max_operator_allowlist (int, optional): Max size of `valid_operators` when set. Default `len(Operator)`.
            field_rules (Mapping[str, FilterFieldRule], optional): Allowed operators per criteria field, keyed by
            field name before `columns_mapping`. When set, every filter field needs a rule. Only `operators` is
            enforced; `parse_value` is ignored because values are already typed.
            Default `None`.

        Raises:
            IntegrityError: If criteria nesting exceeds `max_criteria_depth`.
            IntegrityError: If a list exceeds `max_in_values`.
            IntegrityError: If the operator allowlist exceeds `max_operator_allowlist`.
            IntegrityError: If overlap values are invalid.
            IntegrityError: If an overlap filter targets a JSON field.
            InvalidTableError: Table not allowed when `check_table_injection` is enabled.
            InvalidColumnError: If a selected column is not allowed when column checking is enabled.
            InvalidColumnError: If a mapping target is not allowed when column checking is enabled.
            InvalidColumnError: If a criteria field is not allowed when criteria checking is enabled.
            InvalidOperatorError: Operator not allowed when `check_operator_injection` is enabled.
            IntegrityError: If a filter field has no rule or its rule does not allow the operator.
            InvalidDirectionError: Direction not allowed when `check_direction_injection` is enabled.
            PaginationBoundsError: If page size exceeds its maximum when `check_pagination_bounds` is enabled.
            PaginationBoundsError: If page number exceeds its maximum when `check_pagination_bounds` is enabled.

        Returns:
            tuple[str, dict[str, Any]]: SQLite query string and named query parameters.

        Example:
        ```python
        from criteria_pattern import Criteria, Filter, Operator
        from criteria_pattern.converters import CriteriaToSqliteConverter

        is_adult = Criteria(filters=[Filter(field='age', operator=Operator.GREATER_OR_EQUAL, value=18)])
        email_is_gmail = Criteria(filters=[Filter(field='email', operator=Operator.ENDS_WITH, value='@gmail.com')])
        email_is_yahoo = Criteria(filters=[Filter(field='email', operator=Operator.ENDS_WITH, value='@yahoo.com')])

        query, parameters = CriteriaToSqliteConverter.convert(
            criteria=is_adult & (email_is_gmail | email_is_yahoo),
            table='user',
            valid_columns=['age', 'email'],
            valid_operators=[Operator.GREATER_OR_EQUAL, Operator.ENDS_WITH],
        )
        print(query)
        print(parameters)
        # >>> SELECT * FROM "user" WHERE ("age" >= :parameter_0 AND ("email" LIKE '%' || :parameter_1 ESCAPE '\' OR "email" LIKE '%' || :parameter_2 ESCAPE '\'));
        # >>> {'parameter_0': 18, 'parameter_1': '@gmail.com', 'parameter_2': '@yahoo.com'}
        ```
        """  # noqa: E501  # fmt: skip
        columns = columns or ['*']
        columns_mapping = columns_mapping or {}
        cls._validate_conversion(
            criteria=criteria,
            table=table,
            columns=columns,
            columns_mapping=columns_mapping,
            check_table_injection=check_table_injection,
            check_column_injection=check_column_injection,
            check_criteria_injection=check_criteria_injection,
            check_operator_injection=check_operator_injection,
            check_direction_injection=check_direction_injection,
            check_pagination_bounds=check_pagination_bounds,
            valid_tables=valid_tables,
            valid_columns=valid_columns,
            valid_operators=valid_operators,
            valid_directions=valid_directions,
            max_page_size=max_page_size,
            max_page_number=max_page_number,
            max_criteria_depth=max_criteria_depth,
            max_in_values=max_in_values,
            max_operator_allowlist=max_operator_allowlist,
            field_rules=field_rules,
        )

        quoted_columns = [
            '*' if column == '*' else cls._quote_double_quoted_identifier(identifier=column) for column in columns
        ]
        quoted_table = cls._quote_double_quoted_qualified_name(name=table)
        query = f'SELECT {", ".join(quoted_columns)} FROM {quoted_table}'  # noqa: S608  # nosec
        parameters: dict[str, Any] = {}
        parameters_counter = 0

        if criteria.has_filters():
            where_clause, parameters = cls._process_filters(criteria=criteria, columns_mapping=columns_mapping)
            query += f' WHERE {where_clause}'
            parameters_counter = len(parameters)

        if criteria.has_orders():
            order_clause = cls._process_orders(
                criteria=criteria,
                columns_mapping=columns_mapping,
                parameters=parameters,
            )
            query += f' ORDER BY {order_clause}'
            parameters_counter = len(parameters)

        if criteria.has_page_size():
            limit_parameter = f'limit_{parameters_counter}'
            parameters[limit_parameter] = criteria.page_size
            query += f' LIMIT :{limit_parameter}'
            parameters_counter += 1

        if criteria.has_pagination():
            offset_parameter = f'offset_{parameters_counter}'
            offset_value = criteria.page_size * (criteria.page_number - 1)  # type: ignore[ty:unsupported-operator]
            parameters[offset_parameter] = offset_value
            query += f' OFFSET :{offset_parameter}'
            parameters_counter += 1

        return f'{query};', parameters

    @classmethod
    def _process_filters(
        cls,
        *,
        criteria: Criteria,
        columns_mapping: Mapping[str, str | JsonField],
    ) -> tuple[str, dict[str, Any]]:
        """
        Render the filter predicate for an SQL `WHERE` clause.

        Args:
            criteria (Criteria): Criteria tree containing the filters.
            columns_mapping (Mapping[str, str | JsonField]): SQL columns or JSON targets by field.

        Raises:
            IntegrityError: If a reference or an overlap filter maps to a JSON field.
            IntegrityError: If an overlap filter contains invalid values.

        Returns:
            tuple[str, dict[str, Any]]: SQL predicate and named bindings for filter values and JSON paths.
        """
        return cls._process_filters_recursive(criteria=criteria, columns_mapping=columns_mapping)

    @classmethod
    def _process_filters_recursive(  # noqa: C901
        cls,
        *,
        criteria: Criteria,
        columns_mapping: Mapping[str, str | JsonField],
        parameters_counter: int = 0,
    ) -> tuple[str, dict[str, Any]]:
        """
        Render a criterion and its nested filter predicates.

        Args:
            criteria (Criteria): Criteria subtree containing the filters.
            columns_mapping (Mapping[str, str | JsonField]): SQL columns or JSON targets by field.
            parameters_counter (int): Starting index for the generated parameter names.

        Raises:
            IntegrityError: If an overlap filter targets a JSON field.
            IntegrityError: If an overlap filter contains invalid comparison values.

        Returns:
            tuple[str, dict[str, Any]]: SQL predicate and named bindings for filter values and JSON paths.
        """
        filters = ''
        parameters: dict[str, Any] = {}

        if isinstance(criteria, AndCriteria):
            left_conditions, left_parameters = cls._process_filters_recursive(
                criteria=criteria.left,
                columns_mapping=columns_mapping,
                parameters_counter=parameters_counter,
            )
            parameters_counter += len(left_parameters)
            parameters.update(left_parameters)

            right_conditions, right_parameters = cls._process_filters_recursive(
                criteria=criteria.right,
                columns_mapping=columns_mapping,
                parameters_counter=parameters_counter,
            )
            parameters_counter += len(right_parameters)
            parameters.update(right_parameters)

            if left_conditions and right_conditions:
                filters += f'({left_conditions} AND {right_conditions})'

            elif left_conditions:
                filters += left_conditions

            elif right_conditions:
                filters += right_conditions

            return filters, parameters

        if isinstance(criteria, OrCriteria):
            left_conditions, left_parameters = cls._process_filters_recursive(
                criteria=criteria.left,
                columns_mapping=columns_mapping,
                parameters_counter=parameters_counter,
            )
            parameters_counter += len(left_parameters)
            parameters.update(left_parameters)

            right_conditions, right_parameters = cls._process_filters_recursive(
                criteria=criteria.right,
                columns_mapping=columns_mapping,
                parameters_counter=parameters_counter,
            )
            parameters_counter += len(right_parameters)
            parameters.update(right_parameters)

            if left_conditions and right_conditions:
                filters += f'({left_conditions} OR {right_conditions})'

            elif left_conditions:
                filters += left_conditions

            elif right_conditions:
                filters += right_conditions

            return filters, parameters

        if isinstance(criteria, NotCriteria):
            not_conditions, not_parameters = cls._process_filters_recursive(
                criteria=criteria.criteria,
                columns_mapping=columns_mapping,
                parameters_counter=parameters_counter,
            )
            parameters_counter += len(not_parameters)
            parameters.update(not_parameters)

            if not_conditions:
                filters += f'NOT ({not_conditions})'

            return filters, parameters

        filter_conditions = []
        lowercase_text = '(LOWER({}) COLLATE BINARY)'
        for filter in criteria.filters:
            operator = Operator(value=filter.operator)
            filter_field, json_key = cls._resolve_filter_column(
                field=filter.field,
                columns_mapping=columns_mapping,
                allow_json_field=not filter.referenced_fields(),
            )
            quoted_filter_field = cls._quote_double_quoted_identifier(identifier=filter_field)
            if json_key is not None:
                if filter.ignore_case and operator.is_overlap():
                    raise IntegrityError(message='Array overlap with ignore_case requires an ordinary SQL column.')

                if operator.is_overlap():
                    raise IntegrityError(message='Array overlap requires an ordinary SQL column.')

                path_parameter = f'json_path_{parameters_counter + len(parameters)}'
                parameters[path_parameter] = f'$.{dumps(json_key, ensure_ascii=False)}'
                quoted_filter_field = f"CASE WHEN json_type({quoted_filter_field}, :{path_parameter}) = 'text' THEN json_extract({quoted_filter_field}, :{path_parameter}) END"  # noqa: E501

            value = filter.value
            sql_operands = cls._render_filter_operands(
                operator=operator,
                value=value,
                ignore_case=filter.ignore_case,
                columns_mapping=columns_mapping,
                parameters=parameters,
                parameter_start=parameters_counter,
            )

            wildcard = "'%'"
            escape_clause = cls.SQL_LIKE_ESCAPE_CLAUSE
            if filter.ignore_case and not operator.is_overlap():
                quoted_filter_field = lowercase_text.format(quoted_filter_field)
                sql_operands = [lowercase_text.format(operand) for operand in sql_operands]
                if operator in cls.IGNORE_CASE_SUBSTRING_OPERATORS:
                    operand = sql_operands[0]
                    if operator in (Operator.CONTAINS, Operator.NOT_CONTAINS):
                        comparison = '>' if operator is Operator.CONTAINS else '='
                        condition = f'INSTR({quoted_filter_field}, {operand}) {comparison} 0'

                    elif operator in (Operator.STARTS_WITH, Operator.NOT_STARTS_WITH):
                        comparison = '=' if operator is Operator.STARTS_WITH else '!='
                        condition = f'INSTR({quoted_filter_field}, {operand}) {comparison} 1'

                    else:  # ENDS_WITH or NOT_ENDS_WITH
                        left = f'CAST({quoted_filter_field} AS BLOB)'
                        right = f'CAST({operand} AS BLOB)'
                        comparison = '=' if operator is Operator.ENDS_WITH else '!='
                        start = f'MAX(1, LENGTH({left}) - LENGTH({right}) + 1)'
                        condition = f'SUBSTR({left}, {start}) {comparison} {right}'

                    filter_conditions.append(condition)
                    continue

            if operator in cls.LIKE_VALUE_OPERATORS and isinstance(value, FieldReference):
                wildcard = 'CHAR(37)'
                escaped_wildcard = f"'!' || {wildcard}"
                escaped_pattern = f"REPLACE({sql_operands[0]}, '!', '!!')"
                escaped_pattern = f'REPLACE({escaped_pattern}, {wildcard}, {escaped_wildcard})'
                sql_operands[0] = f"REPLACE({escaped_pattern}, '_', '!_')"
                escape_clause = " ESCAPE '!'"

            match operator:
                case Operator.EQUAL:
                    filter_conditions.append(f'{quoted_filter_field} = {sql_operands[0]}')

                case Operator.NOT_EQUAL:
                    filter_conditions.append(f'{quoted_filter_field} != {sql_operands[0]}')

                case Operator.GREATER:
                    filter_conditions.append(f'{quoted_filter_field} > {sql_operands[0]}')

                case Operator.GREATER_OR_EQUAL:
                    filter_conditions.append(f'{quoted_filter_field} >= {sql_operands[0]}')

                case Operator.LESS:
                    filter_conditions.append(f'{quoted_filter_field} < {sql_operands[0]}')

                case Operator.LESS_OR_EQUAL:
                    filter_conditions.append(f'{quoted_filter_field} <= {sql_operands[0]}')

                case Operator.LIKE:
                    filter_conditions.append(f'{quoted_filter_field} LIKE {sql_operands[0]}{escape_clause}')

                case Operator.NOT_LIKE:
                    filter_conditions.append(f'{quoted_filter_field} NOT LIKE {sql_operands[0]}{escape_clause}')

                case Operator.CONTAINS:
                    filter_conditions.append(
                        f'{quoted_filter_field} LIKE {wildcard} || {sql_operands[0]} || {wildcard}{escape_clause}'
                    )

                case Operator.NOT_CONTAINS:
                    filter_conditions.append(
                        f'{quoted_filter_field} NOT LIKE {wildcard} || {sql_operands[0]} || {wildcard}{escape_clause}'
                    )

                case Operator.STARTS_WITH:
                    filter_conditions.append(
                        f'{quoted_filter_field} LIKE {sql_operands[0]} || {wildcard}{escape_clause}'
                    )

                case Operator.NOT_STARTS_WITH:
                    filter_conditions.append(
                        f'{quoted_filter_field} NOT LIKE {sql_operands[0]} || {wildcard}{escape_clause}'
                    )

                case Operator.ENDS_WITH:
                    filter_conditions.append(
                        f'{quoted_filter_field} LIKE {wildcard} || {sql_operands[0]}{escape_clause}'
                    )

                case Operator.NOT_ENDS_WITH:
                    filter_conditions.append(
                        f'{quoted_filter_field} NOT LIKE {wildcard} || {sql_operands[0]}{escape_clause}'
                    )

                case Operator.BETWEEN:
                    filter_conditions.append(f'{quoted_filter_field} BETWEEN {sql_operands[0]} AND {sql_operands[1]}')

                case Operator.NOT_BETWEEN:
                    filter_conditions.append(
                        f'{quoted_filter_field} NOT BETWEEN {sql_operands[0]} AND {sql_operands[1]}'
                    )

                case Operator.IS_NULL:
                    filter_conditions.append(f'{quoted_filter_field} IS NULL')

                case Operator.IS_NOT_NULL:
                    filter_conditions.append(f'{quoted_filter_field} IS NOT NULL')

                case Operator.IN:
                    filter_conditions.append(f'{quoted_filter_field} IN ({", ".join(sql_operands)})')

                case Operator.NOT_IN:
                    filter_conditions.append(f'{quoted_filter_field} NOT IN ({", ".join(sql_operands)})')

                case Operator.OVERLAPS | Operator.NOT_OVERLAPS:
                    right = sql_operands[0]
                    if filter.ignore_case:
                        stored = lowercase_text.format('stored.value')
                        requested = lowercase_text.format('requested.value')
                        overlap = f"(CASE WHEN json_type({quoted_filter_field}) = 'array' THEN EXISTS (SELECT 1 FROM (SELECT {quoted_filter_field} AS source_array) AS operands JOIN json_each(operands.source_array) AS stored JOIN json_each({right}) AS requested ON stored.type = 'text' AND {stored} = {requested}) END)"  # noqa: E501, S608

                    elif isinstance(value, FieldReference):
                        overlap = f"(CASE WHEN {quoted_filter_field} IS NULL OR {right} IS NULL THEN NULL ELSE EXISTS (SELECT 1 FROM (SELECT {quoted_filter_field} AS left_array, {right} AS right_array) AS operands JOIN json_each(operands.left_array) AS stored JOIN json_each(operands.right_array) AS requested ON stored.value = requested.value AND (stored.type = requested.type OR (stored.type IN ('integer', 'real') AND requested.type IN ('integer', 'real')))) END)"  # noqa: E501, S608

                    else:
                        overlap = f"(CASE WHEN {quoted_filter_field} IS NULL THEN NULL ELSE EXISTS (SELECT 1 FROM json_each({quoted_filter_field}) AS stored JOIN json_each({right}) AS requested ON stored.value = requested.value AND (stored.type = requested.type OR (stored.type IN ('integer', 'real') AND requested.type IN ('integer', 'real')))) END)"  # noqa: E501, S608

                    filter_conditions.append(f'NOT ({overlap})' if operator is Operator.NOT_OVERLAPS else overlap)

                case _:  # pragma: no cover
                    assert_never(operator)

        filters = ' AND '.join(filter_conditions)

        return filters, parameters

    @classmethod
    def _render_filter_operands(
        cls,
        *,
        operator: Operator,
        value: object,
        ignore_case: bool,
        columns_mapping: Mapping[str, str | JsonField],
        parameters: dict[str, Any],
        parameter_start: int,
    ) -> list[str]:
        """
        Resolve field references and bind literal operands in their original order.

        Args:
            operator (Operator): Operator that determines the shape of the filter value.
            value (object): Filter comparison value.
            ignore_case (bool): Bind literal text for case-insensitive searches.
            columns_mapping (Mapping[str, str | JsonField]): SQL columns or JSON targets by field.
            parameters (dict[str, Any]): Bindings to update with each literal operand.
            parameter_start (int): Starting parameter index for the current filter group.

        Raises:
            IntegrityError: If a reference maps to a JSON field or an overlap filter contains invalid values.

        Returns:
            list[str]: Quoted SQL columns and parameter placeholders in operand order.
        """
        if operator.is_null_check():
            return []

        operands: Iterable[object]
        if operator.is_range():
            bounds = cast('Sequence[object]', value)
            operands = (bounds[0], bounds[1])

        elif operator.is_membership() and not isinstance(value, FieldReference):
            operands = cast('Iterable[object]', value)

        else:
            operands = (value,)

        sql_operands: list[str] = []
        for operand in operands:
            if isinstance(operand, FieldReference):
                column, _ = cls._resolve_filter_column(
                    field=operand.field,
                    columns_mapping=columns_mapping,
                    allow_json_field=False,
                )
                sql_operands.append(cls._quote_double_quoted_identifier(identifier=column))
                continue

            if operator in cls.LIKE_VALUE_OPERATORS and not ignore_case:
                operand = cls._escape_like_pattern_value(value=operand)

            elif operator.is_overlap():
                operand = dumps(cls._validate_overlap_values(value=operand), allow_nan=False)

            parameter_name = f'parameter_{parameter_start + len(parameters)}'
            parameters[parameter_name] = operand
            sql_operands.append(f':{parameter_name}')

        return sql_operands

    @classmethod
    def _process_orders(
        cls, *, criteria: Criteria, columns_mapping: Mapping[str, str | JsonField], parameters: dict[str, Any]
    ) -> str:
        """
        Render the sort expressions for an SQL `ORDER BY` clause.

        Args:
            criteria (Criteria): Criteria containing the sort orders.
            columns_mapping (Mapping[str, str | JsonField]): Column mappings used to resolve each order field.
            parameters (dict[str, Any]): Bindings to update with JSON paths.

        Returns:
            str: Comma-separated sort expressions.
        """
        orders = ''

        for order in criteria.orders:
            order_field, json_key = cls._resolve_filter_column(field=order.field, columns_mapping=columns_mapping)
            quoted_order_field = cls._quote_double_quoted_identifier(identifier=order_field)
            if json_key is not None:
                path_parameter = f'json_path_{len(parameters)}'
                parameters[path_parameter] = f'$.{dumps(json_key, ensure_ascii=False)}'
                quoted_order_field = f"CASE WHEN json_type({quoted_order_field}, :{path_parameter}) = 'text' THEN json_extract({quoted_order_field}, :{path_parameter}) END"  # noqa: E501

            direction = Direction(value=order.direction)
            match direction:
                case Direction.ASC:
                    orders += f'{quoted_order_field} ASC, '

                case Direction.DESC:
                    orders += f'{quoted_order_field} DESC, '

                case _:  # pragma: no cover
                    assert_never(direction)

        return orders.rstrip(', ')

    @classmethod
    def _escape_double_quoted_identifier(cls, *, identifier: str) -> str:
        """
        Escape a PostgreSQL/SQLite double-quoted identifier body.

        Args:
            identifier (str): Unquoted identifier text.

        Returns:
            str: Escaped identifier body without surrounding quotes.
        """
        return identifier.replace('"', '""')

    @classmethod
    def _quote_double_quoted_identifier(cls, *, identifier: str) -> str:
        """
        Quote a PostgreSQL/SQLite identifier.

        Args:
            identifier (str): Identifier to quote.

        Returns:
            str: Quoted identifier.
        """
        return f'"{cls._escape_double_quoted_identifier(identifier=identifier)}"'

    @classmethod
    def _quote_double_quoted_qualified_name(cls, *, name: str) -> str:
        """
        Quote a schema-qualified PostgreSQL/SQLite name.

        Args:
            name (str): Qualified or unqualified table name.

        Returns:
            str: Quoted qualified name.
        """
        return '.'.join(cls._quote_double_quoted_identifier(identifier=part) for part in name.split('.'))

    @classmethod
    def _escape_like_pattern_value(cls, *, value: object) -> object:
        """
        Escape SQL LIKE wildcard characters in a bound parameter value.

        Args:
            value (object): Filter value to escape.

        Returns:
            object: Escaped string values, or the original value for non-strings.
        """
        if not isinstance(value, str):
            return value

        return value.replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_')
