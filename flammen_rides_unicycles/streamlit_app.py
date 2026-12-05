"""Streamlit web interface for the Flammen Rides unicycle configurator."""

import hmac

import streamlit as st

from configurator import (
    _compatible_clamps,
    _compatible_rims,
    _compatible_saddles,
    _compatible_seat_posts,
    _compatible_tires,
    _frame_seatpost_diameter,
)
from checkout import format_invoice
from dictionaries import get_catalog
from order_management import _edit_conflicts
from order_storage import (
    create_order,
    delete_order,
    generate_invoice_number,
    read_orders,
    update_order,
)
from pos_defaults import (
    EMAIL_PATTERN,
    SHIPPING_METHODS,
    US_STATE_CODES,
    ZIP_CODE_PATTERN,
)
from pricing import (
    PricingUnavailable, financials_for, has_complete_starter, load_prices,
    quote_build, unchanged_build,
)

st.set_page_config(page_title="Flammen Rides Unicycles", page_icon="🚲", layout="wide")

try:
    catalog = get_catalog()
except RuntimeError as error:
    st.error(str(error))
    st.stop()

UNICYCLE_BRANDS = catalog["UNICYCLE_BRANDS"]
SADDLE_OPTIONS = catalog["SADDLE_OPTIONS"]
SEAT_POST_OPTIONS = catalog["SEAT_POST_OPTIONS"]
CLAMP_STYLES = catalog["CLAMP_STYLES"]
RIM_OPTIONS = catalog["RIM_OPTIONS"]
CRANK_OPTIONS = catalog["CRANK_OPTIONS"]
PEDAL_OPTIONS = catalog["PEDAL_OPTIONS"]
BRAKE_OPTIONS = catalog["BRAKE_OPTIONS"]
AVAILABLE_RIM_COLORS = catalog["AVAILABLE_RIM_COLORS"]
SADDLE_CUSHION_COLORS = catalog["SADDLE_CUSHION_COLORS"]
SADDLE_LEATHER_COLORS = catalog["SADDLE_LEATHER_COLORS"]
CLAMP_COLORS = catalog["CLAMP_COLORS"]


def _option_index(options, value):
    """Return a saved option's index, or the first option when it is unavailable."""
    try:
        return options.index(value)
    except ValueError:
        return 0


def _save_build(section):
    st.session_state["draft_order"] = {
        **st.session_state.get("draft_order", {}),
        **section,
    }


def _mark_draft_started():
    st.session_state["draft_started"] = True


def _render_frame_step(draft):
    st.header("Choose your frame and tire")
    st.caption("Start with a frame. Tire choices will be limited to its wheel size.")
    if not st.session_state.get("editing_original"):
        try:
            pricing_ready = has_complete_starter(load_prices())
        except PricingUnavailable as error:
            st.error(f"Pricing is unavailable: {error}")
        else:
            if not pricing_ready:
                st.warning(
                    "Pricing is being verified. New build checkout is currently unavailable."
                )

    try:
        available_models = {
            brand: [
                model
                for model in models
                if _compatible_saddles(_frame_seatpost_diameter(brand, model))
            ]
            for brand, models in UNICYCLE_BRANDS.items()
        }
    except (KeyError, ValueError) as error:
        st.error(f"Cannot load frame compatibility: {error}")
        st.stop()
    brands = [brand for brand, models in available_models.items() if models]
    if not brands:
        st.error("No frames have a compatible saddle and seatpost.")
        st.stop()
    frame_brand = st.selectbox(
        "Frame brand",
        brands,
        index=_option_index(brands, draft.get("frame_brand")),
        key="frame_brand",
        on_change=_mark_draft_started,
    )
    models = UNICYCLE_BRANDS[frame_brand]
    model_names = available_models[frame_brand]
    selected_model = st.selectbox(
        "Model",
        model_names,
        format_func=lambda model: (f"{model} ({models[model]['wheel_size']} wheel)"),
        index=_option_index(model_names, draft.get("selected_model")),
        key=f"model_{frame_brand}",
        on_change=_mark_draft_started,
    )
    wheel_size = models[selected_model]["wheel_size"]
    model_specs = models[selected_model]
    if model_specs.get("configuration_note"):
        st.warning(model_specs["configuration_note"])
    compatible_tires = _compatible_tires(wheel_size, model_specs)
    if not compatible_tires:
        st.error(f"No tires are available for wheel size {wheel_size}.")
        st.stop()

    saved_tire = draft.get("tire", "")
    selected_tire = saved_tire or model_specs.get("default_tire", "")
    if saved_tire and not any(
        saved_tire == f"{brand} {size}"
        for brand, sizes in compatible_tires.items()
        for size in sizes
    ):
        st.warning("The previous tire does not fit this wheel. Choose a replacement.")
    saved_tire_brand = next(
        (brand for brand in compatible_tires if selected_tire.startswith(f"{brand} ")),
        None,
    )
    saved_tire_size = (
        selected_tire[len(saved_tire_brand) + 1 :]
        if saved_tire_brand is not None
        else None
    )

    col1, col2 = st.columns(2)
    with col1:
        tire_brands = list(compatible_tires)
        tire_brand = st.selectbox(
            "Tire brand",
            tire_brands,
            index=_option_index(tire_brands, saved_tire_brand),
            key=f"tire_brand_{frame_brand}_{selected_model}",
            on_change=_mark_draft_started,
        )
    with col2:
        tire_sizes = compatible_tires[tire_brand]
        tire_size = st.selectbox(
            "Tire size",
            tire_sizes,
            index=_option_index(tire_sizes, saved_tire_size),
            key=f"tire_size_{frame_brand}_{selected_model}_{tire_brand}",
            on_change=_mark_draft_started,
        )

    return {
        "frame_brand": frame_brand,
        "selected_model": selected_model,
        "wheel_size": wheel_size,
        "tire": f"{tire_brand} {tire_size}",
    }


def _render_saddle_step(draft):
    st.header("Choose your saddle and seatpost")
    st.caption(
        f"Build for {draft['selected_model']} ({draft['wheel_size']}). "
        "Seatpost choices reflect frame and saddle compatibility."
    )

    frame_diameter = _frame_seatpost_diameter(
        draft["frame_brand"], draft["selected_model"]
    )
    model_specs = UNICYCLE_BRANDS[draft["frame_brand"]][draft["selected_model"]]
    assigned_saddle = model_specs.get("default_saddle", {})
    assigned_post = model_specs.get("default_seat_post", {})
    saved_saddle = draft.get("saddle", {})
    saved_post = draft.get("seat_post", {})
    col1, col2 = st.columns(2)
    with col1:
        saddle_names = _compatible_saddles(frame_diameter)
        if not saddle_names:
            st.error("No saddles have a compatible seatpost for this frame.")
            st.stop()
        if saved_saddle and saved_saddle.get("saddle_name") not in saddle_names:
            st.warning(
                "The previous saddle is incompatible with this frame. Choose a replacement."
            )
        saddle_name = st.selectbox(
            "Saddle",
            saddle_names,
            index=_option_index(
                saddle_names,
                saved_saddle.get("saddle_name", assigned_saddle.get("saddle_name")),
            ),
        )
        saddle_specs = SADDLE_OPTIONS[saddle_name]
        cushion_widths = saddle_specs["cushion_widths"]
        saddle_width = st.selectbox(
            "Cushion width",
            cushion_widths,
            index=_option_index(
                cushion_widths,
                saved_saddle.get(
                    "width",
                    assigned_saddle.get("width")
                    if saddle_name == assigned_saddle.get("saddle_name")
                    else None,
                ),
            ),
        )
        cushion_color = st.selectbox(
            "Cushion color",
            SADDLE_CUSHION_COLORS,
            index=_option_index(
                SADDLE_CUSHION_COLORS,
                saved_saddle.get(
                    "cushion_color",
                    assigned_saddle.get("cushion_color")
                    if saddle_name == assigned_saddle.get("saddle_name")
                    else None,
                ),
            ),
        )
        leather_color = "N/A"
        if saddle_specs.get("handle_leather_option", False):
            saved_leather = saved_saddle.get("leather_color", "N/A")
            customize_leather = st.checkbox(
                "Add custom handle leather",
                value=saved_leather != "N/A",
            )
            if customize_leather:
                leather_color = st.selectbox(
                    "Handle leather color",
                    SADDLE_LEATHER_COLORS,
                    index=_option_index(SADDLE_LEATHER_COLORS, saved_leather),
                )

    compatible_posts = _compatible_seat_posts(
        frame_diameter, saddle_specs.get("mount_style", "Standard")
    )
    if not compatible_posts:
        st.error(f"No compatible seatposts are available for {draft['frame_brand']}.")
        st.stop()

    with col2:
        if saved_post and saved_post.get("post_model") not in compatible_posts:
            st.warning("The previous seatpost is incompatible. Choose a replacement.")
        post_name = st.selectbox(
            "Seatpost",
            compatible_posts,
            index=_option_index(
                compatible_posts, saved_post.get("post_model", assigned_post.get("post_model"))
            ),
        )
        post_specs = SEAT_POST_OPTIONS[post_name]
        post_lengths = post_specs.get("lengths_mm", [300])
        post_length = st.selectbox(
            "Seatpost length (mm)",
            post_lengths,
            index=_option_index(
                post_lengths, saved_post.get(
                    "length_mm",
                    assigned_post.get("length_mm")
                    if post_name == assigned_post.get("post_model") else None,
                )
            ),
        )
        clamp_names = _compatible_clamps(model_specs)
        if saved_post.get("clamp_style") and saved_post["clamp_style"] not in clamp_names:
            st.warning("The previous clamp is incompatible. Choose a replacement.")
        clamp_name = st.selectbox(
            "Seatpost clamp",
            clamp_names,
            index=_option_index(
                clamp_names, saved_post.get("clamp_style", assigned_post.get("clamp_style"))
            ),
        )
        clamp_color = "Standard Black"
        if CLAMP_STYLES[clamp_name].get("color_customizable", False):
            clamp_color = st.selectbox(
                "Clamp color",
                CLAMP_COLORS,
                index=_option_index(
                    CLAMP_COLORS, saved_post.get(
                        "clamp_color",
                        assigned_post.get("clamp_color")
                        if clamp_name == assigned_post.get("clamp_style") else None,
                    )
                ),
            )

    return {
        "saddle": {
            "saddle_name": saddle_name,
            "mount_style": saddle_specs.get("mount_style", "Standard"),
            "width": saddle_width,
            "cushion_color": cushion_color,
            "leather_color": leather_color,
        },
        "seat_post": {
            "post_model": post_name,
            "diameter_mm": post_specs.get("diameter_mm"),
            "length_mm": post_length,
            "clamp_style": clamp_name,
            "clamp_color": clamp_color,
        },
    }


def _render_drivetrain_step(draft):
    st.header("Choose your rim, drivetrain, and brakes")
    st.caption(f"Component options are based on your {draft['wheel_size']} frame.")

    saved_rim = draft.get("rim", {})
    saved_cranks = draft.get("cranks", {})
    saved_pedals = draft.get("pedals", {})
    saved_brakes = draft.get("brakes", {})
    model_specs = UNICYCLE_BRANDS[draft["frame_brand"]][draft["selected_model"]]

    compatible_rims = _compatible_rims(draft["wheel_size"], model_specs)
    if not compatible_rims:
        st.error(f"No rims are available for wheel size {draft['wheel_size']}.")
        st.stop()

    col1, col2 = st.columns(2)
    with col1:
        if saved_rim and saved_rim.get("rim_model") not in compatible_rims:
            st.warning(
                "The previous rim does not fit this wheel. Choose a replacement."
            )
        rim_name = st.selectbox(
            "Rim",
            compatible_rims,
            index=_option_index(
                compatible_rims,
                saved_rim.get("rim_model", model_specs.get("default_rim")),
            ),
        )
        rim_color = st.selectbox(
            "Rim color",
            AVAILABLE_RIM_COLORS,
            index=_option_index(
                AVAILABLE_RIM_COLORS,
                saved_rim.get(
                    "rim_color",
                    model_specs.get("default_rim_color")
                    if rim_name == model_specs.get("default_rim") else None,
                ),
            ),
        )
        rim_specs = RIM_OPTIONS[rim_name]

        crank_names = list(CRANK_OPTIONS)
        assigned_cranks = model_specs.get("default_cranks", {})
        crank_name = st.selectbox(
            "Crank model",
            crank_names,
            index=_option_index(
                crank_names,
                saved_cranks.get("crank_model", assigned_cranks.get("crank_model")),
            ),
        )
        crank_specs = CRANK_OPTIONS[crank_name]
        crank_lengths = crank_specs.get("lengths", ["125mm"])
        crank_length = st.selectbox(
            "Crank length",
            crank_lengths,
            index=_option_index(
                crank_lengths,
                saved_cranks.get(
                    "length",
                    assigned_cranks.get("length")
                    if crank_name == assigned_cranks.get("crank_model")
                    else None,
                ),
            ),
        )
        crank_colors = crank_specs.get("available_colors", ["Black"])
        crank_color = st.selectbox(
            "Crank color",
            crank_colors,
            index=_option_index(
                crank_colors,
                saved_cranks.get(
                    "color",
                    assigned_cranks.get("color")
                    if crank_name == assigned_cranks.get("crank_model")
                    else None,
                ),
            ),
        )

    with col2:
        pedal_brands = list(PEDAL_OPTIONS)
        pedal_brand = st.selectbox(
            "Pedal brand",
            pedal_brands,
            index=_option_index(
                pedal_brands,
                saved_pedals.get("pedal_brand", model_specs.get("default_pedal")),
            ),
        )
        pedal_specs = PEDAL_OPTIONS[pedal_brand]
        pedal_colors = pedal_specs.get("available_colors", ["Black"])
        pedal_color = st.selectbox(
            "Pedal color",
            pedal_colors,
            index=_option_index(
                pedal_colors,
                saved_pedals.get(
                    "color", model_specs.get("default_pedal_color")
                    if pedal_brand == model_specs.get("default_pedal") else None,
                ),
            ),
        )

        brake_data = {
            "brakes_installed": False,
            "brake_model": "None",
            "type": "N/A",
            "rotor_diameter_mm": "N/A",
        }
        brakes_installed = False
        if model_specs.get("disc_brakes_supported", True):
            brakes_installed = st.checkbox(
                "Install brakes",
                value=saved_brakes.get("brakes_installed", model_specs.get("default_brakes_installed", True)),
            )
        else:
            st.info("This frame does not support disc brakes.")
            if saved_brakes.get("brakes_installed"):
                st.warning("The previous brakes cannot be installed on this frame.")

        if brakes_installed:
            brake_names = list(BRAKE_OPTIONS)
            assigned_brake = model_specs.get("default_brake", {})
            brake_name = st.selectbox(
                "Brake system",
                brake_names,
                index=_option_index(
                    brake_names,
                    saved_brakes.get("brake_model", assigned_brake.get("brake_model")),
                ),
            )
            brake_specs = BRAKE_OPTIONS[brake_name]
            supported_rotors = brake_specs.get("supported_rotors_mm", [])
            rotor_size = "N/A"
            if supported_rotors:
                default_rotor = saved_brakes.get(
                    "rotor_diameter_mm",
                    assigned_brake.get("rotor_diameter_mm")
                    if brake_name == assigned_brake.get("brake_model")
                    else brake_specs.get("default_rotor_mm"),
                )
                if default_rotor not in supported_rotors:
                    default_rotor = brake_specs.get("default_rotor_mm")
                rotor_size = st.selectbox(
                    "Rotor size (mm)",
                    supported_rotors,
                    index=_option_index(supported_rotors, default_rotor),
                )
                if (
                    brake_name == assigned_brake.get("brake_model")
                    and rotor_size == assigned_brake.get("rotor_diameter_mm")
                ):
                    st.caption(
                        f"Assigned default rotor: {assigned_brake['rotor_model']}. "
                        "Verify hub and mounting adapter fit before installation."
                    )
            brake_data = {
                "brakes_installed": True,
                "brake_model": brake_name,
                "type": brake_specs.get("type", "Hydraulic Disc"),
                "rotor_diameter_mm": rotor_size,
            }

    return {
        "rim": {
            "rim_model": rim_name,
            "rim_color": rim_color,
            "width_mm": rim_specs.get("width_mm", "Standard"),
            "construction": rim_specs.get("construction", "double-wall"),
        },
        "cranks": {
            "crank_model": crank_name,
            "interface": crank_specs.get("interface", "Standard"),
            "length": crank_length,
            "color": crank_color,
        },
        "pedals": {
            "pedal_brand": pedal_brand,
            "material": pedal_specs.get("material", "Plastic platform"),
            "pins": pedal_specs.get("pins", "Molded studs"),
            "color": pedal_color,
        },
        "brakes": brake_data,
    }


def _build_price(order_data):
    original = st.session_state.get("editing_original")
    if original is not None and unchanged_build(order_data, original):
        financials = financials_for(
            {**order_data, "shipping": {"shipping_cost": 0}}, original=original
        )
        return None, financials, True
    quote = quote_build(order_data)
    financials = financials_for(
        {**order_data, "shipping": {"shipping_cost": 0}}, quote=quote
    )
    return quote, financials, False


def _render_build_review(order_data):
    st.header("Review your build")
    st.caption(
        "Billing and shipping details come after you confirm this configuration."
    )
    try:
        conflicts = _edit_conflicts(
            order_data, order_data["brakes"]["brakes_installed"]
        )
    except (KeyError, ValueError) as error:
        st.error(f"Cannot validate this build: {error}")
        return
    for section, reason in conflicts:
        st.error(f"{section}: {reason}. Return to the relevant step to correct it.")
    if order_data["brakes"]["brakes_installed"] and not UNICYCLE_BRANDS[
        order_data["frame_brand"]
    ][order_data["selected_model"]].get("disc_brakes_supported", True):
        st.error("This frame does not support the selected brakes.")
        conflicts.append(("Brakes", "unsupported frame"))
    st.markdown(
        f"**Frame:** {order_data['frame_brand']} — {order_data['selected_model']} "
        f"({order_data['wheel_size']})"
    )
    st.markdown(f"**Tire:** {order_data['tire']}")

    with st.expander("Component details", expanded=True):
        saddle = order_data["saddle"]
        post = order_data["seat_post"]
        rim = order_data["rim"]
        cranks = order_data["cranks"]
        pedals = order_data["pedals"]
        brakes = order_data["brakes"]
        st.write(
            f"**Saddle:** {saddle['saddle_name']} — {saddle['width']} cushion, "
            f"{saddle['cushion_color']} (handle leather: {saddle['leather_color']})"
        )
        st.write(
            f"**Seatpost:** {post['post_model']}, {post['length_mm']} mm — "
            f"{post['clamp_style']} ({post['clamp_color']})"
        )
        st.write(f"**Rim:** {rim['rim_model']} — {rim['rim_color']}")
        st.write(
            f"**Cranks:** {cranks['crank_model']} — {cranks['length']}, "
            f"{cranks['color']}"
        )
        st.write(
            f"**Pedals:** {pedals['pedal_brand']} — {pedals['color']} "
            f"({pedals['material']})"
        )
        brake_summary = (
            f"{brakes['brake_model']} ({brakes['rotor_diameter_mm']} mm rotor)"
            if brakes["brakes_installed"]
            else "Not installed"
        )
        st.write(f"**Brakes:** {brake_summary}")

    try:
        quote, financials, historical = _build_price(order_data)
    except PricingUnavailable as error:
        st.warning(f"Price unavailable: {error} Checkout is unavailable until pricing is verified.")
        price_available = False
    else:
        price_available = True
        price_col1, price_col2 = st.columns(2)
        price_col1.metric("Build subtotal", f"${financials['subtotal']:.2f}")
        price_col2.metric(
            "Estimated total before shipping", f"${financials['total_cost']:.2f}"
        )
        if quote is None:
            st.caption("This unchanged build retains its saved subtotal and tax.")
        else:
            with st.expander("Price breakdown"):
                for label, amount in quote["lines"].items():
                    st.write(f"{label}: ${amount / 100:.2f}")
            if st.session_state.get("editing_original"):
                st.warning("Changing the build reprices it at current approved reference prices.")
        st.caption("Shipping is selected during checkout and added to the final invoice.")

    edit_cols = st.columns(3)
    edit_steps = (
        ("Edit frame & tire", "frame"),
        ("Edit saddle & seatpost", "saddle"),
        ("Edit rim & drivetrain", "drivetrain"),
    )
    for column, (label, step) in zip(edit_cols, edit_steps):
        if column.button(label):
            st.session_state["flow_step"] = step
            st.rerun()

    if st.button(
        "Confirm build and continue to billing & shipping",
        type="primary",
        disabled=bool(conflicts) or not price_available,
    ):
        st.session_state["flow_step"] = "checkout"
        st.rerun()


def _checkout_errors(billing, shipping):
    errors = []
    if not billing["full_name"]:
        errors.append("Enter the billing name.")
    if not EMAIL_PATTERN.fullmatch(billing["email"]):
        errors.append("Enter a valid email address.")
    if not billing["address"] or not billing["city"]:
        errors.append("Enter the billing street address and city.")
    if billing["state"] not in US_STATE_CODES:
        errors.append("Enter a valid two-letter billing state code.")
    if not ZIP_CODE_PATTERN.fullmatch(billing["zip_code"]):
        errors.append("Enter a valid billing ZIP code.")
    if any(not value for value in shipping["destination"].values()):
        errors.append("Complete all shipping address fields.")
    if shipping["destination"]["state"] not in US_STATE_CODES:
        errors.append("Enter a valid two-letter shipping state code.")
    if not ZIP_CODE_PATTERN.fullmatch(shipping["destination"]["zip_code"]):
        errors.append("Enter a valid shipping ZIP code.")
    return errors


def _remember_separate_shipping():
    if st.session_state["same_as_billing"]:
        st.session_state["separate_shipping_destination"] = {
            field: st.session_state.get(key, "")
            for field, key in (
                ("full_name", "shipping_name"),
                ("address", "shipping_address"),
                ("city", "shipping_city"),
                ("state", "shipping_state"),
                ("zip_code", "shipping_zip"),
            )
        }


def _render_checkout(order_data):
    checkout_draft = st.session_state.get("checkout_draft", {})
    saved_billing = checkout_draft.get("billing", {})
    saved_destination = st.session_state.get(
        "separate_shipping_destination",
        checkout_draft.get("separate_destination", checkout_draft.get("destination", {})),
    )

    st.header("Billing and shipping")
    st.caption("Your build is confirmed. Complete these details to place the order.")
    st.markdown(
        f"**Confirmed build:** {order_data['frame_brand']} — "
        f"{order_data['selected_model']} ({order_data['wheel_size']})"
    )

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Billing information")
        billing = {
            "full_name": st.text_input(
                "Full name",
                value=saved_billing.get("full_name", ""),
                key="billing_name",
            ).strip(),
            "email": st.text_input(
                "Email",
                value=saved_billing.get("email", ""),
                key="billing_email",
            ).strip(),
            "address": st.text_input(
                "Street address",
                value=saved_billing.get("address", ""),
                key="billing_address",
            ).strip(),
            "city": st.text_input(
                "City",
                value=saved_billing.get("city", ""),
                key="billing_city",
            ).strip(),
            "state": st.text_input(
                "State (2-letter code)",
                value=saved_billing.get("state", ""),
                max_chars=2,
                key="billing_state",
            )
            .strip()
            .upper(),
            "zip_code": st.text_input(
                "ZIP code",
                value=saved_billing.get("zip_code", ""),
                key="billing_zip",
            ).strip(),
        }
        payment_methods = ["Credit Card", "PayPal", "Apple Pay"]
        payment_method = st.selectbox(
            "Payment method",
            payment_methods,
            index=_option_index(
                payment_methods,
                checkout_draft.get("payment_method"),
            ),
            help="This prototype records your selection but does not process payments.",
            key="payment_method",
        )
        billing["payment_method"] = payment_method

    with col2:
        st.subheader("Shipping information")
        same_as_billing = st.checkbox(
            "Use billing address for shipping",
            value=checkout_draft.get("same_as_billing", True),
            key="same_as_billing",
            on_change=_remember_separate_shipping,
        )
        if same_as_billing:
            destination = {
                "full_name": billing["full_name"],
                "address": billing["address"],
                "city": billing["city"],
                "state": billing["state"],
                "zip_code": billing["zip_code"],
            }
        else:
            destination = {
                "full_name": st.text_input(
                    "Recipient full name",
                    value=saved_destination.get("full_name", ""),
                    key="shipping_name",
                ).strip(),
                "address": st.text_input(
                    "Shipping street address",
                    value=saved_destination.get("address", ""),
                    key="shipping_address",
                ).strip(),
                "city": st.text_input(
                    "Shipping city",
                    value=saved_destination.get("city", ""),
                    key="shipping_city",
                ).strip(),
                "state": st.text_input(
                    "Shipping state (2-letter code)",
                    value=saved_destination.get("state", ""),
                    max_chars=2,
                    key="shipping_state",
                )
                .strip()
                .upper(),
                "zip_code": st.text_input(
                    "Shipping ZIP code",
                    value=saved_destination.get("zip_code", ""),
                    key="shipping_zip",
                ).strip(),
            }

        shipping_choices = list(SHIPPING_METHODS)
        shipping_choice = st.selectbox(
            "Shipping method",
            shipping_choices,
            index=_option_index(
                shipping_choices,
                checkout_draft.get("shipping_choice"),
            ),
            format_func=lambda choice: (
                f"{SHIPPING_METHODS[choice]['name']} — "
                f"${SHIPPING_METHODS[choice]['cost']:.2f} "
                f"({SHIPPING_METHODS[choice]['days']})"
            ),
            key="shipping_choice",
        )

    shipping_specs = SHIPPING_METHODS[shipping_choice]
    shipping = {
        "destination": destination,
        "method_name": shipping_specs["name"],
        "shipping_cost": shipping_specs["cost"],
        "delivery_estimate": shipping_specs["days"],
    }
    order_data = {
        **order_data,
        "billing": billing,
        "shipping": shipping,
    }
    try:
        quote, _, historical = _build_price(order_data)
        financials = financials_for(
            order_data, quote=quote,
            original=st.session_state.get("editing_original") if historical else None,
        )
    except PricingUnavailable as error:
        st.error(f"Price unavailable: {error} Return to the build to make changes.")
        if st.button("Edit build"):
            st.session_state["flow_step"] = "review"
            st.rerun()
        return
    breakdown = (
        quote["lines"] if quote is not None
        else st.session_state["editing_original"].get("pricing_breakdown")
    )
    order_data["pricing_version"] = 1
    order_data["pricing_breakdown"] = breakdown
    tax_amount = financials["tax_amount"]
    total_cost = financials["total_cost"]

    st.subheader("Final order review")
    price_col1, price_col2, price_col3 = st.columns(3)
    price_col1.metric("Build subtotal", f"${financials['subtotal']:.2f}")
    price_col2.metric("Estimated tax (8%)", f"${tax_amount:.2f}")
    price_col3.metric("Total with shipping", f"${total_cost:.2f}")
    st.code(
        format_invoice(
            order_data, "PREVIEW", financials["subtotal"], tax_amount, total_cost,
            price_breakdown=breakdown,
        ),
        language=None,
    )

    editing_invoice = st.session_state.get("editing_invoice")
    confirmed = st.checkbox(
        "I have reviewed the order and want to save the changes."
        if editing_invoice
        else "I have reviewed the order and want to submit it."
    )
    edit_col, submit_col = st.columns(2)
    with edit_col:
        edit_build = st.button("Edit build")
    with submit_col:
        submit_order = st.button(
            "Save order changes" if editing_invoice else "Submit order",
            type="primary",
        )

    if edit_build:
        separate_destination = saved_destination if same_as_billing else destination
        st.session_state["separate_shipping_destination"] = separate_destination
        st.session_state["checkout_draft"] = {
            "billing": billing,
            "destination": destination,
            "separate_destination": separate_destination,
            "same_as_billing": same_as_billing,
            "payment_method": payment_method,
            "shipping_choice": shipping_choice,
        }
        st.session_state["flow_step"] = "review"
        st.rerun()

    if submit_order:
        errors = _checkout_errors(billing, shipping)
        if errors:
            st.error(
                "Please fix the following before submitting:\n\n- "
                + "\n- ".join(errors)
            )
        elif not confirmed:
            st.warning("Review the invoice and confirm the order before submitting.")
        else:
            try:
                if editing_invoice:
                    original_order = st.session_state["editing_original"]
                    current_order = next(
                        (
                            order
                            for order in read_orders()
                            if order["invoice_num"] == editing_invoice
                        ),
                        None,
                    )
                    if current_order != original_order:
                        raise ValueError(
                            "This order changed or was deleted since editing began. "
                            "Cancel the edit and reload it before saving."
                        )
                    invoice_num = editing_invoice
                    update_order(invoice_num, {**order_data, "financials": financials})
                else:
                    invoice_num = generate_invoice_number()
                    create_order(
                        {
                            "invoice_num": invoice_num,
                            **order_data,
                            "financials": financials,
                        }
                    )
            except (OSError, ValueError, KeyError) as error:
                st.error(f"Could not save the order: {error}")
            else:
                st.session_state["submitted_invoice"] = format_invoice(
                    order_data,
                    invoice_num,
                    financials["subtotal"],
                    tax_amount,
                    total_cost,
                    price_breakdown=breakdown,
                )
                st.session_state["submitted_invoice_num"] = invoice_num
                st.session_state["submission_message"] = (
                    "updated" if editing_invoice else "submitted"
                )
                st.session_state.pop("editing_invoice", None)
                st.session_state.pop("editing_original", None)
                st.session_state["flow_step"] = "submitted"
                st.rerun()


def _clear_order_draft():
    for key in (
        "flow_step",
        "draft_order",
        "draft_started",
        "checkout_draft",
        "separate_shipping_destination",
        "editing_invoice",
        "editing_original",
        "pending_page",
        "pending_order_action",
        "submitted_invoice",
        "submitted_invoice_num",
        "submission_message",
    ):
        st.session_state.pop(key, None)
    for key in list(st.session_state):
        if key == "frame_brand" or key.startswith(
            ("model_", "tire_brand_", "tire_size_")
        ):
            st.session_state.pop(key, None)


def _has_order_draft():
    return bool(
        st.session_state.get("draft_started")
        or st.session_state.get("draft_order")
        or st.session_state.get("editing_invoice")
    ) and st.session_state.get("flow_step") != "submitted"


def _change_page():
    requested_page = st.session_state["app_page"]
    current_page = st.session_state["current_page"]
    st.session_state.pop("pending_order_action", None)
    if _has_order_draft():
        st.session_state["pending_page"] = requested_page
        st.session_state["app_page"] = current_page
    else:
        _clear_order_draft()
        st.session_state["current_page"] = requested_page


def _keep_editing():
    st.session_state.pop("pending_page", None)
    st.session_state.pop("pending_order_action", None)


def _discard_and_switch():
    page = st.session_state.pop("pending_page")
    _clear_order_draft()
    st.session_state["current_page"] = page
    st.session_state["app_page"] = page


def _finish_order_action(action):
    if action == "sign_out":
        st.session_state["admin_authenticated"] = False
        st.session_state.pop("admin_login_failed", None)
    _clear_order_draft()


def _request_order_action(action):
    st.session_state.pop("pending_page", None)
    if _has_order_draft():
        st.session_state["pending_order_action"] = action
    else:
        _finish_order_action(action)


def _discard_and_continue():
    action = st.session_state.pop("pending_order_action")
    _finish_order_action(action)


def _check_admin_password():
    entered = st.session_state.pop("admin_password_input", "")
    configured = st.secrets["admin_password"]
    st.session_state["admin_authenticated"] = hmac.compare_digest(
        entered.encode("utf-8"), configured.encode("utf-8")
    )
    st.session_state["admin_login_failed"] = not st.session_state["admin_authenticated"]


def _render_order_management():
    st.header("Manage saved orders")
    try:
        password = st.secrets["admin_password"]
    except (FileNotFoundError, KeyError):
        st.error(
            "Order management is unavailable: configure the admin_password Streamlit secret."
        )
        return
    if not isinstance(password, str) or not password.strip():
        st.error(
            "Order management is unavailable: admin_password must be a non-empty string."
        )
        return

    if not st.session_state.get("admin_authenticated", False):
        with st.form("admin_login", clear_on_submit=True):
            st.text_input(
                "Administrator password", type="password", key="admin_password_input"
            )
            st.form_submit_button("Sign in", on_click=_check_admin_password)
        if st.session_state.get("admin_login_failed", False):
            st.error("Incorrect administrator password.")
        return

    st.sidebar.button("Sign out", on_click=_request_order_action, args=("sign_out",))

    if (
        st.session_state.get("editing_invoice")
        or st.session_state.get("flow_step") == "submitted"
    ):
        st.sidebar.button(
            "Return to saved orders",
            on_click=_request_order_action,
            args=("return_to_orders",),
        )
        return True

    message = st.session_state.pop("order_management_message", None)
    if message:
        st.success(message)
    try:
        orders = read_orders()
    except (OSError, ValueError) as error:
        st.error(f"Could not load saved orders: {error}")
        return
    if not orders:
        st.info("There are no saved orders.")
        return
    order_ids = [order["invoice_num"] for order in orders]
    invoice_num = st.selectbox("Select an order", order_ids)
    if invoice_num is None:
        st.error("Select an order to continue.")
        return
    order = next(item for item in orders if item["invoice_num"] == invoice_num)
    financials = order.get("financials")
    if financials and all(
        key in financials for key in ("subtotal", "tax_amount", "total_cost")
    ):
        st.code(
            format_invoice(
                order,
                invoice_num,
                financials["subtotal"],
                financials["tax_amount"],
                financials["total_cost"],
                price_breakdown=order.get("pricing_breakdown"),
            ),
            language=None,
        )
    else:
        st.error("This saved order has no complete financial snapshot.")
    with st.expander("Full order details"):
        st.json(order)
    edit_col, delete_col = st.columns(2)
    if edit_col.button("Edit selected order"):
        draft = {
            key: value
            for key, value in order.items()
            if key not in {"invoice_num", "financials"}
        }
        billing = draft.get("billing", {})
        shipping = draft.get("shipping", {})
        destination = shipping.get("destination", {})
        address_fields = ("full_name", "address", "city", "state", "zip_code")
        same_as_billing = all(
            destination.get(key) == billing.get(key) for key in address_fields
        )
        shipping_choice = next(
            (
                key
                for key, spec in SHIPPING_METHODS.items()
                if spec["name"] == shipping.get("method_name")
            ),
            None,
        )
        if shipping_choice is None:
            st.error(
                "The order's shipping method is no longer available; it cannot be edited."
            )
            return
        st.session_state["draft_order"] = draft
        st.session_state["editing_invoice"] = invoice_num
        st.session_state["editing_original"] = order
        st.session_state["checkout_draft"] = {
            "billing": billing,
            "destination": destination,
            "same_as_billing": same_as_billing,
            "payment_method": billing.get("payment_method"),
            "shipping_choice": shipping_choice,
        }
        st.session_state["flow_step"] = "frame"
        st.rerun()
    with delete_col:
        confirmed_delete = st.checkbox(
            "Confirm deletion", key=f"delete_confirm_{invoice_num}"
        )
        if st.button("Delete selected order", disabled=not confirmed_delete):
            try:
                delete_order(invoice_num)
            except (OSError, ValueError, KeyError) as error:
                st.error(f"Could not delete the order: {error}")
            else:
                st.session_state["order_management_message"] = (
                    f"Order {invoice_num} was deleted."
                )
                st.rerun()


st.markdown(
    """
    <style>
    .st-key-brand_header {
        background: linear-gradient(120deg, #69354d, #723b2a, #3e5548);
        border-radius: 16px;
        padding: 1.5rem 2rem;
        border-left: 6px solid #d38aa0;
    }
    .st-key-brand_header h1 {
        color: #fffaf1;
        padding-top: 0;
    }
    .st-key-brand_header [data-testid="stCaptionContainer"] {
        color: #e2e8de;
        opacity: 1;
    }
    .st-key-brand_header .brand-kicker {
        color: #ffcd9b;
        font-size: 0.75rem;
        font-weight: 700;
        letter-spacing: 0.15em;
        text-transform: uppercase;
    }
    [data-testid="stBaseButton-primary"]:not(:disabled) {
        color: #142f32;
    }
    [data-testid="stMetric"] {
        background: #294d48;
        color: #f6eee0;
        border: 1px solid #658176;
        border-radius: 12px;
        padding: 1rem;
    }
    @media (max-width: 640px) {
        .st-key-brand_header { padding: 1.25rem; }
        [data-testid="stHorizontalBlock"] { flex-wrap: wrap; }
        [data-testid="stColumn"] {
            flex: 1 1 100%;
            min-width: 100%;
        }
        [data-testid="stElementContainer"]:has(> [data-testid="stButton"]),
        [data-testid="stElementContainer"]:has(> [data-testid="stFormSubmitButton"]),
        [data-testid="stButton"],
        [data-testid="stFormSubmitButton"] {
            width: 100%;
        }
        [data-testid="stButton"] button,
        [data-testid="stFormSubmitButton"] button {
            width: 100%;
            min-height: 44px;
        }
        [data-testid="stCode"] pre,
        [data-testid="stCode"] code {
            white-space: pre-line !important;
            overflow-wrap: anywhere;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)
with st.container(key="brand_header"):
    st.markdown(
        '<div class="brand-kicker">The custom unicycle workshop</div>',
        unsafe_allow_html=True,
    )
    st.title("Flammen Rides Unicycles")
    st.caption(
        "Customize your build step by step. Billing and shipping are requested "
        "only after you confirm the build."
    )

st.session_state.setdefault("current_page", "Build a unicycle")
page = st.sidebar.radio(
    "Navigation",
    ["Build a unicycle", "Manage orders"],
    key="app_page",
    on_change=_change_page,
)
if st.session_state.get("pending_page"):
    st.sidebar.warning("Switching pages will discard your current order draft.")
    st.sidebar.button("Keep editing", on_click=_keep_editing)
    st.sidebar.button("Discard and switch", on_click=_discard_and_switch)
elif st.session_state.get("pending_order_action"):
    st.sidebar.warning("This action will discard your current order draft.")
    st.sidebar.button("Keep editing", on_click=_keep_editing)
    st.sidebar.button("Discard and continue", on_click=_discard_and_continue)
if page == "Manage orders" and not _render_order_management():
    st.stop()

flow_step = st.session_state.setdefault("flow_step", "frame")
if flow_step == "build":
    flow_step = "frame"
    st.session_state["flow_step"] = flow_step

if flow_step == "submitted":
    st.success(
        f"Order {st.session_state['submitted_invoice_num']} was "
        f"{st.session_state.get('submission_message', 'submitted')}."
    )
    st.code(st.session_state["submitted_invoice"], language=None)
    if page == "Build a unicycle" and st.button("Start another order", type="primary"):
        _clear_order_draft()
        st.rerun()
    st.stop()

steps = {
    "frame": ("1 of 5", 1),
    "saddle": ("2 of 5", 2),
    "drivetrain": ("3 of 5", 3),
    "review": ("4 of 5", 4),
    "checkout": ("5 of 5", 5),
}
if flow_step not in steps:
    st.error(f"Unknown order-flow step: {flow_step}")
    st.stop()
step_label, step_number = steps[flow_step]
st.caption(f"Step {step_label}")
st.progress(step_number / 5)

draft = st.session_state.get("draft_order", {})
if flow_step == "frame":
    section = _render_frame_step(draft)
    if st.button("Continue to saddle & seatpost", type="primary"):
        _save_build(section)
        st.session_state["flow_step"] = "saddle"
        st.rerun()
elif flow_step == "saddle":
    section = _render_saddle_step(draft)
    back_col, continue_col = st.columns(2)
    with back_col:
        back = st.button("Back to frame & tire")
    with continue_col:
        continue_to_drivetrain = st.button(
            "Continue to rim & drivetrain",
            type="primary",
        )
    if back:
        _save_build(section)
        st.session_state["flow_step"] = "frame"
        st.rerun()
    if continue_to_drivetrain:
        _save_build(section)
        st.session_state["flow_step"] = "drivetrain"
        st.rerun()
elif flow_step == "drivetrain":
    section = _render_drivetrain_step(draft)
    back_col, review_col = st.columns(2)
    with back_col:
        back = st.button("Back to saddle & seatpost")
    with review_col:
        review_build = st.button("Review build", type="primary")
    if back:
        _save_build(section)
        st.session_state["flow_step"] = "saddle"
        st.rerun()
    if review_build:
        _save_build(section)
        st.session_state["flow_step"] = "review"
        st.rerun()
elif flow_step == "review":
    _render_build_review(draft)
elif flow_step == "checkout":
    _render_checkout(draft)
