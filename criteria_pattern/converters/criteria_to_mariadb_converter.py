"""
MariaDB SQL converter for Criteria objects.
"""

from .criteria_to_mysql_converter import CriteriaToMysqlConverter


class CriteriaToMariadbConverter(CriteriaToMysqlConverter):
    """
    Convert `Criteria` objects into MariaDB `SELECT` statements.

    Inherit SQL rendering, validation, and positional parameter binding from the MySQL converter. See
    `CriteriaToMysqlConverter.convert` for the arguments, return value, and exceptions.

    Example:
    ```python
    from criteria_pattern import Criteria, Filter, Operator
    from criteria_pattern.converters import CriteriaToMariadbConverter

    is_adult = Criteria(filters=[Filter(field='age', operator=Operator.GREATER_OR_EQUAL, value=18)])
    email_is_gmail = Criteria(filters=[Filter(field='email', operator=Operator.ENDS_WITH, value='@gmail.com')])
    email_is_yahoo = Criteria(filters=[Filter(field='email', operator=Operator.ENDS_WITH, value='@yahoo.com')])

    query, parameters = CriteriaToMariadbConverter.convert(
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
