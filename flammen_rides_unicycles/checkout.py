"""
-----------------------------------------------------------------------
ASSIGNMENT 13B: Python Portion of Final
Project: Flammen Rides Unicycles v4.0.0
Module: Billing, shipping, invoices, and totals
Entry point: main.py
-----------------------------------------------------------------------
"""

from __future__ import annotations

from typing import Any

if __package__:
    from .pos_defaults import (
        BASE_PRICE,
        EMAIL_PATTERN,
        SHIPPING_METHODS,
        US_STATE_CODES,
        ZIP_CODE_PATTERN,
    )
    from .ui import get_menu_choice, get_text_choice, get_validated_input
else:
    from pos_defaults import (
        BASE_PRICE,
        EMAIL_PATTERN,
        SHIPPING_METHODS,
        US_STATE_CODES,
        ZIP_CODE_PATTERN,
    )
    from ui import get_menu_choice, get_text_choice, get_validated_input

__all__ = [
    "_calculate_financials",
    "billing_info",
    "format_invoice",
    "shipping_info",
]


def billing_info() -> dict[str, str]:
    """Collect billing details from the user."""
    print(f"\n\n")
    print(f"\t{'=' * 35:^35}")
    print(f"\t{'BILLING INFORMATION':^35}")
    print(f"\t{'=' * 35:^35}")

    full_name = get_validated_input("Full Name")
    email = get_validated_input(
        "Email Address",
        validator=lambda value: EMAIL_PATTERN.fullmatch(value) is not None,
        invalid_message="Enter a valid email address.",
    )
    address = get_validated_input("Street Address")
    city = get_validated_input("City")
    state = get_validated_input(
        "State (2-letter code)",
        validator=lambda value: value in US_STATE_CODES,
        invalid_message="Enter a valid 2-letter U.S. state or DC code.",
        normalize=str.upper,
    )
    zip_code = get_validated_input(
        "ZIP Code",
        validator=lambda value: ZIP_CODE_PATTERN.fullmatch(value) is not None,
        invalid_message="Enter a 5-digit ZIP Code or ZIP+4 (12345-6789).",
    )
    payment_method = get_text_choice(
        "Payment Method",
        ["Credit Card", "PayPal", "Apple Pay"],
        default="Credit Card",
    )

    return {
        "full_name": full_name,
        "email": email,
        "address": address,
        "city": city,
        "state": state,
        "zip_code": zip_code,
        "payment_method": payment_method,
    }


def shipping_info(
    billing_dict: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Collect the shipping destination and method, including its cost."""
    print(f"\n\n")
    print(f"\t{'=' * 35:^35}")
    print(f"\t{'SHIPPING INFORMATION & METHOD':^35}")
    print(f"\t{'=' * 35:^35}")

    same_as_billing = get_validated_input(
        "Is shipping address same as billing address? (y/n)",
        validator=lambda value: value in {"y", "n"},
        invalid_message="Please enter 'y' or 'n'.",
        normalize=str.lower,
    )

    if same_as_billing == "y" and billing_dict:
        ship_address = {
            "full_name": billing_dict["full_name"],
            "address": billing_dict["address"],
            "city": billing_dict["city"],
            "state": billing_dict["state"],
            "zip_code": billing_dict["zip_code"],
        }
        print("\tℹ️ Using billing address for shipping.")
    else:
        recipient_name = get_validated_input("Recipient Full Name")
        street_address = get_validated_input("Shipping Street Address")
        ship_city = get_validated_input("Shipping City")
        ship_state = get_validated_input(
            "Shipping State (2-letter code)",
            validator=lambda value: value in US_STATE_CODES,
            invalid_message="Enter a valid 2-letter U.S. state or DC code.",
            normalize=str.upper,
        )
        ship_zip = get_validated_input(
            "Shipping ZIP Code",
            validator=lambda value: ZIP_CODE_PATTERN.fullmatch(value) is not None,
            invalid_message="Enter a 5-digit ZIP Code or ZIP+4 (12345-6789).",
        )

        ship_address = {
            "full_name": recipient_name,
            "address": street_address,
            "city": ship_city,
            "state": ship_state,
            "zip_code": ship_zip,
        }

    choice = get_menu_choice(
        "Available Shipping Options:",
        list(SHIPPING_METHODS),
        option_label=lambda key: (
            f"{SHIPPING_METHODS[key]['name']} — "
            f"${SHIPPING_METHODS[key]['cost']:.2f} "
            f"({SHIPPING_METHODS[key]['days']})"
        ),
    )
    selected = SHIPPING_METHODS[choice]

    return {
        "destination": ship_address,
        "method_name": selected["name"],
        "shipping_cost": selected["cost"],
        "delivery_estimate": selected["days"],
    }


def format_invoice(
    order_data: dict[str, Any],
    invoice_num: str,
    subtotal: float,
    tax_amount: float,
    total_cost: float,
    price_breakdown: dict[str, int] | None = None,
) -> str:
    """Return a customer-readable invoice for the selected order."""
    saddle = order_data.get("saddle", {})
    seat_post = order_data.get("seat_post", {})
    rim = order_data.get("rim", {})
    cranks = order_data.get("cranks", {})
    pedals = order_data.get("pedals", {})
    brakes = order_data.get("brakes", {})
    shipping = order_data.get("shipping", {})
    destination = shipping.get("destination", {})
    billing = order_data.get("billing", {})
    shipping_cost = shipping.get("shipping_cost", 0.0)
    post_length = seat_post.get("length_mm")
    rotor_diameter = brakes.get("rotor_diameter_mm")

    return "\n".join(
        [
            "",
            "=" * 58,
            f"Invoice ID: {invoice_num}".center(58),
            "FLAMMEN RIDES UNICYCLES".center(58),
            "CUSTOM ORDER INVOICE".center(58),
            "=" * 58,
            f"Customer: {billing.get('full_name', 'N/A')}",
            "",
            "CONFIGURATION",
            f"  Frame / Model:       {order_data.get('selected_model', 'N/A')}",
            f"  Wheel Size:          {order_data.get('wheel_size', 'N/A')}",
            f"  Tire:                {order_data.get('tire', 'N/A')}",
            f"  Rim:                 {rim.get('rim_model', 'N/A')} "
            f"({rim.get('rim_color', 'N/A')})",
            f"  Saddle:              {saddle.get('saddle_name', 'N/A')} "
            f"[{saddle.get('width', 'N/A')}]",
            f"  Cushion / Leather:   {saddle.get('cushion_color', 'N/A')} / "
            f"{saddle.get('leather_color', 'N/A')}",
            f"  Seatpost / Clamp:    {seat_post.get('post_model', 'N/A')} / "
            f"{seat_post.get('clamp_style', 'N/A')}",
            f"  Post length / Clamp color: {f'{post_length} mm' if post_length is not None else 'N/A'} / "
            f"{seat_post.get('clamp_color', 'N/A')}",
            f"  Cranks:              {cranks.get('crank_model', 'N/A')} "
            f"({cranks.get('length', 'N/A')}, {cranks.get('color', 'N/A')})",
            f"  Pedals:              {pedals.get('pedal_brand', 'N/A')} "
            f"({pedals.get('color', 'N/A')})",
            f"  Brakes:              {brakes.get('brake_model', 'N/A')} "
            f"({brakes.get('type', 'N/A')})",
            f"  Rotor diameter:      {f'{rotor_diameter} mm' if rotor_diameter not in (None, 'N/A') else 'N/A'}",
            "",
            "SHIP TO",
            f"  {destination.get('full_name', 'N/A')}",
            f"  {destination.get('address', 'N/A')}",
            f"  {destination.get('city', 'N/A')}, "
            f"{destination.get('state', 'N/A')} "
            f"{destination.get('zip_code', 'N/A')}",
            f"  Shipping: {shipping.get('method_name', 'N/A')} "
            f"(${shipping_cost:.2f})",
            "",
            "TOTALS",
            *(
                [
                    f"  {label}: ${amount / 100:.2f}"
                    for label, amount in price_breakdown.items()
                ]
                if price_breakdown else []
            ),
            f"  Subtotal:             ${subtotal:>8.2f}",
            f"  Estimated Tax (8%):   ${tax_amount:>8.2f}",
            f"  Shipping & Handling:  ${shipping_cost:>8.2f}",
            "-" * 58,
            f"  TOTAL DUE:            ${total_cost:>8.2f}",
            "=" * 58,
        ]
    )


def _calculate_financials(order_data: dict[str, Any]) -> dict[str, float]:
    """Calculate the order totals from its current shipping selection."""
    subtotal = BASE_PRICE
    tax_amount = subtotal * 0.08
    shipping_cost = order_data.get("shipping", {}).get("shipping_cost", 0.0)
    return {
        "subtotal": subtotal,
        "tax_amount": tax_amount,
        "shipping_cost": shipping_cost,
        "total_cost": subtotal + shipping_cost + tax_amount,
    }
