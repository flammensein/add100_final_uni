"""Starter and replacement pricing for the Streamlit configurator."""

import json
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path

PRICING_FILE = Path(__file__).with_name("product_catalog.json")
COLOR_PRICE_CENTS = 2400
COMPONENT_CATEGORIES = (
    "tire", "saddle", "seat_post", "clamp", "rim", "cranks", "pedals",
    "brakes", "handle_leather",
)
BUILD_FIELDS = (
    "frame_brand", "selected_model", "wheel_size", "tire", "saddle",
    "seat_post", "rim", "cranks", "pedals", "brakes",
)


class PricingUnavailable(ValueError):
    """A complete quote cannot be calculated."""


def load_prices():
    try:
        with PRICING_FILE.open(encoding="utf-8") as file:
            catalog = json.load(file)
    except (OSError, ValueError) as error:
        raise PricingUnavailable(f"Cannot load pricing data: {error}") from error
    data = catalog.get("PRICING") if isinstance(catalog, dict) else None
    if (
        not isinstance(data, dict)
        or not isinstance(data.get("starters"), dict)
        or not isinstance(data.get("parts"), dict)
    ):
        raise PricingUnavailable("Product catalog pricing must contain starter and part dictionaries.")
    return data


def part_key(*values):
    return json.dumps(values, ensure_ascii=True, separators=(",", ":"))


def has_complete_starter(prices):
    for starter in prices["starters"].values():
        if not isinstance(starter, dict):
            continue
        included = starter.get("included")
        if (
            type(starter.get("price_cents")) is int
            and starter["price_cents"] >= 0
            and isinstance(starter.get("source"), str)
            and starter["source"].strip()
            and isinstance(included, dict)
            and all(
                isinstance(included.get(category), dict)
                and isinstance(included[category].get("key"), str)
                and isinstance(included[category].get("source"), str)
                and included[category]["source"].strip()
                for category in COMPONENT_CATEGORIES
            )
        ):
            return True
    return False


def _priced_record(record, description):
    if not isinstance(record, dict):
        raise PricingUnavailable(f"Missing approved price for {description}.")
    amount = record.get("price_cents")
    source = record.get("source")
    if type(amount) is not int or amount < 0 or not isinstance(source, str) or not source.strip():
        raise PricingUnavailable(f"Missing approved price or source for {description}.")
    return amount


def build_components(order):
    saddle = order["saddle"]
    post = order["seat_post"]
    rim = order["rim"]
    cranks = order["cranks"]
    pedals = order["pedals"]
    brakes = order["brakes"]
    return {
        "tire": part_key(order["tire"]),
        "saddle": part_key(saddle["saddle_name"], saddle["width"]),
        "seat_post": part_key(post["post_model"], post["length_mm"]),
        "clamp": part_key(post["clamp_style"]),
        "rim": part_key(rim["rim_model"], order["wheel_size"]),
        "cranks": part_key(cranks["crank_model"], cranks["length"]),
        "pedals": part_key(pedals["pedal_brand"]),
        "brakes": part_key(brakes["brake_model"], brakes["rotor_diameter_mm"])
        if brakes["brakes_installed"] else part_key("None"),
        "handle_leather": part_key("None")
        if saddle["leather_color"] == "N/A" else part_key("Custom handle leather"),
    }


def color_charges(order):
    colors = {
        "Cushion": order["saddle"]["cushion_color"],
        "Handle leather": order["saddle"]["leather_color"],
        "Clamp": order["seat_post"]["clamp_color"],
        "Rim": order["rim"]["rim_color"],
        "Cranks": order["cranks"]["color"],
        "Pedals": order["pedals"]["color"],
    }
    return {
        name: COLOR_PRICE_CENTS for name, color in colors.items()
        if color.strip().casefold() not in {"black", "standard black", "n/a", ""}
    }


def quote_build(order, prices=None):
    prices = load_prices() if prices is None else prices
    starter_key = part_key(order["frame_brand"], order["selected_model"])
    starter = prices["starters"].get(starter_key)
    subtotal = _priced_record(starter, f"starter {order['selected_model']}")
    included = starter.get("included")
    if not isinstance(included, dict):
        raise PricingUnavailable("The starter's included components have not been verified.")
    lines = {"Starter build": subtotal}
    for category, selection in build_components(order).items():
        original = included.get(category)
        if (
            not isinstance(original, dict)
            or not isinstance(original.get("key"), str)
            or not isinstance(original.get("source"), str)
            or not original["source"].strip()
        ):
            raise PricingUnavailable(f"The starter's included {category} is not verified.")
        if selection == original["key"]:
            continue
        credit = _priced_record(original, f"included {category} credit")
        if selection == part_key("None"):
            replacement = 0
        else:
            category_prices = prices["parts"].get(category, {})
            if not isinstance(category_prices, dict):
                raise PricingUnavailable(f"Invalid price data for {category}.")
            replacement = _priced_record(
                category_prices.get(selection),
                f"{category} {selection}",
            )
        difference = replacement - credit
        lines[f"{category.replace('_', ' ').title()} replacement"] = difference
        subtotal += difference
    for name, amount in color_charges(order).items():
        lines[f"{name} color"] = amount
        subtotal += amount
    if subtotal < 0:
        raise PricingUnavailable("Replacement credits exceed the build price.")
    return {"subtotal_cents": subtotal, "lines": lines}


def unchanged_build(order, original):
    return all(order.get(field) == original.get(field) for field in BUILD_FIELDS)


def financials_for(order, quote=None, original=None):
    try:
        shipping = Decimal(str(order["shipping"]["shipping_cost"]))
    except InvalidOperation as error:
        raise PricingUnavailable("The shipping price is invalid.") from error
    if (
        not shipping.is_finite()
        or shipping < 0
        or shipping * 100 != (shipping * 100).to_integral_value()
    ):
        raise PricingUnavailable("The shipping price is invalid.")
    if original is not None and unchanged_build(order, original):
        saved = original.get("financials")
        if not isinstance(saved, dict) or "subtotal" not in saved or "tax_amount" not in saved:
            raise PricingUnavailable("The saved order has no recorded subtotal and tax.")
        try:
            subtotal = Decimal(str(saved["subtotal"]))
            tax = Decimal(str(saved["tax_amount"]))
        except InvalidOperation as error:
            raise PricingUnavailable("The saved order's financial snapshot is invalid.") from error
        if not subtotal.is_finite() or not tax.is_finite() or subtotal < 0 or tax < 0:
            raise PricingUnavailable("The saved order's financial snapshot is invalid.")
    elif quote is not None:
        subtotal = Decimal(quote["subtotal_cents"]) / 100
        tax = (subtotal * Decimal("0.08")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    else:
        raise PricingUnavailable("An approved build price is required.")
    return {
        "subtotal": float(subtotal),
        "tax_amount": float(tax),
        "shipping_cost": float(shipping),
        "total_cost": float(subtotal + tax + shipping),
    }
