"""
-----------------------------------------------------------------------
ASSIGNMENT 13B: Python Portion of Final
Project: Flammen Rides Unicycles v4.0.0
Module: Application entry point
Entry point: main.py
-----------------------------------------------------------------------
"""

from __future__ import annotations

import sys

if __package__:
    from .dictionaries import get_catalog
    from .ui import (
        _show_configuration,
        get_menu_choice,
        get_text_choice,
        get_validated_input,
    )
    from .configurator import (
        _compatible_rims,
        _compatible_saddles,
        _compatible_seat_posts,
        _compatible_tires,
        _frame_seatpost_diameter,
        _select_brakes_enabled,
        brake_opts,
        crank_opts,
        model_opts,
        pedal_opts,
        rim_opts,
        saddle_opts,
        seat_post_opts,
        tire_opts,
    )
    from .checkout import (
        _calculate_financials,
        billing_info,
        format_invoice,
        shipping_info,
    )
    from .order_management import (
        _edit_conflicts,
        _edit_order_section,
        _load_saved_orders,
        _print_saved_invoice,
        _select_saved_order,
        build_new_order,
        delete_saved_order,
        final_order,
        update_saved_order,
        view_saved_orders,
    )
    from .order_storage import (
        create_order,
        delete_order,
        generate_invoice_number,
        read_orders,
        update_order,
    )
else:
    from dictionaries import get_catalog
    from ui import (
        _show_configuration,
        get_menu_choice,
        get_text_choice,
        get_validated_input,
    )
    from configurator import (
        _compatible_rims,
        _compatible_saddles,
        _compatible_seat_posts,
        _compatible_tires,
        _frame_seatpost_diameter,
        _select_brakes_enabled,
        brake_opts,
        crank_opts,
        model_opts,
        pedal_opts,
        rim_opts,
        saddle_opts,
        seat_post_opts,
        tire_opts,
    )
    from checkout import (
        _calculate_financials,
        billing_info,
        format_invoice,
        shipping_info,
    )
    from order_management import (
        _edit_conflicts,
        _edit_order_section,
        _load_saved_orders,
        _print_saved_invoice,
        _select_saved_order,
        build_new_order,
        delete_saved_order,
        final_order,
        update_saved_order,
        view_saved_orders,
    )
    from order_storage import (
        create_order,
        delete_order,
        generate_invoice_number,
        read_orders,
        update_order,
    )

__all__ = [
    "_calculate_financials",
    "_compatible_rims",
    "_compatible_saddles",
    "_compatible_seat_posts",
    "_compatible_tires",
    "_edit_conflicts",
    "_edit_order_section",
    "_frame_seatpost_diameter",
    "_load_saved_orders",
    "_print_saved_invoice",
    "_select_brakes_enabled",
    "_select_saved_order",
    "_show_configuration",
    "billing_info",
    "brake_opts",
    "build_new_order",
    "crank_opts",
    "create_order",
    "delete_order",
    "delete_saved_order",
    "final_order",
    "format_invoice",
    "generate_invoice_number",
    "get_catalog",
    "get_menu_choice",
    "get_text_choice",
    "get_validated_input",
    "main",
    "model_opts",
    "pedal_opts",
    "read_orders",
    "rim_opts",
    "saddle_opts",
    "seat_post_opts",
    "shipping_info",
    "tire_opts",
    "update_order",
    "update_saved_order",
    "view_saved_orders",
]


def main() -> None:
    """Show the main menu until the user exits."""
    get_catalog()
    options = [
        "Build New Custom Unicycle",
        "View Saved Orders",
        "Update Existing Order",
        "Delete Saved Order",
        "Exit",
    ]
    while True:
        choice = get_menu_choice("Main Menu:", options)
        if choice == options[0]:
            build_new_order()
        elif choice == options[1]:
            view_saved_orders()
        elif choice == options[2]:
            update_saved_order()
        elif choice == options[3]:
            delete_saved_order()
        else:
            print("\n\tGoodbye!")
            break


# ▶️ Imports expose functions without starting checkout; direct execution starts the app.
if __name__ == "__main__":
    try:
        main()
    except RuntimeError as err:
        print(str(err), file=sys.stderr)
        sys.exit(1)
