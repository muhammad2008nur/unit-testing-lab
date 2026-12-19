"""Модульные тесты для src/inventory.py.

Имена тестов: test_<что>_<условие>_<ожидание>.
Каждый тест проверяет одно поведение.
"""

import math

import pytest

from src.inventory import (
    Inventory,
    Item,
    OutOfStockError,
    UnknownItemError,
)


# --------------------------------------------------------------------------
# Фикстуры
# --------------------------------------------------------------------------


@pytest.fixture
def empty_inventory():
    """Пустой склад."""
    return Inventory()


@pytest.fixture
def inventory():
    """Склад с одной позицией: 10 яблок по 10.0."""
    inv = Inventory()
    inv.add(Item("apple", 10.0), quantity=10)
    return inv


@pytest.fixture
def mixed_inventory():
    """Склад с несколькими позициями разного количества.

    apple: 10 x 10.0 = 100.0
    banana: 5 x 2.5 = 12.5   (ровно на пороге 5)
    cherry: 1 x 0.99 = 0.99  (граница quantity=1)
    итого: 113.49
    """
    inv = Inventory()
    inv.add(Item("apple", 10.0), quantity=10)
    inv.add(Item("banana", 2.5), quantity=5)
    inv.add(Item("cherry", 0.99), quantity=1)
    return inv


# --------------------------------------------------------------------------
# Item
# --------------------------------------------------------------------------


def test_item_valid_args_creates_item():
    item = Item("apple", 10.0, 3)
    assert (item.name, item.price, item.quantity) == ("apple", 10.0, 3)


def test_item_quantity_omitted_defaults_to_zero():
    assert Item("apple", 10.0).quantity == 0


def test_item_zero_price_is_allowed():
    assert Item("freebie", 0.0).price == 0.0


@pytest.mark.parametrize(
    "name, price, quantity, message",
    [
        ("", 1.0, 0, "name must not be empty"),
        ("apple", -0.01, 0, "price must be non-negative"),
        ("apple", 1.0, -1, "quantity must be non-negative"),
    ],
    ids=["empty_name", "negative_price", "negative_quantity"],
)
def test_item_invalid_args_raises_value_error(name, price, quantity, message):
    with pytest.raises(ValueError, match=message):
        Item(name, price, quantity)


@pytest.mark.xfail(
    strict=True,
    reason=(
        "Дефект: проверка `price < 0` пропускает NaN (NaN < 0 == False), "
        "после чего total_value() возвращает nan"
    ),
)
def test_item_nan_price_raises_value_error():
    with pytest.raises(ValueError):
        Item("apple", math.nan)


# --------------------------------------------------------------------------
# Inventory.add
# --------------------------------------------------------------------------


def test_add_new_item_stores_given_quantity(empty_inventory):
    empty_inventory.add(Item("apple", 10.0), quantity=3)
    assert empty_inventory.find("apple").quantity == 3


def test_add_quantity_omitted_adds_one(empty_inventory):
    empty_inventory.add(Item("apple", 10.0))
    assert empty_inventory.find("apple").quantity == 1


def test_add_existing_item_increases_quantity(inventory):
    inventory.add(Item("apple", 10.0), quantity=5)
    assert inventory.find("apple").quantity == 15


@pytest.mark.parametrize("quantity", [0, -1], ids=["zero", "negative"])
def test_add_non_positive_quantity_raises_value_error(empty_inventory, quantity):
    with pytest.raises(ValueError, match="quantity must be positive"):
        empty_inventory.add(Item("apple", 10.0), quantity=quantity)


@pytest.mark.xfail(
    strict=True,
    reason=(
        "Дефект: add() перезаписывает quantity у переданного объекта Item "
        "и хранит сам объект, а не копию (побочный эффект для вызывающего кода)"
    ),
)
def test_add_new_item_does_not_mutate_argument(empty_inventory):
    item = Item("apple", 10.0, quantity=7)
    empty_inventory.add(item, quantity=2)
    assert item.quantity == 7


# --------------------------------------------------------------------------
# Inventory.remove
# --------------------------------------------------------------------------


def test_remove_partial_quantity_decreases_quantity(inventory):
    inventory.remove("apple", quantity=3)
    assert inventory.find("apple").quantity == 7


def test_remove_quantity_omitted_removes_one(inventory):
    inventory.remove("apple")
    assert inventory.find("apple").quantity == 9


def test_remove_all_quantity_deletes_item(inventory):
    inventory.remove("apple", quantity=10)
    with pytest.raises(UnknownItemError):
        inventory.find("apple")


def test_remove_more_than_available_raises_out_of_stock(inventory):
    with pytest.raises(OutOfStockError, match="apple: have 10, need 11"):
        inventory.remove("apple", quantity=11)


def test_remove_more_than_available_keeps_quantity(inventory):
    with pytest.raises(OutOfStockError):
        inventory.remove("apple", quantity=11)
    assert inventory.find("apple").quantity == 10


def test_remove_unknown_item_raises(inventory):
    with pytest.raises(UnknownItemError):
        inventory.remove("banana")


@pytest.mark.parametrize("quantity", [0, -5], ids=["zero", "negative"])
def test_remove_non_positive_quantity_raises_value_error(inventory, quantity):
    with pytest.raises(ValueError, match="quantity must be positive"):
        inventory.remove("apple", quantity=quantity)


# --------------------------------------------------------------------------
# Inventory.find
# --------------------------------------------------------------------------


def test_find_existing_item_returns_item(inventory):
    item = inventory.find("apple")
    assert (item.name, item.price) == ("apple", 10.0)


def test_find_unknown_item_raises_unknown_item_error(inventory):
    with pytest.raises(UnknownItemError, match="banana"):
        inventory.find("banana")


# --------------------------------------------------------------------------
# Inventory.total_value
# --------------------------------------------------------------------------


def test_total_value_empty_inventory_returns_zero(empty_inventory):
    assert empty_inventory.total_value() == pytest.approx(0.0)


def test_total_value_single_item_returns_price_times_quantity(inventory):
    assert inventory.total_value() == pytest.approx(100.0)


def test_total_value_several_items_returns_sum(mixed_inventory):
    assert mixed_inventory.total_value() == pytest.approx(113.49)


def test_total_value_float_prices_rounded_to_two_digits(empty_inventory):
    empty_inventory.add(Item("pen", 0.1), quantity=3)  # 0.30000000000000004
    assert empty_inventory.total_value() == 0.3


# --------------------------------------------------------------------------
# Inventory.low_stock
# --------------------------------------------------------------------------


def test_low_stock_default_threshold_includes_boundary_five(mixed_inventory):
    assert mixed_inventory.low_stock() == ["banana", "cherry"]


@pytest.mark.parametrize(
    "threshold, expected",
    [
        (0, []),
        (1, ["cherry"]),
        (4, ["cherry"]),
        (5, ["banana", "cherry"]),
        (10, ["apple", "banana", "cherry"]),
    ],
)
def test_low_stock_explicit_threshold_returns_matching_names(
    mixed_inventory, threshold, expected
):
    assert mixed_inventory.low_stock(threshold) == expected


def test_low_stock_result_is_sorted_by_name(empty_inventory):
    for name in ["pear", "apple", "kiwi"]:
        empty_inventory.add(Item(name, 1.0), quantity=1)
    assert empty_inventory.low_stock() == ["apple", "kiwi", "pear"]


def test_low_stock_empty_inventory_returns_empty_list(empty_inventory):
    assert empty_inventory.low_stock() == []


def test_low_stock_negative_threshold_raises_value_error(inventory):
    with pytest.raises(ValueError, match="threshold must be non-negative"):
        inventory.low_stock(-1)


# --------------------------------------------------------------------------
# Inventory.apply_discount
# --------------------------------------------------------------------------


@pytest.mark.parametrize(
    "percent, expected",
    [
        (0, 100.0),
        (10, 90.0),
        (12.5, 87.5),
        (100, 0.0),
    ],
)
def test_apply_discount_valid_percent(inventory, percent, expected):
    assert inventory.apply_discount(percent) == pytest.approx(expected)


@pytest.mark.parametrize(
    "percent", [-0.01, 100.01, -10, 150], ids=["just_below_0", "just_above_100", "-10", "150"]
)
def test_apply_discount_out_of_range_raises_value_error(inventory, percent):
    with pytest.raises(ValueError, match=r"percent must be in 0\.\.100"):
        inventory.apply_discount(percent)


def test_apply_discount_does_not_change_total_value(inventory):
    inventory.apply_discount(50)
    assert inventory.total_value() == pytest.approx(100.0)


def test_apply_discount_empty_inventory_returns_zero(empty_inventory):
    assert empty_inventory.apply_discount(10) == pytest.approx(0.0)
