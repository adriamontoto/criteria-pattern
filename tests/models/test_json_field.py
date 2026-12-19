from object_mother_pattern import StringMother
from pytest import mark, raises as assert_raises

from criteria_pattern import JsonField


@mark.unit_testing
def test_json_field_stores_column_and_key_as_strings() -> None:
    column = StringMother.create()
    key = StringMother.create()
    field = JsonField(column=column, key=key)

    assert type(field.column) is str
    assert type(field.key) is str
    assert field.column == column
    assert field.key == key


@mark.unit_testing
def test_json_field_repr_includes_both_value_objects() -> None:
    field = JsonField(column='metadata', key='provider')

    assert repr(field) == "JsonField(column=StringValueObject(value='metadata'), key=StringValueObject(value='provider'))"  # noqa: E501  # fmt: skip


@mark.unit_testing
def test_json_field_str_includes_both_values() -> None:
    field = JsonField(column='metadata', key='provider')

    assert str(field) == 'JsonField(column=metadata, key=provider)'


@mark.unit_testing
def test_json_fields_with_the_same_values_are_equal() -> None:
    column = StringMother.create()
    key = StringMother.create()
    first = JsonField(column=column, key=key)
    second = JsonField(column=column, key=key)

    assert first == second
    assert hash(first) == hash(second)


@mark.unit_testing
def test_json_field_equality_depends_on_both_values() -> None:
    column = StringMother.create()
    key = StringMother.create()
    field = JsonField(column=column, key=key)

    assert field != JsonField(column=f'{column}_other', key=key)
    assert field != JsonField(column=column, key=f'{key}_other')


@mark.unit_testing
def test_json_field_differs_from_a_string() -> None:
    key = StringMother.create()
    field = JsonField(column=StringMother.create(), key=key)

    assert field != key


@mark.unit_testing
def test_json_field_round_trips_primitives() -> None:
    primitives = {'column': 'metadata', 'key': 'provider'}
    field = JsonField.from_primitives(primitives=primitives)

    assert field.column == 'metadata'
    assert field.key == 'provider'
    assert field.to_primitives() == primitives


@mark.unit_testing
def test_json_field_rejects_an_invalid_column_type() -> None:
    with assert_raises(expected_exception=TypeError, match=r'(?s)^JsonField column <<<.*>>> must be a string\.'):
        JsonField(column=StringMother.invalid_type(), key=StringMother.create())


@mark.unit_testing
def test_json_field_rejects_an_invalid_key_type() -> None:
    with assert_raises(expected_exception=TypeError, match=r'(?s)^JsonField key <<<.*>>> must be a string\.'):
        JsonField(column=StringMother.create(), key=StringMother.invalid_type())


@mark.unit_testing
def test_json_field_accepts_an_empty_key() -> None:
    field = JsonField(column=StringMother.create(), key=StringMother.empty())

    assert field.key == ''


@mark.unit_testing
def test_json_field_preserves_dots_in_keys() -> None:
    field = JsonField(column='metadata', key='nested.provider')

    assert field.key == 'nested.provider'


@mark.unit_testing
def test_json_field_preserves_brackets_in_keys() -> None:
    field = JsonField(column='metadata', key='provider[0]')

    assert field.key == 'provider[0]'


@mark.unit_testing
def test_json_field_preserves_apostrophes_in_keys() -> None:
    field = JsonField(column='metadata', key="provider'")

    assert field.key == "provider'"


@mark.unit_testing
def test_json_field_preserves_whitespace_in_keys() -> None:
    key = StringMother.not_trimmed()
    field = JsonField(column=StringMother.create(), key=key)

    assert field.key == key


@mark.unit_testing
def test_json_field_preserves_unicode_keys() -> None:
    field = JsonField(column=StringMother.create(), key='navegación')

    assert field.key == 'navegación'
