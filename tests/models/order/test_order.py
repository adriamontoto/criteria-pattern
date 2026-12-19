from object_mother_pattern import StringMother
from object_mother_pattern.models import BaseMother
from pytest import mark, raises as assert_raises

from criteria_pattern.errors import IntegrityError
from criteria_pattern.models.order import Order, OrderDirection, OrderField
from criteria_pattern.models.testing.mothers import OrderMother
from criteria_pattern.models.testing.mothers.order import OrderDirectionMother, OrderFieldMother


@mark.unit_testing
def test_order_model_happy_path() -> None:
    order_value = OrderMother.create()
    order = Order(field=order_value.field, direction=order_value.direction)

    assert type(order.field) is str
    assert type(order.direction) is str
    assert order.field == order_value.field
    assert order.direction == order_value.direction


@mark.unit_testing
def test_order_model_repr_method_happy_path() -> None:
    order_value: Order = OrderMother.create()
    order = Order(field=order_value.field, direction=order_value.direction)

    assert repr(order) == f'Order(direction={OrderDirection(value=order_value.direction)!r}, field={OrderField(value=order_value.field)!r})'  # noqa: E501  # fmt: skip


@mark.unit_testing
def test_order_model_str_method_happy_path() -> None:
    order_value = OrderMother.create()
    order = Order(field=order_value.field, direction=order_value.direction)

    assert str(order) == f'Order(direction={order_value.direction}, field={order_value.field})'  # noqa: E501  # fmt: skip


@mark.unit_testing
def test_order_model_eq_method_returns_true_if_the_two_orders_are_equal() -> None:
    order_value = OrderMother.create()
    order1 = Order(field=order_value.field, direction=order_value.direction)
    order2 = Order(field=order_value.field, direction=order_value.direction)

    assert order1 == order2


@mark.unit_testing
def test_order_model_eq_method_returns_false_if_the_two_orders_are_not_equal() -> None:
    order1 = OrderMother.create()
    order2 = OrderMother.create()

    assert order1 != order2


@mark.unit_testing
def test_order_model_eq_method_returns_false_if_the_compared_object_is_not_a_order() -> None:
    order = OrderMother.create()
    not_a_order = BaseMother.invalid_type()

    assert order != not_a_order


@mark.unit_testing
def test_order_model_from_primitives_method_happy_path() -> None:
    order_value = OrderMother.create()
    order = Order.from_primitives(
        primitives={
            'field': order_value.field,
            'direction': order_value.direction,
        }
    )

    assert order == order_value


@mark.unit_testing
def test_order_model_to_primitives_method_happy_path() -> None:
    order = OrderMother.create()
    primitives = {
        'field': order.field,
        'direction': order.direction,
    }

    assert order.to_primitives() == primitives


@mark.unit_testing
def test_order_model_field_invalid_type() -> None:
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'Order field <<<.*>>> must be a string. Got <<<.*>>> type.',
    ):
        Order(field=StringMother.invalid_type(), direction=OrderDirectionMother.create().value.value)


@mark.unit_testing
def test_order_model_field_empty_value() -> None:
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'Order field <<<>>> is an empty string. Only non-empty strings are allowed.',
    ):
        Order(field=StringMother.empty(), direction=OrderDirectionMother.create().value.value)


@mark.unit_testing
def test_order_model_field_not_trimmed() -> None:
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'Order field <<<.*>>> contains leading or trailing whitespaces. Only trimmed values are allowed.',
    ):
        Order(field=StringMother.not_trimmed(), direction=OrderDirectionMother.create().value.value)


@mark.unit_testing
def test_order_model_field_non_printable() -> None:
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'Order field <<<.*>>> contains invalid characters. Only printable characters are allowed.',
    ):
        Order(field=StringMother.invalid_value(), direction=OrderDirectionMother.create().value.value)


@mark.unit_testing
def test_order_model_direction_invalid_type() -> None:
    with assert_raises(
        expected_exception=IntegrityError,
        match=r'Order direction <<<.*>>> must be from the enumeration <<<Direction>>>. Got <<<.*>>> type.',
    ):
        Order(field=OrderFieldMother.create().value, direction=StringMother.invalid_type())
