"""
SQLite SQL converter for Criteria objects.
"""

from collections.abc import Iterable, Iterator, Mapping, Sequence
from json import dumps
from math import isfinite
from typing import Any, assert_never, cast

from criteria_pattern import Criteria, Direction, FieldReference, JsonField, Operator
from criteria_pattern.errors import (
    IntegrityError,
    InvalidColumnError,
    InvalidDirectionError,
    InvalidOperatorError,
    InvalidTableError,
    PaginationBoundsError,
)
from criteria_pattern.models.criteria import AndCriteria, NotCriteria, OrCriteria


class CriteriaToSqliteConverter:
    """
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
    # >>> SELECT * FROM "user" WHERE ("age" >= :parameter_0 AND ("email" LIKE '%' || :parameter_1 || '%' OR "email" LIKE '%' || :parameter_2 || '%'));
    # >>> {'parameter_0': 18, 'parameter_1': '@gmail.com', 'parameter_2': '@yahoo.com'}
    ```
    """  # noqa: E501  # fmt: skip

    DEFAULT_MAX_CRITERIA_COMPOSITION_DEPTH = 32
    DEFAULT_MAX_IN_VALUES = 100
    DEFAULT_MAX_PAGE_SIZE = 1000
    DEFAULT_MAX_PAGE_NUMBER = 10000
    DEFAULT_MAX_OPERATOR_ALLOWLIST = len(Operator)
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
    def convert(  # noqa: C901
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
    ) -> tuple[str, dict[str, Any]]:
        """
        Convert criteria into a SQLite query and parameter mapping.

        The query binds comparison values and JSON keys or paths as parameters. Validation is enabled by default.
        An omitted or empty allowlist denies all entries for its dimension. Omitted `valid_tables` defaults to the
        given `table`.

        Args:
            criteria (Criteria): Criteria to convert.
            table (str): Table to query.
            columns (Sequence[str], optional): Selected columns. Default `['*']` (`'*'` skips column allowlist check).
            columns_mapping (Mapping[str, str | JsonField], optional): Maps criteria field names to SQL column names
            or `JsonField` targets. Use JSON targets for filters and column names for filters or orders.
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
            max_in_values (int, optional): Max values per `IN` / `NOT_IN` list. Default `100`.
            max_operator_allowlist (int, optional): Max size of `valid_operators` when set. Default `len(Operator)`.

        Raises:
            IntegrityError: If criteria nesting exceeds `max_criteria_depth`.
            IntegrityError: If a list exceeds `max_in_values`.
            IntegrityError: If the operator allowlist exceeds `max_operator_allowlist`.
            IntegrityError: If overlap values are invalid.
            IntegrityError: If an order refers to a JSON field.
            InvalidTableError: Table not allowed when `check_table_injection` is enabled.
            InvalidColumnError: If a selected column is not allowed when column checking is enabled.
            InvalidColumnError: If a mapping target is not allowed when column checking is enabled.
            InvalidColumnError: If a criteria field is not allowed when criteria checking is enabled.
            InvalidOperatorError: Operator not allowed when `check_operator_injection` is enabled.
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
        # >>> SELECT * FROM "user" WHERE ("age" >= :parameter_0 AND ("email" LIKE '%' || :parameter_1 || '%' OR "email" LIKE '%' || :parameter_2 || '%'));
        # >>> {'parameter_0': 18, 'parameter_1': '@gmail.com', 'parameter_2': '@yahoo.com'}
        ```
        """  # noqa: E501  # fmt: skip
        columns = columns or ['*']
        columns_mapping = columns_mapping or {}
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
            order_clause = cls._process_orders(criteria=criteria, columns_mapping=columns_mapping)
            query += f' ORDER BY {order_clause}'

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
            IntegrityError: If a reference maps to a JSON field or an overlap filter contains invalid values.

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
                if operator in cls.LIKE_VALUE_OPERATORS:
                    operand = sql_operands[0]
                    if operator in (Operator.CONTAINS, Operator.NOT_CONTAINS):
                        comparison = '>' if operator is Operator.CONTAINS else '='
                        condition = f'INSTR({quoted_filter_field}, {operand}) {comparison} 0'

                    elif operator in (Operator.STARTS_WITH, Operator.NOT_STARTS_WITH):
                        comparison = '=' if operator is Operator.STARTS_WITH else '!='
                        condition = f'INSTR({quoted_filter_field}, {operand}) {comparison} 1'

                    else:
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
    def _process_orders(cls, *, criteria: Criteria, columns_mapping: Mapping[str, str | JsonField]) -> str:
        """
        Render the sort expressions for an SQL `ORDER BY` clause.

        Args:
            criteria (Criteria): Criteria containing the sort orders.
            columns_mapping (Mapping[str, str | JsonField]): Column mappings used to resolve each order field.

        Raises:
            IntegrityError: If an order field maps to a `JsonField`.

        Returns:
            str: Comma-separated sort expressions.
        """
        orders = ''

        for order in criteria.orders:
            order_field = cls._resolve_sql_column(field=order.field, columns_mapping=columns_mapping)
            quoted_order_field = cls._quote_double_quoted_identifier(identifier=order_field)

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
    def _resolve_sql_column(cls, *, field: str, columns_mapping: Mapping[str, str | JsonField]) -> str:
        """
        Resolve an order field to its SQL column name.

        Args:
            field (str): Criteria order field name.
            columns_mapping (Mapping[str, str | JsonField]): SQL columns or JSON targets by field.

        Raises:
            IntegrityError: If the field maps to a `JsonField`.

        Returns:
            str: Mapped SQL column name, or the original field name when no mapping applies.
        """
        column, json_key = cls._resolve_filter_column(field=field, columns_mapping=columns_mapping)
        if json_key is not None:
            raise IntegrityError(message=f'JSON field <<<{field}>>> is only supported in filters.')

        return column

    @staticmethod
    def _resolve_filter_column(
        *,
        field: str,
        columns_mapping: Mapping[str, str | JsonField],
        allow_json_field: bool = True,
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
            IntegrityError: If an order field maps to a `JsonField`.
        """
        for filter in criteria.filters:
            for field in (filter.field, *filter.referenced_fields()):
                column, _ = cls._resolve_filter_column(field=field, columns_mapping=columns_mapping)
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
