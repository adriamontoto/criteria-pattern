"""
MySQL SQL converter for Criteria objects.
"""

from collections.abc import Iterable, Mapping, Sequence
from json import dumps
from typing import Any, assert_never, cast

from criteria_pattern import Criteria, Direction, FieldReference, JsonField, Operator
from criteria_pattern.errors import IntegrityError
from criteria_pattern.models.criteria import AndCriteria, NotCriteria, OrCriteria

from ._base_sql_converter import BaseSqlConverter
from .filter_field_rule import FilterFieldRule


class CriteriaToMysqlConverter(BaseSqlConverter):
    """
    Convert `Criteria` objects into MySQL `SELECT` statements.

    The converter preserves `AND`, `OR`, and `NOT` criteria composition and returns positional parameters for MySQL
    drivers that use `%s` placeholders. Allowlist checks are enabled by default through the `check_*_injection` flags.

    Example:
    ```python
    from criteria_pattern import Criteria, Filter, Operator
    from criteria_pattern.converters import CriteriaToMysqlConverter

    is_adult = Criteria(filters=[Filter(field='age', operator=Operator.GREATER_OR_EQUAL, value=18)])
    email_is_gmail = Criteria(filters=[Filter(field='email', operator=Operator.ENDS_WITH, value='@gmail.com')])
    email_is_yahoo = Criteria(filters=[Filter(field='email', operator=Operator.ENDS_WITH, value='@yahoo.com')])

    query, parameters = CriteriaToMysqlConverter.convert(
        criteria=is_adult & (email_is_gmail | email_is_yahoo),
        table='user',
        valid_columns=['age', 'email'],
        valid_operators=[Operator.GREATER_OR_EQUAL, Operator.ENDS_WITH],
    )
    print(query)
    print(parameters)
    # >>> SELECT * FROM `user` WHERE (`age` >= %s AND (`email` LIKE CONCAT(CHAR(37 USING ascii), %s) ESCAPE '!' OR `email` LIKE CONCAT(CHAR(37 USING ascii), %s) ESCAPE '!'));
    # >>> [18, '@gmail.com', '@yahoo.com']
    ```
    """  # noqa: E501  # fmt: skip

    SQL_LIKE_ESCAPE_CLAUSE = " ESCAPE '!'"
    SQL_LIKE_WILDCARD = 'CHAR(37 USING ascii)'
    DEFAULT_MAX_CRITERIA_COMPOSITION_DEPTH = 32
    DEFAULT_MAX_IN_VALUES = 100
    DEFAULT_MAX_PAGE_SIZE = 1000
    DEFAULT_MAX_PAGE_NUMBER = 10000
    DEFAULT_MAX_OPERATOR_ALLOWLIST = len(Operator)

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
    ) -> tuple[str, list[Any]]:
        """
        Convert criteria into a MySQL query and positional parameters.

        The query binds comparison values and JSON keys or paths as parameters. Validation is enabled by default.
        An omitted or empty allowlist denies all entries for its dimension. Omitted `valid_tables` defaults to the
        given `table`.

        Args:
            criteria (Criteria): Criteria to convert.
            table (str): Table to query.
            columns (Sequence[str], optional): Selected columns. Default `['*']` (`'*'` skips column allowlist check).
            columns_mapping (Mapping[str, str | JsonField], optional): Maps criteria field names to SQL column
                names or `JsonField` targets. JSON targets and column names can be used for filters or orders.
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
            tuple[str, list[Any]]: MySQL query string and positional query parameters.

        Example:
        ```python
        from criteria_pattern import Criteria, Filter, Operator
        from criteria_pattern.converters import CriteriaToMysqlConverter

        is_adult = Criteria(filters=[Filter(field='age', operator=Operator.GREATER_OR_EQUAL, value=18)])
        email_is_gmail = Criteria(filters=[Filter(field='email', operator=Operator.ENDS_WITH, value='@gmail.com')])
        email_is_yahoo = Criteria(filters=[Filter(field='email', operator=Operator.ENDS_WITH, value='@yahoo.com')])

        query, parameters = CriteriaToMysqlConverter.convert(
            criteria=is_adult & (email_is_gmail | email_is_yahoo),
            table='user',
            valid_columns=['age', 'email'],
            valid_operators=[Operator.GREATER_OR_EQUAL, Operator.ENDS_WITH],
        )
        print(query)
        print(parameters)
        # >>> SELECT * FROM `user` WHERE (`age` >= %s AND (`email` LIKE CONCAT(CHAR(37 USING ascii), %s) ESCAPE '!' OR `email` LIKE CONCAT(CHAR(37 USING ascii), %s) ESCAPE '!'));
        # >>> [18, '@gmail.com', '@yahoo.com']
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
            '*' if column == '*' else cls._quote_backtick_identifier(identifier=column) for column in columns
        ]
        quoted_table = cls._quote_backtick_qualified_name(name=table)
        query = f'SELECT {", ".join(quoted_columns)} FROM {quoted_table}'  # noqa: S608  # nosec
        parameters: list[Any] = []
        parameters_counter = 0

        if criteria.has_filters():
            where_clause, parameters = cls._process_filters(
                criteria=criteria,
                columns_mapping=columns_mapping,
                quoted_table=quoted_table,
            )
            query += f' WHERE {where_clause}'
            parameters_counter = len(parameters)

        if criteria.has_orders():
            order_clause = cls._process_orders(
                criteria=criteria,
                columns_mapping=columns_mapping,
                parameters=parameters,
            )
            query += f' ORDER BY {order_clause}'

        if criteria.has_page_size():
            parameters.append(criteria.page_size)
            query += ' LIMIT %s'
            parameters_counter += 1

        if criteria.has_pagination():
            offset_value = criteria.page_size * (criteria.page_number - 1)  # type: ignore[ty:unsupported-operator]
            parameters.append(offset_value)
            query += ' OFFSET %s'
            parameters_counter += 1

        return f'{query};', parameters

    @classmethod
    def _process_filters(
        cls,
        *,
        criteria: Criteria,
        columns_mapping: Mapping[str, str | JsonField],
        quoted_table: str,
    ) -> tuple[str, list[Any]]:
        """
        Render the filter predicate for an SQL `WHERE` clause.

        Args:
            criteria (Criteria): Criteria tree containing the filters.
            columns_mapping (Mapping[str, str | JsonField]): SQL columns or JSON targets by field.
            quoted_table (str): Quoted table name for references from correlated subqueries.

        Raises:
            IntegrityError: If a reference or an overlap filter maps to a JSON field.
            IntegrityError: If an overlap filter contains invalid values.

        Returns:
            tuple[str, list[Any]]: SQL predicate and positional bindings for filter values and JSON paths.
        """
        return cls._process_filters_recursive(
            criteria=criteria, columns_mapping=columns_mapping, quoted_table=quoted_table
        )

    @classmethod
    def _process_filters_recursive(  # noqa: C901
        cls,
        *,
        criteria: Criteria,
        columns_mapping: Mapping[str, str | JsonField],
        quoted_table: str,
        parameters: list[Any] | None = None,
    ) -> tuple[str, list[Any]]:
        """
        Render a criterion and its nested filter predicates.

        Args:
            criteria (Criteria): Criteria subtree containing the filters.
            columns_mapping (Mapping[str, str | JsonField]): SQL columns or JSON targets by field.
            quoted_table (str): Quoted table name for references from correlated subqueries.
            parameters (list[Any], optional): Existing list to append bindings to. Defaults to a new list.

        Raises:
            IntegrityError: If an overlap filter targets a JSON field.
            IntegrityError: If an overlap filter contains invalid comparison values.

        Returns:
            tuple[str, list[Any]]: SQL predicate and positional bindings for filter values and JSON paths.
        """
        if parameters is None:
            parameters = []

        filters = ''

        if isinstance(criteria, AndCriteria):
            left_parameters: list[Any] = []
            left_conditions, left_parameters = cls._process_filters_recursive(
                criteria=criteria.left,
                columns_mapping=columns_mapping,
                quoted_table=quoted_table,
                parameters=left_parameters,
            )

            right_parameters: list[Any] = []
            right_conditions, right_parameters = cls._process_filters_recursive(
                criteria=criteria.right,
                columns_mapping=columns_mapping,
                quoted_table=quoted_table,
                parameters=right_parameters,
            )

            parameters.extend(left_parameters)
            parameters.extend(right_parameters)

            if left_conditions and right_conditions:
                filters += f'({left_conditions} AND {right_conditions})'

            elif left_conditions:
                filters += left_conditions

            elif right_conditions:
                filters += right_conditions

            return filters, parameters

        if isinstance(criteria, OrCriteria):
            left_parameters = []
            left_conditions, left_parameters = cls._process_filters_recursive(
                criteria=criteria.left,
                columns_mapping=columns_mapping,
                quoted_table=quoted_table,
                parameters=left_parameters,
            )

            right_parameters = []
            right_conditions, right_parameters = cls._process_filters_recursive(
                criteria=criteria.right,
                columns_mapping=columns_mapping,
                quoted_table=quoted_table,
                parameters=right_parameters,
            )

            parameters.extend(left_parameters)
            parameters.extend(right_parameters)

            if left_conditions and right_conditions:
                filters += f'({left_conditions} OR {right_conditions})'

            elif left_conditions:
                filters += left_conditions

            elif right_conditions:
                filters += right_conditions

            return filters, parameters

        if isinstance(criteria, NotCriteria):
            not_parameters: list[Any] = []
            not_conditions, not_parameters = cls._process_filters_recursive(
                criteria=criteria.criteria,
                columns_mapping=columns_mapping,
                quoted_table=quoted_table,
                parameters=not_parameters,
            )

            parameters.extend(not_parameters)

            if not_conditions:
                filters += f'NOT ({not_conditions})'

            return filters, parameters

        filter_conditions = []
        lowercase_text = 'CAST(LOWER(CONVERT({} USING utf8mb4) COLLATE utf8mb4_bin) AS BINARY)'
        for filter in criteria.filters:
            operator = Operator(value=filter.operator)
            filter_field, json_key = cls._resolve_filter_column(
                field=filter.field,
                columns_mapping=columns_mapping,
                allow_json_field=not filter.referenced_fields(),
            )
            quoted_filter_field = cls._quote_backtick_identifier(identifier=filter_field)
            if json_key is not None:
                if filter.ignore_case and operator.is_overlap():
                    raise IntegrityError(message='Array overlap with ignore_case requires an ordinary SQL column.')

                if operator.is_overlap():
                    raise IntegrityError(message='Array overlap requires an ordinary SQL column.')

                json_path = f'$.{dumps(json_key, ensure_ascii=False)}'
                parameters.extend((json_path, json_path))
                quoted_filter_field = f"CASE WHEN JSON_TYPE(JSON_EXTRACT({quoted_filter_field}, %s)) = 'STRING' THEN JSON_UNQUOTE(JSON_EXTRACT({quoted_filter_field}, %s)) END"  # noqa: E501

            value = filter.value
            sql_operands = cls._render_filter_operands(
                operator=operator,
                value=value,
                columns_mapping=columns_mapping,
                parameters=parameters,
            )

            wildcard = cls.SQL_LIKE_WILDCARD
            escape_clause = cls.SQL_LIKE_ESCAPE_CLAUSE
            if filter.ignore_case and not operator.is_overlap():
                quoted_filter_field = lowercase_text.format(quoted_filter_field)
                sql_operands = [lowercase_text.format(operand) for operand in sql_operands]

            if operator in cls.LIKE_VALUE_OPERATORS and isinstance(value, FieldReference):
                escaped_wildcard = f"CONCAT('!', {wildcard})"
                escaped_pattern = f"REPLACE({sql_operands[0]}, '!', '!!')"
                escaped_pattern = f'REPLACE({escaped_pattern}, {wildcard}, {escaped_wildcard})'
                sql_operands[0] = f"REPLACE({escaped_pattern}, '_', '!_')"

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
                        f'{quoted_filter_field} LIKE CONCAT({wildcard}, {sql_operands[0]}, {wildcard}){escape_clause}'
                    )

                case Operator.NOT_CONTAINS:
                    filter_conditions.append(
                        f'{quoted_filter_field} NOT LIKE CONCAT({wildcard}, {sql_operands[0]}, {wildcard}){escape_clause}'  # noqa: E501
                    )

                case Operator.STARTS_WITH:
                    filter_conditions.append(
                        f'{quoted_filter_field} LIKE CONCAT({sql_operands[0]}, {wildcard}){escape_clause}'
                    )

                case Operator.NOT_STARTS_WITH:
                    filter_conditions.append(
                        f'{quoted_filter_field} NOT LIKE CONCAT({sql_operands[0]}, {wildcard}){escape_clause}'
                    )

                case Operator.ENDS_WITH:
                    filter_conditions.append(
                        f'{quoted_filter_field} LIKE CONCAT({wildcard}, {sql_operands[0]}){escape_clause}'
                    )

                case Operator.NOT_ENDS_WITH:
                    filter_conditions.append(
                        f'{quoted_filter_field} NOT LIKE CONCAT({wildcard}, {sql_operands[0]}){escape_clause}'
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
                    overlap = f'JSON_OVERLAPS({quoted_filter_field}, {sql_operands[0]})'
                    if filter.ignore_case:
                        array_column = f'{quoted_table}.{quoted_filter_field}'
                        element = f"JSON_EXTRACT({array_column}, CONCAT('$[', stored_item.element_index - 1, ']'))"
                        stored = lowercase_text.format(f'JSON_UNQUOTE({element})')
                        requested = lowercase_text.format('JSON_UNQUOTE(requested_item.value)')
                        overlap = f"(CASE WHEN JSON_TYPE({array_column}) = 'ARRAY' THEN EXISTS (SELECT 1 FROM JSON_TABLE({array_column}, '$[*]' COLUMNS (element_index FOR ORDINALITY)) AS stored_item JOIN JSON_TABLE({sql_operands[0]}, '$[*]' COLUMNS (value JSON PATH '$')) AS requested_item ON JSON_TYPE({element}) = 'STRING' AND {stored} = {requested}) END)"  # noqa: E501, S608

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
        columns_mapping: Mapping[str, str | JsonField],
        parameters: list[Any],
    ) -> list[str]:
        """
        Resolve field references and bind literal operands in their original order.

        Args:
            operator (Operator): Operator that determines the shape of the filter value.
            value (object): Filter comparison value.
            columns_mapping (Mapping[str, str | JsonField]): SQL columns or JSON targets by field.
            parameters (list[Any]): Bindings to update with each literal operand.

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
                sql_operands.append(cls._quote_backtick_identifier(identifier=column))
                continue

            if operator in cls.LIKE_VALUE_OPERATORS:
                operand = cls._escape_like_pattern_value(value=operand)

            elif operator.is_overlap():
                operand = dumps(cls._validate_overlap_values(value=operand), allow_nan=False)

            parameters.append(operand)
            sql_operands.append('%s')

        return sql_operands

    @classmethod
    def _process_orders(
        cls,
        *,
        criteria: Criteria,
        columns_mapping: Mapping[str, str | JsonField],
        parameters: list[Any],
    ) -> str:
        """
        Render the sort expressions for an SQL `ORDER BY` clause.

        Args:
            criteria (Criteria): Criteria containing the sort orders.
            columns_mapping (Mapping[str, str | JsonField]): Column mappings used to resolve each order field.
            parameters (list[Any]): Bindings to update with JSON paths.

        Returns:
            str: Comma-separated sort expressions.
        """
        orders = ''

        for order in criteria.orders:
            order_field, json_key = cls._resolve_filter_column(field=order.field, columns_mapping=columns_mapping)
            quoted_order_field = cls._quote_backtick_identifier(identifier=order_field)
            if json_key is not None:
                json_path = f'$.{dumps(json_key, ensure_ascii=False)}'
                parameters.extend((json_path, json_path))
                quoted_order_field = f"CASE WHEN JSON_TYPE(JSON_EXTRACT({quoted_order_field}, %s)) = 'STRING' THEN JSON_UNQUOTE(JSON_EXTRACT({quoted_order_field}, %s)) END"  # noqa: E501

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
    def _escape_backtick_identifier(cls, *, identifier: str) -> str:
        """
        Escape a MySQL/MariaDB backtick-quoted identifier body.

        Args:
            identifier (str): Unquoted identifier text.

        Returns:
            str: Escaped identifier body without surrounding backticks.
        """
        return identifier.replace('`', '``')

    @classmethod
    def _quote_backtick_identifier(cls, *, identifier: str) -> str:
        """
        Quote a MySQL/MariaDB identifier.

        Args:
            identifier (str): Identifier to quote.

        Returns:
            str: Quoted identifier.
        """
        return f'`{cls._escape_backtick_identifier(identifier=identifier)}`'

    @classmethod
    def _quote_backtick_qualified_name(cls, *, name: str) -> str:
        """
        Quote a schema-qualified MySQL/MariaDB name.

        Args:
            name (str): Qualified or unqualified table name.

        Returns:
            str: Quoted qualified name.
        """
        return '.'.join(cls._quote_backtick_identifier(identifier=part) for part in name.split('.'))

    @classmethod
    def _escape_like_pattern_value(cls, *, value: object, escape: str = '!') -> object:
        """
        Escape SQL LIKE wildcard characters in a bound parameter value.

        Args:
            value (object): Filter value to escape.
            escape (str, optional): Character declared in the SQL ESCAPE clause.

        Returns:
            object: Escaped string values, or the original value for non-strings.
        """
        if not isinstance(value, str):
            return value

        return value.replace(escape, escape * 2).replace('%', f'{escape}%').replace('_', f'{escape}_')
