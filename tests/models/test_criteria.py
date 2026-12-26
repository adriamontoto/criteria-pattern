from sys import version_info

from object_mother_pattern import IntegerMother
from object_mother_pattern.models import BaseMother
from pytest import mark, raises as assert_raises

from criteria_pattern import Criteria, Direction, Filter, Operator, Order, PageNumber, PageSize
from criteria_pattern.errors import IntegrityError
from criteria_pattern.models.criteria import AndCriteria, NotCriteria, OrCriteria
from criteria_pattern.models.filters import Filters
from criteria_pattern.models.orders import Orders
from criteria_pattern.models.testing.mothers import CriteriaMother

if version_info >= (3, 12):
    from typing import override  # pragma: no cover
else:
    from typing_extensions import override  # pragma: no cover


@mark.unit_testing
def test_criteria_model_happy_path() -> None:
    criteria_value = CriteriaMother.create()
    criteria = Criteria(
        filters=criteria_value.filters,
        orders=criteria_value.orders,
        page_size=criteria_value.page_size,
        page_number=criteria_value.page_number,
    )

    assert type(criteria.filters) is list
    for filter in criteria.filters:
        assert type(filter) is Filter

    assert type(criteria.orders) is list
    for order in criteria.orders:
        assert type(order) is Order

    assert type(criteria.page_size) is int
    assert type(criteria.page_number) is int

    assert criteria.filters == criteria_value.filters
    assert criteria.orders == criteria_value.orders
    assert criteria.page_size == criteria_value.page_size
    assert criteria.page_number == criteria_value.page_number


@mark.unit_testing
def test_criteria_model_repr_method_happy_path() -> None:
    criteria_value = CriteriaMother.create()
    criteria = Criteria(
        filters=criteria_value.filters,
        orders=criteria_value.orders,
        page_size=criteria_value.page_size,
        page_number=criteria_value.page_number,
    )

    assert repr(criteria) == f'Criteria(filters={Filters(value=criteria_value.filters)!r}, orders={Orders(value=criteria_value.orders)!r}, page_number={PageNumber(value=criteria_value.page_number)!r}, page_size={PageSize(value=criteria_value.page_size)!r})'  # type: ignore[ty:invalid-argument-type]  # noqa: E501  # fmt: skip


@mark.unit_testing
def test_criteria_model_str_method_happy_path() -> None:
    filter = Filter(field='name', operator=Operator.EQUAL, value='John')
    order = Order(field='name', direction=Direction.ASC)
    criteria = Criteria(
        filters=[filter],
        orders=[order],
        page_size=10,
        page_number=1,
    )
    expected = "Criteria(filters=['Filter(field=name, ignore_case=False, operator=EQUAL, value=John)'], orders=['Order(direction=ASC, field=name)'], page_number=1, page_size=10)"  # noqa: E501

    assert str(criteria) == expected


@mark.unit_testing
def test_criteria_model_to_primitives_method_includes_filter_ignore_case() -> None:
    criteria = CriteriaMother.with_filters(
        filters=[Filter(field='name', operator=Operator.EQUAL, value='John', ignore_case=True)],
    )
    expected = [{'field': 'name', 'operator': Operator.EQUAL, 'value': 'John', 'ignore_case': True}]

    assert criteria.to_primitives()['filters'] == expected


@mark.unit_testing
def test_criteria_model_eq_method_returns_true_if_the_two_criteria_are_equal() -> None:
    criteria_value = CriteriaMother.create()
    criteria1 = Criteria(filters=criteria_value.filters, orders=criteria_value.orders)
    criteria2 = Criteria(filters=criteria_value.filters, orders=criteria_value.orders)

    assert criteria1 == criteria2


@mark.unit_testing
def test_criteria_model_eq_method_returns_false_if_the_two_criteria_are_not_equal() -> None:
    criteria1 = CriteriaMother.create()
    criteria2 = CriteriaMother.create()

    assert criteria1 != criteria2


@mark.unit_testing
def test_criteria_model_eq_method_returns_false_if_the_compared_object_is_not_a_criteria() -> None:
    criteria = CriteriaMother.create()
    not_a_criteria = BaseMother.invalid_type()

    assert criteria != not_a_criteria


@mark.unit_testing
def test_criteria_model_filters_method_returns_filters() -> None:
    criteria = CriteriaMother.with_filters()

    assert criteria.filters == criteria.filters


@mark.unit_testing
def test_criteria_model_orders_method_returns_orders() -> None:
    criteria = CriteriaMother.with_orders()

    assert criteria.orders == criteria.orders


@mark.unit_testing
def test_criteria_model_has_filters_method_returns_true_if_criteria_has_filters() -> None:
    criteria = CriteriaMother.with_filters()

    assert criteria.has_filters()


@mark.unit_testing
def test_criteria_model_has_filters_method_returns_false_if_criteria_does_not_have_filters() -> None:
    criteria = CriteriaMother.empty()

    assert not criteria.has_filters()


@mark.unit_testing
def test_criteria_model_has_orders_method_returns_true_if_criteria_has_orders() -> None:
    criteria = CriteriaMother.with_orders()

    assert criteria.has_orders()


@mark.unit_testing
def test_criteria_model_has_orders_method_returns_false_if_criteria_does_not_have_orders() -> None:
    criteria = CriteriaMother.empty()

    assert not criteria.has_orders()


@mark.unit_testing
def test_and_criteria_model_repr_method() -> None:
    criteria1 = CriteriaMother.create()
    criteria2 = CriteriaMother.create()

    combined_criteria = criteria1 & criteria2

    assert repr(combined_criteria) == f'AndCriteria(left={criteria1!r}, right={criteria2!r})'


@mark.unit_testing
def test_and_criteria_model_str_method() -> None:
    criteria1 = CriteriaMother.create()
    criteria2 = CriteriaMother.create()

    combined_criteria = criteria1 & criteria2

    assert str(combined_criteria) == f'AndCriteria(left={criteria1!s}, right={criteria2!s})'


@mark.unit_testing
def test_and_criteria_model_right_method_returns_criteria() -> None:
    criteria1 = CriteriaMother.create()
    criteria2 = CriteriaMother.create()

    combined_criteria = criteria1 & criteria2

    assert type(combined_criteria.right) is Criteria


@mark.unit_testing
def test_and_criteria_model_left_method_returns_criteria() -> None:
    criteria1 = CriteriaMother.create()
    criteria2 = CriteriaMother.create()

    combined_criteria = criteria1 & criteria2

    assert type(combined_criteria.left) is Criteria


@mark.unit_testing
def test_criteria_model_and_operator_returns_new_criteria_with_combined_filters_and_orders() -> None:
    criteria1 = CriteriaMother.create()
    criteria2 = CriteriaMother.create()

    combined_criteria = criteria1 & criteria2

    assert type(combined_criteria) is AndCriteria
    assert combined_criteria.filters == criteria1.filters + criteria2.filters
    assert combined_criteria.orders == criteria1.orders + criteria2.orders


@mark.unit_testing
def test_criteria_model_and_method_returns_new_criteria_with_combined_filters_and_orders() -> None:
    criteria1 = CriteriaMother.create()
    criteria2 = CriteriaMother.create()

    combined_criteria = criteria1.and_(criteria=criteria2)

    assert type(combined_criteria) is AndCriteria
    assert combined_criteria.filters == criteria1.filters + criteria2.filters
    assert combined_criteria.orders == criteria1.orders + criteria2.orders


@mark.unit_testing
def test_or_criteria_model_repr_method() -> None:
    criteria1 = CriteriaMother.create()
    criteria2 = CriteriaMother.create()

    combined_criteria = criteria1 | criteria2

    assert repr(combined_criteria) == f'OrCriteria(left={criteria1!r}, right={criteria2!r})'


@mark.unit_testing
def test_or_criteria_model_str_method() -> None:
    criteria1 = CriteriaMother.create()
    criteria2 = CriteriaMother.create()

    combined_criteria = criteria1 | criteria2

    assert str(combined_criteria) == f'OrCriteria(left={criteria1!s}, right={criteria2!s})'


@mark.unit_testing
def test_or_criteria_model_right_method_returns_criteria() -> None:
    criteria1 = CriteriaMother.create()
    criteria2 = CriteriaMother.create()

    combined_criteria = criteria1 | criteria2

    assert type(combined_criteria.right) is Criteria


@mark.unit_testing
def test_or_criteria_model_left_method_returns_criteria() -> None:
    criteria1 = CriteriaMother.create()
    criteria2 = CriteriaMother.create()

    combined_criteria = criteria1 | criteria2

    assert type(combined_criteria.left) is Criteria


@mark.unit_testing
def test_criteria_model_or_operator_returns_new_criteria_with_combined_filters_and_orders() -> None:
    criteria1 = CriteriaMother.create()
    criteria2 = CriteriaMother.create()

    combined_criteria = criteria1 | criteria2

    assert type(combined_criteria) is OrCriteria
    assert combined_criteria.filters == criteria1.filters + criteria2.filters
    assert combined_criteria.orders == criteria1.orders + criteria2.orders


@mark.unit_testing
def test_criteria_model_or_method_returns_new_criteria_with_combined_filters_and_orders() -> None:
    criteria1 = CriteriaMother.create()
    criteria2 = CriteriaMother.create()

    combined_criteria = criteria1.or_(criteria=criteria2)

    assert type(combined_criteria) is OrCriteria
    assert combined_criteria.filters == criteria1.filters + criteria2.filters
    assert combined_criteria.orders == criteria1.orders + criteria2.orders


@mark.unit_testing
def test_not_criteria_model_repr_method() -> None:
    criteria = CriteriaMother.create()
    negated_criteria = ~criteria

    assert repr(negated_criteria) == f'NotCriteria(criteria={criteria!r})'


@mark.unit_testing
def test_not_criteria_model_str_method() -> None:
    criteria = CriteriaMother.create()
    negated_criteria = ~criteria

    assert str(negated_criteria) == f'NotCriteria(criteria={criteria!s})'


@mark.unit_testing
def test_not_criteria_model_criteria_method_returns_criteria() -> None:
    criteria = CriteriaMother.create()

    negated_criteria = ~criteria

    assert type(negated_criteria.criteria) is Criteria


@mark.unit_testing
def test_criteria_model_not_operator_returns_new_criteria_with_negated_filters_and_orders() -> None:
    criteria = CriteriaMother.create()

    negated_criteria = ~criteria

    assert type(negated_criteria) is NotCriteria
    assert negated_criteria.filters == criteria.filters
    assert negated_criteria.orders == criteria.orders


@mark.unit_testing
def test_criteria_model_not_method_returns_new_criteria_with_negated_filters_and_orders() -> None:
    criteria = CriteriaMother.create()

    negated_criteria = criteria.not_()

    assert type(negated_criteria) is NotCriteria
    assert negated_criteria.filters == criteria.filters
    assert negated_criteria.orders == criteria.orders


@mark.unit_testing
def test_criteria_model_with_pagination() -> None:
    page_size = IntegerMother.positive()
    page_number = IntegerMother.positive()

    criteria = CriteriaMother.create(page_size=page_size, page_number=page_number)

    assert criteria.page_size == page_size
    assert criteria.page_number == page_number
    assert criteria.has_pagination()


@mark.unit_testing
def test_criteria_model_without_pagination() -> None:
    criteria = CriteriaMother.without_pagination()

    assert criteria.page_size is None
    assert criteria.page_number is None
    assert not criteria.has_pagination()


@mark.unit_testing
def test_criteria_model_pagination_validation_page_number_without_page_size() -> None:
    page_number = IntegerMother.positive()

    with assert_raises(
        expected_exception=IntegrityError,
        match=f'Criteria page_number <<<{page_number}>>> cannot be provided without page_size.',
    ):
        Criteria(page_number=page_number)


@mark.unit_testing
def test_criteria_model_pagination_with_page_size_only() -> None:
    page_size = IntegerMother.positive()
    criteria = Criteria(page_size=page_size)

    assert criteria.page_size == page_size
    assert criteria.page_number is None
    assert criteria.has_page_size()
    assert not criteria.has_pagination()


@mark.unit_testing
def test_criteria_model_pagination_invalid_page_size_type() -> None:
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'Criteria page_size <<<.*>>> must be an integer. Got <<<.*>>> type.',
    ):
        Criteria(page_size=IntegerMother.invalid_type(), page_number=IntegerMother.positive())


@mark.unit_testing
def test_criteria_model_pagination_invalid_page_size() -> None:
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'Criteria page_size <<<0>>> must be a positive integer.',
    ):
        Criteria(page_size=0, page_number=IntegerMother.positive())


@mark.unit_testing
def test_criteria_model_pagination_invalid_page_size_random() -> None:
    page_size = IntegerMother.negative_or_zero()

    with assert_raises(
        expected_exception=IntegrityError,
        match=rf'Criteria page_size <<<{page_size}>>> must be a positive integer.',
    ):
        Criteria(page_size=page_size, page_number=IntegerMother.positive())


@mark.unit_testing
def test_criteria_model_pagination_invalid_page_number_type() -> None:
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'Criteria page_number <<<.*>>> must be an integer. Got <<<.*>>> type.',
    ):
        Criteria(page_size=IntegerMother.positive(), page_number=IntegerMother.invalid_type())


@mark.unit_testing
def test_criteria_model_pagination_invalid_page_number() -> None:
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'Criteria page_number <<<0>>> must be a positive integer.',
    ):
        Criteria(page_size=IntegerMother.positive(), page_number=0)


@mark.unit_testing
def test_criteria_model_pagination_invalid_page_number_random() -> None:
    page_number = IntegerMother.negative_or_zero()

    with assert_raises(
        expected_exception=IntegrityError,
        match=rf'Criteria page_number <<<{page_number}>>> must be a positive integer.',
    ):
        Criteria(page_size=IntegerMother.positive(), page_number=page_number)


@mark.unit_testing
def test_and_criteria_pagination_from_left() -> None:
    page_size = IntegerMother.positive()
    page_number = IntegerMother.positive()

    left_criteria = CriteriaMother.create(page_size=page_size, page_number=page_number)
    right_criteria = CriteriaMother.create()

    combined_criteria = left_criteria & right_criteria

    assert combined_criteria.page_size == page_size
    assert combined_criteria.page_number == page_number
    assert combined_criteria.has_pagination()


@mark.unit_testing
def test_or_criteria_pagination_from_left() -> None:
    page_size = IntegerMother.positive()
    page_number = IntegerMother.positive()

    left_criteria = CriteriaMother.create(page_size=page_size, page_number=page_number)
    right_criteria = CriteriaMother.create(page_number=33, page_size=99)

    combined_criteria = left_criteria | right_criteria

    assert combined_criteria.page_size == page_size
    assert combined_criteria.page_number == page_number
    assert combined_criteria.has_pagination()


@mark.unit_testing
def test_not_criteria_pagination_from_wrapped() -> None:
    page_size = IntegerMother.positive()
    page_number = IntegerMother.positive()

    criteria = CriteriaMother.create(page_size=page_size, page_number=page_number)
    negated_criteria = ~criteria

    assert negated_criteria.page_size == page_size
    assert negated_criteria.page_number == page_number
    assert negated_criteria.has_pagination()


@mark.unit_testing
def test_and_criteria_deep_chain_reads_left_page_size_once() -> None:
    class CountingCriteria(Criteria):
        reads = 0

        @property
        @override
        def page_size(self) -> int | None:
            CountingCriteria.reads += 1
            return super().page_size

    combined_criteria: Criteria = CountingCriteria(page_size=10, page_number=2)
    for _ in range(10):
        combined_criteria = combined_criteria & Criteria()

    assert combined_criteria.page_size == 10
    assert CountingCriteria.reads == 1


@mark.unit_testing
def test_and_criteria_deep_chain_reads_left_page_number_once() -> None:
    class CountingCriteria(Criteria):
        reads = 0

        @property
        @override
        def page_number(self) -> int | None:
            CountingCriteria.reads += 1
            return super().page_number

    combined_criteria: Criteria = CountingCriteria(page_size=10, page_number=2)
    for _ in range(10):
        combined_criteria = combined_criteria & Criteria()

    assert combined_criteria.page_number == 2
    assert CountingCriteria.reads == 1


@mark.unit_testing
def test_criteria_model_clean_orders_clears_orders_and_preserves_other_criteria() -> None:
    filter = Filter(field='status', operator=Operator.EQUAL, value='active')
    order = Order(field='name', direction=Direction.ASC)
    criteria = Criteria(filters=[filter], orders=[order], page_size=10, page_number=2)

    assert criteria.clean_orders() is criteria
    assert criteria.orders == []
    assert not criteria.has_orders()
    assert criteria.filters == [filter]
    assert criteria.page_size == 10
    assert criteria.page_number == 2
    assert criteria.clean_orders() is criteria


@mark.unit_testing
def test_composed_criteria_clean_orders_propagates_to_nested_children() -> None:
    filter = Filter(field='status', operator=Operator.EQUAL, value='active')
    left = Criteria(
        filters=[filter], orders=[Order(field='name', direction=Direction.ASC)], page_size=10, page_number=2
    )
    middle = Criteria(orders=[Order(field='age', direction=Direction.DESC)])
    right = Criteria(orders=[Order(field='id', direction=Direction.ASC)])
    disjunction = middle | right
    negated = ~disjunction
    combined = left & negated

    assert combined.clean_orders() is combined
    assert all(not criterion.has_orders() for criterion in (left, middle, right, disjunction, negated, combined))
    assert left.filters == [filter]
    assert left.page_size == 10
    assert left.page_number == 2
    assert disjunction.clean_orders() is disjunction
    assert negated.clean_orders() is negated


@mark.unit_testing
def test_criteria_model_clean_pagination_clears_page_size_and_number() -> None:
    page_size = IntegerMother.positive()
    page_number = IntegerMother.positive()

    criteria = CriteriaMother.create(page_size=page_size, page_number=page_number)
    assert criteria.has_pagination()

    criteria.clean_pagination()

    assert criteria.page_size is None
    assert criteria.page_number is None
    assert not criteria.has_page_size()
    assert not criteria.has_pagination()


@mark.unit_testing
def test_and_criteria_clean_pagination_propagates_to_children() -> None:
    page_size = IntegerMother.positive()
    page_number = IntegerMother.positive()

    left_criteria = CriteriaMother.create(page_size=page_size, page_number=page_number)
    right_criteria = CriteriaMother.create()
    combined = left_criteria & right_criteria

    assert combined.has_pagination()
    assert type(combined) is AndCriteria

    combined.clean_pagination()

    assert combined.page_size is None
    assert combined.page_number is None
    assert not combined.has_pagination()
    assert left_criteria.page_size is None and left_criteria.page_number is None
    assert right_criteria.page_size is None and right_criteria.page_number is None


@mark.unit_testing
def test_or_criteria_clean_pagination_propagates_to_children() -> None:
    page_size = IntegerMother.positive()
    page_number = IntegerMother.positive()

    left_criteria = CriteriaMother.create(page_size=page_size, page_number=page_number)
    right_criteria = CriteriaMother.create()
    combined = left_criteria | right_criteria

    assert combined.has_pagination()
    assert type(combined) is OrCriteria

    combined.clean_pagination()

    assert combined.page_size is None
    assert combined.page_number is None
    assert not combined.has_pagination()
    assert left_criteria.page_size is None and left_criteria.page_number is None
    assert right_criteria.page_size is None and right_criteria.page_number is None


@mark.unit_testing
def test_not_criteria_clean_pagination_propagates_to_wrapped() -> None:
    page_size = IntegerMother.positive()
    page_number = IntegerMother.positive()

    base = CriteriaMother.create(page_size=page_size, page_number=page_number)
    negated = ~base

    assert negated.has_pagination()
    assert type(negated) is NotCriteria

    negated.clean_pagination()

    assert negated.page_size is None
    assert negated.page_number is None
    assert not negated.has_pagination()
    assert base.page_size is None and base.page_number is None
