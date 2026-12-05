"""
-----------------------------------------------------------------------
ASSIGNMENT 13B: Python Portion of Final
Project: Flammen Rides Unicycles v4.0.0
Module: Order creation, review, editing, and saved-order workflows
Entry point: main.py
-----------------------------------------------------------------------
"""

from __future__ import annotations

from copy import deepcopy
from typing import Any

if __package__:
    from .checkout import (
        _calculate_financials,
        billing_info,
        format_invoice,
        shipping_info,
    )
    from .configurator import (
        _compatible_clamps,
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
    from .dictionaries import get_catalog
    from .order_storage import (
        create_order,
        delete_order,
        generate_invoice_number,
        read_orders,
        update_order,
    )
    from .ui import _show_configuration, get_menu_choice, get_validated_input
else:
    from checkout import (
        _calculate_financials,
        billing_info,
        format_invoice,
        shipping_info,
    )
    from configurator import (
        _compatible_clamps,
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
    from dictionaries import get_catalog
    from order_storage import (
        create_order,
        delete_order,
        generate_invoice_number,
        read_orders,
        update_order,
    )
    from ui import _show_configuration, get_menu_choice, get_validated_input

OrderData = dict[str, Any]


def _select_saved_order(
    orders: list[OrderData],
    prompt_text: str,
) -> OrderData | None:
    """Prompt for a saved order or a return to the main menu."""
    back = "Back to Main Menu"

    def label(order: OrderData | str) -> str:
        if isinstance(order, str):
            return order
        financials = order.get("financials") or _calculate_financials(order)
        total = financials["total_cost"]
        return (
            f"{order['invoice_num']} — {order.get('billing', {}).get('full_name', 'N/A')}"
            f" — {order.get('selected_model', 'N/A')} (${total:.2f})"
        )

    selected = get_menu_choice(prompt_text, [*orders, back], option_label=label)
    if isinstance(selected, dict):
        return selected
    return None


def _load_saved_orders() -> list[OrderData] | None:
    """Load saved orders or report a storage error."""
    try:
        return read_orders()
    except (OSError, ValueError) as exc:
        print(f"\n\tUnable to load saved orders: {exc}")
        return None


def _print_saved_invoice(order: OrderData) -> None:
    """Display an order using its saved financials when available."""
    financials = order.get("financials") or _calculate_financials(order)
    print(
        format_invoice(
            order,
            order["invoice_num"],
            financials["subtotal"],
            financials["tax_amount"],
            financials["total_cost"],
        )
    )


def _edit_conflicts(
    order_data: OrderData,
    brakes_enabled: bool,
) -> list[tuple[str, str]]:
    """Find components that must change to match the proposed configuration."""
    frame_brand = order_data["frame_brand"]
    frame_diameter = _frame_seatpost_diameter(frame_brand, order_data["selected_model"])
    wheel_size = order_data["wheel_size"]
    mount_style = order_data["saddle"].get("mount_style", "Standard")
    model_specs = get_catalog()["UNICYCLE_BRANDS"][frame_brand][order_data["selected_model"]]
    compatible_tires = _compatible_tires(wheel_size, model_specs)
    conflicts = []

    if not any(
        order_data["tire"] == f"{brand} {size}"
        for brand, sizes in compatible_tires.items()
        for size in sizes
    ):
        conflicts.append(("Tire", f"the tire does not fit the {wheel_size} wheel"))
    if order_data["rim"]["rim_model"] not in _compatible_rims(wheel_size, model_specs):
        conflicts.append(("Rim", f"the rim does not fit the {wheel_size} wheel"))

    compatible_posts = _compatible_seat_posts(frame_diameter, mount_style)
    if not compatible_posts:
        conflicts.append(
            (
                "Saddle",
                f"no seatpost matches the {frame_diameter} mm frame and {mount_style} saddle mount",
            )
        )
    elif order_data["seat_post"]["post_model"] not in compatible_posts:
        conflicts.append(
            (
                "Seatpost",
                f"the seatpost does not match the {frame_diameter} mm frame and {mount_style} saddle mount",
            )
        )
    elif (
        order_data["seat_post"].get("clamp_style")
        and order_data["seat_post"]["clamp_style"] not in _compatible_clamps(model_specs)
    ):
        conflicts.append(("Seatpost", "the clamp is not listed as compatible with this frame"))

    if order_data["brakes"]["brakes_installed"] != brakes_enabled:
        reason = "brakes were enabled" if brakes_enabled else "brakes were disabled"
        conflicts.append(("Brakes", reason))
    return conflicts


def _edit_order_section(order_data: OrderData, brakes_enabled: bool) -> bool:
    """Edit one section, resolving compatibility conflicts before committing it."""
    catalog = get_catalog()
    UNICYCLE_BRANDS = catalog["UNICYCLE_BRANDS"]
    BRAKE_OPTIONS = catalog["BRAKE_OPTIONS"]
    sections = [
        "Frame",
        "Tire",
        "Saddle",
        "Seatpost",
        "Rim",
        "Cranks",
        "Pedals",
        "Brakes",
        "Billing",
        "Shipping",
    ]
    section = get_menu_choice("Select a section to edit:", sections)
    proposed = order_data.copy()
    proposed_brakes_enabled = brakes_enabled
    _show_configuration(proposed, proposed_brakes_enabled)

    if section == "Frame":
        frame_brand, selected_model, wheel_size, proposed_brakes_enabled = model_opts()
        proposed.update(
            {
                "frame_brand": frame_brand,
                "selected_model": selected_model,
                "wheel_size": wheel_size,
            }
        )
    elif section == "Tire":
        proposed["tire"] = tire_opts(
            proposed["wheel_size"],
            UNICYCLE_BRANDS[proposed["frame_brand"]][proposed["selected_model"]],
        )
    elif section == "Saddle":
        proposed["saddle"] = saddle_opts(
            frame_seatpost_diameter_mm=_frame_seatpost_diameter(
                proposed["frame_brand"], proposed["selected_model"]
            )
        )
    elif section == "Seatpost":
        proposed["seat_post"] = seat_post_opts(
            frame_seatpost_diameter_mm=_frame_seatpost_diameter(
                proposed["frame_brand"], proposed["selected_model"]
            ),
            saddle_mount_style=proposed["saddle"].get("mount_style", "Standard"),
            model_specs=UNICYCLE_BRANDS[proposed["frame_brand"]][proposed["selected_model"]],
        )
    elif section == "Rim":
        proposed["rim"] = rim_opts(
            proposed["wheel_size"],
            UNICYCLE_BRANDS[proposed["frame_brand"]][proposed["selected_model"]],
        )
    elif section == "Cranks":
        proposed["cranks"] = crank_opts()
    elif section == "Pedals":
        proposed["pedals"] = pedal_opts()
    elif section == "Brakes":
        model_spec = UNICYCLE_BRANDS[proposed["frame_brand"]][
            proposed["selected_model"]
        ]
        proposed_brakes_enabled = _select_brakes_enabled(
            model_spec.get("disc_brakes_supported", True)
        )
        proposed["brakes"] = brake_opts(brakes_enabled=proposed_brakes_enabled)
    elif section == "Billing":
        proposed["billing"] = billing_info()
        print(
            "\tℹ️ Please review shipping after changing billing, "
            "because the shipping address may use the billing address."
        )
        print("\n\tProposed configuration (not yet applied):")
        _show_configuration(proposed, proposed_brakes_enabled)
        proposed["shipping"] = shipping_info(proposed["billing"])
    else:
        proposed["shipping"] = shipping_info(proposed["billing"])

    while True:
        conflicts = _edit_conflicts(proposed, proposed_brakes_enabled)
        if not conflicts:
            order_data.update(proposed)
            return proposed_brakes_enabled

        print("\n\tThis edit requires changes to other sections:")
        for affected, reason in conflicts:
            print(f"\t- {affected}: {reason}.")

        no_options = (
            (
                "Tire",
                not _compatible_tires(
                    proposed["wheel_size"],
                    UNICYCLE_BRANDS[proposed["frame_brand"]][proposed["selected_model"]],
                ),
            ),
            (
                "Rim",
                not _compatible_rims(
                    proposed["wheel_size"],
                    UNICYCLE_BRANDS[proposed["frame_brand"]][proposed["selected_model"]],
                ),
            ),
            (
                "Saddle",
                not _compatible_saddles(
                    _frame_seatpost_diameter(
                        proposed["frame_brand"], proposed["selected_model"]
                    )
                ),
            ),
            ("Brakes", proposed_brakes_enabled and not BRAKE_OPTIONS),
        )
        unavailable = [
            name
            for name, empty in no_options
            if empty and any(affected == name for affected, _ in conflicts)
        ]
        if unavailable:
            print(
                f"\tNo compatible {' and '.join(unavailable)} options are available; "
                "the edit is canceled."
            )
            return brakes_enabled

        resolution = get_menu_choice(
            "Resolve the incompatibilities or cancel this edit?",
            ["Change Affected Sections", "Cancel Edit"],
        )
        if resolution == "Cancel Edit":
            print("\tEdit canceled; the previous configuration is unchanged.")
            return brakes_enabled

        for affected, _ in conflicts:
            print("\n\tProposed configuration (not yet applied):")
            _show_configuration(proposed, proposed_brakes_enabled)
            if affected == "Tire":
                proposed["tire"] = tire_opts(
                    proposed["wheel_size"],
                    UNICYCLE_BRANDS[proposed["frame_brand"]][proposed["selected_model"]],
                )
            elif affected == "Rim":
                proposed["rim"] = rim_opts(
                    proposed["wheel_size"],
                    UNICYCLE_BRANDS[proposed["frame_brand"]][proposed["selected_model"]],
                )
            elif affected == "Saddle":
                proposed["saddle"] = saddle_opts(
                    frame_seatpost_diameter_mm=_frame_seatpost_diameter(
                        proposed["frame_brand"], proposed["selected_model"]
                    )
                )
            elif affected == "Seatpost":
                proposed["seat_post"] = seat_post_opts(
                    frame_seatpost_diameter_mm=_frame_seatpost_diameter(
                        proposed["frame_brand"], proposed["selected_model"]
                    ),
                    saddle_mount_style=proposed["saddle"].get(
                        "mount_style", "Standard"
                    ),
                    model_specs=UNICYCLE_BRANDS[proposed["frame_brand"]][proposed["selected_model"]],
                )
            elif affected == "Brakes":
                proposed["brakes"] = brake_opts(brakes_enabled=proposed_brakes_enabled)


def final_order(
    order_data: OrderData,
    brakes_enabled: bool = True,
) -> str:
    """Review and edit an order until submission or cancellation."""
    try:
        invoice_num = generate_invoice_number()
    except (OSError, ValueError) as exc:
        print(f"\n\tUnable to generate an invoice number: {exc}")
        return "ERROR"
    while True:
        financials = _calculate_financials(order_data)

        print(
            format_invoice(
                order_data,
                invoice_num,
                financials["subtotal"],
                financials["tax_amount"],
                financials["total_cost"],
            )
        )

        choice = get_menu_choice(
            "Order Options:",
            ["1", "2", "3"],
            option_label=lambda option: {
                "1": "Accept / Buy / Submit",
                "2": "Edit Customization",
                "3": "Cancel Order",
            }[option],
        )

        if choice == "1":
            saved_order: dict[str, object] = {"invoice_num": invoice_num}
            saved_order.update(order_data)
            saved_order["financials"] = financials
            try:
                create_order(saved_order)
            except (OSError, ValueError) as exc:
                print(f"\n\tUnable to save the order: {exc}")
                return "ERROR"
            print(f"\n\t🎉 Order {invoice_num} has been successfully submitted!")
            return "SUBMITTED"
        if choice == "2":
            brakes_enabled = _edit_order_section(order_data, brakes_enabled)
            continue

        print("\n\t❌ Order canceled.")
        return "CANCELED"


def build_new_order() -> None:
    """Run the unicycle customization and checkout pipeline."""
    order_data: dict = {}

    # 🧠 STEP 1: Select frame & establish wheel_size and brake support
    _show_configuration(order_data)
    frame_brand, selected_model, wheel_size, brakes_enabled = model_opts()
    order_data.update(
        {
            "frame_brand": frame_brand,
            "selected_model": selected_model,
            "wheel_size": wheel_size,
        }
    )

    # 🧠 STEP 2: Select tire filtered by frame wheel_size
    _show_configuration(order_data, brakes_enabled)
    order_data["tire"] = tire_opts(
        wheel_size, get_catalog()["UNICYCLE_BRANDS"][frame_brand][selected_model]
    )

    # 🧠 STEP 3: Match the seatpost to the frame diameter and saddle mount
    _show_configuration(order_data, brakes_enabled)
    frame_seatpost_diameter_mm = _frame_seatpost_diameter(frame_brand, selected_model)
    saddle_dict = saddle_opts(frame_seatpost_diameter_mm=frame_seatpost_diameter_mm)
    order_data["saddle"] = saddle_dict
    _show_configuration(order_data, brakes_enabled)
    order_data["seat_post"] = seat_post_opts(
        frame_seatpost_diameter_mm=frame_seatpost_diameter_mm,
        saddle_mount_style=saddle_dict.get("mount_style", "Standard"),
        model_specs=get_catalog()["UNICYCLE_BRANDS"][frame_brand][selected_model],
    )

    # 🧠 STEP 4: Select rim filtered by frame wheel_size
    _show_configuration(order_data, brakes_enabled)
    order_data["rim"] = rim_opts(
        wheel_size, get_catalog()["UNICYCLE_BRANDS"][frame_brand][selected_model]
    )

    # 🧠 STEP 5: Configure drivetrain (cranks and pedals)
    _show_configuration(order_data, brakes_enabled)
    order_data["cranks"] = crank_opts()
    _show_configuration(order_data, brakes_enabled)
    order_data["pedals"] = pedal_opts()

    # 🧠 STEP 6: Configure brakes (bypassed if unsupported or declined)
    _show_configuration(order_data, brakes_enabled)
    order_data["brakes"] = brake_opts(brakes_enabled=brakes_enabled)

    # 🧠 STEP 7: Collect billing & shipping (with billing address reuse option)
    _show_configuration(order_data, brakes_enabled)
    billing_dict = billing_info()
    order_data["billing"] = billing_dict
    _show_configuration(order_data, brakes_enabled)
    order_data["shipping"] = shipping_info(billing_dict)

    # 🧠 STEP 8: Review the completed configuration and checkout.
    final_order(order_data, brakes_enabled)


def view_saved_orders() -> None:
    """Display saved invoices until the user returns to the main menu."""
    orders = _load_saved_orders()
    if orders is None:
        return
    if not orders:
        print("\n\tNo saved orders found.")
        return
    while True:
        selected = _select_saved_order(orders, "Select an order to view:")
        if selected is None:
            return
        _print_saved_invoice(selected)


def update_saved_order() -> None:
    """Edit a saved order and persist it only after confirmation."""
    orders = _load_saved_orders()
    if orders is None:
        return
    if not orders:
        print("\n\tNo saved orders found.")
        return
    selected = _select_saved_order(orders, "Select an order to update:")
    if selected is None:
        return
    if selected.get("pricing_version"):
        print("\n\tThis order uses web pricing. Edit it in the Streamlit app instead.")
        return
    invoice_num = selected["invoice_num"]
    working_order = deepcopy(
        {
            key: value
            for key, value in selected.items()
            if key not in {"invoice_num", "financials"}
        }
    )
    brakes_enabled = working_order.get("brakes", {}).get("brakes_installed", False)

    while True:
        brakes_enabled = _edit_order_section(working_order, brakes_enabled)
        financials = _calculate_financials(working_order)
        print(
            format_invoice(
                working_order,
                invoice_num,
                financials["subtotal"],
                financials["tax_amount"],
                financials["total_cost"],
            )
        )
        choice = get_menu_choice(
            "Update Options:",
            ["Save Changes", "Edit Another Section", "Cancel Update"],
        )
        if choice == "Save Changes":
            working_order["financials"] = financials
            try:
                update_order(invoice_num, working_order)
            except (OSError, ValueError, KeyError) as exc:
                print(f"\n\tUnable to update order {invoice_num}: {exc}")
                return
            print(f"\n\tOrder {invoice_num} has been updated.")
            return
        if choice == "Cancel Update":
            print("\n\tUpdate canceled; no changes were saved.")
            return


def delete_saved_order() -> None:
    """Delete a saved order only after user confirmation."""
    orders = _load_saved_orders()
    if orders is None:
        return
    if not orders:
        print("\n\tNo saved orders found.")
        return
    selected = _select_saved_order(orders, "Select an order to delete:")
    if selected is None:
        return
    _print_saved_invoice(selected)
    invoice_num = selected["invoice_num"]
    confirmation = get_validated_input(
        f"Delete order {invoice_num}? (y/n)",
        validator=lambda value: value in {"y", "n"},
        invalid_message="Please enter 'y' or 'n'.",
        normalize=str.lower,
    )
    if confirmation == "n":
        print("\n\tDeletion canceled.")
        return
    try:
        delete_order(invoice_num)
    except (OSError, ValueError, KeyError) as exc:
        print(f"\n\tUnable to delete order {invoice_num}: {exc}")
        return
    print(f"\n\tOrder {invoice_num} has been deleted.")
