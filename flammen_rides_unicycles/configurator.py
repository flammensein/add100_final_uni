"""
-----------------------------------------------------------------------
ASSIGNMENT 13B: Python Portion of Final
Project: Flammen Rides Unicycles v4.0.0
Module: Component selection and compatibility checks
Entry point: main.py
-----------------------------------------------------------------------
"""

from __future__ import annotations

import math
from typing import Any

if __package__:
    from .dictionaries import get_catalog
    from .ui import get_menu_choice, get_text_choice, get_validated_input
else:
    from dictionaries import get_catalog
    from ui import get_menu_choice, get_text_choice, get_validated_input


def _select_brakes_enabled(brakes_supported: bool) -> bool:
    if not brakes_supported:
        print("\n\tℹ️ Disc brakes are not supported on this beginner frame model.")
        return False

    b_input = get_validated_input(
        "Add Disc Brakes to this configuration? (y/n)",
        validator=lambda value: value in {"y", "n"},
        invalid_message="Please enter 'y' or 'n'.",
        default="y",
        normalize=str.lower,
    )
    return b_input == "y"


def _frame_seatpost_diameter(frame_brand: str, selected_model: str) -> float:
    """Return a frame's validated seatpost diameter in millimeters."""
    UNICYCLE_BRANDS = get_catalog()["UNICYCLE_BRANDS"]
    diameter = UNICYCLE_BRANDS[frame_brand][selected_model].get("seatpost_diameter_mm")
    if (
        isinstance(diameter, bool)
        or not isinstance(diameter, (int, float))
        or not math.isfinite(diameter)
        or diameter <= 0
    ):
        raise ValueError(
            f"Frame {frame_brand} - {selected_model} must have a valid "
            "seatpost_diameter_mm in the catalog."
        )
    return float(diameter)


def model_opts() -> tuple[str, str, str, bool]:
    """Select a frame and brake preference.

    Return the brand, model, wheel size, and brake preference in that order.
    """
    UNICYCLE_BRANDS = get_catalog()["UNICYCLE_BRANDS"]
    print(f"\n\n")
    print(f"\t{'=' * 35:^35}")
    print(f"\t{'UNICYCLE MODEL & FRAME SELECTION':^35}")
    print(f"\t{'=' * 35:^35}")

    available_models = {
        brand: [
            model
            for model in models
            if _compatible_saddles(_frame_seatpost_diameter(brand, model))
        ]
        for brand, models in UNICYCLE_BRANDS.items()
    }
    if any(
        len(available_models[brand]) != len(models)
        for brand, models in UNICYCLE_BRANDS.items()
    ):
        print("\tℹ️ Frames without a compatible seatpost and saddle " "are not shown.")
    brand_names = [brand for brand, models in available_models.items() if models]
    if not brand_names:
        raise ValueError("No frames have a compatible seatpost and saddle.")
    selected_brand = get_menu_choice(
        "Available Unicycle Brands:",
        brand_names,
    )

    models_dict = UNICYCLE_BRANDS.get(selected_brand, {})
    model_names = available_models[selected_brand]
    selected_model = get_menu_choice(
        f"Available Models for {selected_brand}:",
        model_names,
        option_label=lambda model: (
            f"{model} (Wheel Size: {models_dict.get(model, {}).get('wheel_size', '24\"')})"
        ),
    )

    model_spec = models_dict.get(selected_model, {})
    brakes_yn = _select_brakes_enabled(model_spec.get("disc_brakes_supported", True))
    wheel_size = model_spec["wheel_size"]
    return selected_brand, selected_model, wheel_size, brakes_yn


def _compatible_tires(
    frame_wheel_size: str, model_specs: dict[str, Any] | None = None
) -> dict[str, list[str]]:
    TIRE_OPTIONS = get_catalog()["TIRE_OPTIONS"]
    tire_wheel_size = (model_specs or {}).get("tire_wheel_size", frame_wheel_size)
    compatible = {
        brand: matching
        for brand, sizes in TIRE_OPTIONS.items()
        if (
            matching := [
                size for size in sizes if f'{size.split()[0]}"' == tire_wheel_size
            ]
        )
    }
    for brand, sizes in (model_specs or {}).get("additional_tires", {}).items():
        for size in sizes:
            if f'{size.split()[0]}"' == tire_wheel_size:
                options = compatible.setdefault(brand, [])
                if size not in options:
                    options.append(size)
    return compatible


def tire_opts(frame_wheel_size: str, model_specs: dict[str, Any] | None = None) -> str:
    """Select a tire compatible with the frame's wheel size."""
    print(f"\n\n")
    print(f"\t{'=' * 35:^35}")
    print(f"\t{'TIRE SELECTION':^35}")
    print(f"\t{'=' * 35:^35}")

    # Filtering visits B brands and T tires: O(B + T), assuming bounded label lengths.
    compatible_sizes_by_brand = _compatible_tires(frame_wheel_size, model_specs)
    if not compatible_sizes_by_brand:
        raise ValueError(f"No tires are available for wheel size {frame_wheel_size}.")

    available_brands = list(compatible_sizes_by_brand)
    selected_brand = get_menu_choice(
        f"Available Tire Brands for {frame_wheel_size}:",
        available_brands,
    )

    available_sizes = compatible_sizes_by_brand[selected_brand]
    selected_tire_size = get_menu_choice(
        f"Available Sizes for {selected_brand}:",
        available_sizes,
    )

    selected_tire = f"{selected_brand} {selected_tire_size}"
    print(f"\n\t✅ Selected Tire: {selected_tire} (Fits {frame_wheel_size} wheel)")
    return selected_tire


def _compatible_seat_posts(
    frame_seatpost_diameter_mm: float,
    saddle_mount_style: str,
) -> list[str]:
    SEAT_POST_OPTIONS = get_catalog()["SEAT_POST_OPTIONS"]
    return [
        post_name
        for post_name, specs in SEAT_POST_OPTIONS.items()
        if specs.get("diameter_mm") == frame_seatpost_diameter_mm
        and specs.get("type") == saddle_mount_style
    ]


def _compatible_saddles(frame_seatpost_diameter_mm: float) -> list[str]:
    """Find saddles with at least one seatpost that fits the frame."""
    SADDLE_OPTIONS = get_catalog()["SADDLE_OPTIONS"]
    return [
        name
        for name, specs in SADDLE_OPTIONS.items()
        if _compatible_seat_posts(
            frame_seatpost_diameter_mm, specs.get("mount_style", "Standard")
        )
    ]


def saddle_opts(
    frame_seatpost_diameter_mm: float | None = None,
) -> dict[str, str]:
    """Configure a saddle and return its details, including mount style."""
    catalog = get_catalog()
    SADDLE_OPTIONS = catalog["SADDLE_OPTIONS"]
    SADDLE_CUSHION_COLORS = catalog["SADDLE_CUSHION_COLORS"]
    SADDLE_LEATHER_COLORS = catalog["SADDLE_LEATHER_COLORS"]
    print(f"\n\n")
    print(f"\t{'=' * 35:^35}")
    print(f"\t{'SADDLE SELECTION':^35}")
    print(f"\t{'=' * 35:^35}")

    saddle_names = list(SADDLE_OPTIONS.keys())
    if frame_seatpost_diameter_mm is not None:
        saddle_names = _compatible_saddles(frame_seatpost_diameter_mm)
        if not saddle_names:
            raise ValueError(
                f"No saddles have a compatible {frame_seatpost_diameter_mm} mm seatpost."
            )
        if len(saddle_names) < len(SADDLE_OPTIONS):
            print(
                "\tℹ️ Saddles without a compatible seatpost for this frame "
                "are not shown."
            )
    selected_saddle_name = get_menu_choice(
        "Available Saddles:",
        saddle_names,
        option_label=lambda name: (
            f"{name} ({SADDLE_OPTIONS.get(name, {}).get('mount_style', 'Standard')} Mount)"
        ),
    )

    saddle_data = SADDLE_OPTIONS.get(selected_saddle_name, {})
    mount_style = saddle_data.get("mount_style", "Standard")
    widths = saddle_data.get("cushion_widths", ["Medium"])

    width_choice = get_text_choice(
        "Select Cushion Width",
        widths,
        default=widths[0],
    )

    cushion_color = get_text_choice(
        "Enter Cushion Color",
        SADDLE_CUSHION_COLORS,
        default="Black",
    )

    leather_color = "N/A"
    if saddle_data.get("handle_leather_option", False):
        enable_leather = get_validated_input(
            "Enable Custom Leather Handle? (y/n)",
            validator=lambda value: value in {"y", "n"},
            invalid_message="Please enter 'y' or 'n'.",
            normalize=str.lower,
        )
        if enable_leather == "y":
            leather_color = get_text_choice(
                "Enter Leather Color",
                SADDLE_LEATHER_COLORS,
                default="Brown",
            )

    return {
        "saddle_name": selected_saddle_name,
        "mount_style": mount_style,
        "width": width_choice,
        "cushion_color": cushion_color,
        "leather_color": leather_color,
    }


def _compatible_clamps(model_specs: dict[str, Any] | None = None) -> list[str]:
    return [
        name for name, specs in get_catalog()["CLAMP_STYLES"].items()
        if not specs.get("model_specific", False)
        or name in (model_specs or {}).get("additional_clamps", [])
    ]


def seat_post_opts(
    frame_seatpost_diameter_mm: float,
    saddle_mount_style: str,
    model_specs: dict[str, Any] | None = None,
) -> dict[str, str | int | float]:
    """Configure a seatpost and clamp.

    Filter seatposts by frame diameter and saddle mount type.
    """
    catalog = get_catalog()
    SEAT_POST_OPTIONS = catalog["SEAT_POST_OPTIONS"]
    CLAMP_STYLES = catalog["CLAMP_STYLES"]
    CLAMP_COLORS = catalog["CLAMP_COLORS"]
    print(f"\n\n")
    print(f"\t{'=' * 35:^35}")
    print(f"\t{'SEATPOST & CLAMP SELECTION':^35}")
    print(f"\t{'=' * 35:^35}")

    compatible_posts = _compatible_seat_posts(
        frame_seatpost_diameter_mm, saddle_mount_style
    )
    if not compatible_posts:
        raise ValueError(
            f"No seatposts are compatible with frame diameter {frame_seatpost_diameter_mm} mm "
            f"and saddle mount {saddle_mount_style}."
        )

    selected_post_name = get_menu_choice(
        "Compatible Seatposts:",
        compatible_posts,
        option_label=lambda name: (
            f"{name} ({SEAT_POST_OPTIONS.get(name, {}).get('diameter_mm', 25.4)}mm, "
            f"{SEAT_POST_OPTIONS.get(name, {}).get('type', 'Standard')} Mount)"
        ),
    )

    post_info = SEAT_POST_OPTIONS.get(selected_post_name, {})
    available_lengths = post_info.get("lengths_mm", [300])

    print("\n\tAvailable Lengths:")
    for length in available_lengths:
        print(f"\t  - {length}mm")

    selected_length = get_menu_choice(
        "Select Length in mm:",
        available_lengths,
        option_label=lambda length: f"{length}mm",
        default=available_lengths[0],
    )

    clamp_names = _compatible_clamps(model_specs)
    selected_clamp = get_menu_choice(
        "Available Clamp Styles:",
        clamp_names,
    )

    clamp_spec = CLAMP_STYLES.get(selected_clamp, {})
    clamp_color = "Standard Black"
    if clamp_spec.get("color_customizable", False):
        clamp_color = get_text_choice(
            "Select Clamp Color",
            CLAMP_COLORS,
            default=CLAMP_COLORS[0],
        )

    return {
        "post_model": selected_post_name,
        "diameter_mm": post_info.get("diameter_mm"),
        "length_mm": selected_length,
        "clamp_style": selected_clamp,
        "clamp_color": clamp_color,
    }


def _compatible_rims(
    wheel_size: str, model_specs: dict[str, Any] | None = None
) -> list[str]:
    RIM_OPTIONS = get_catalog()["RIM_OPTIONS"]
    return [
        rim_name
        for rim_name, specs in RIM_OPTIONS.items()
        if wheel_size in specs.get("compatible_wheel_sizes", [])
        and (
            not specs.get("model_specific", False)
            or rim_name in (model_specs or {}).get("additional_rims", [])
        )
    ]


def rim_opts(
    wheel_size: str, model_specs: dict[str, Any] | None = None
) -> dict[str, str | int | float]:
    """Configure a rim compatible with the selected wheel size."""
    catalog = get_catalog()
    RIM_OPTIONS = catalog["RIM_OPTIONS"]
    AVAILABLE_RIM_COLORS = catalog["AVAILABLE_RIM_COLORS"]
    header_title = f"RIM SELECTION ({wheel_size})"
    print(f"\n\n")
    print(f"\t{'=' * 35:^35}")
    print(f"\t{header_title:^35}")
    print(f"\t{'=' * 35:^35}")

    # For R rims and S total listed sizes, filtering is O(R + S),
    # assuming bounded wheel-size string lengths.
    matching_rims = _compatible_rims(wheel_size, model_specs)

    if not matching_rims:
        raise ValueError(f"No rims are available for wheel size {wheel_size}.")

    selected_rim_name = get_menu_choice(
        "Available Rims:",
        matching_rims,
        option_label=lambda rim_name: (
            f"{rim_name} — "
            f"{RIM_OPTIONS.get(rim_name, {}).get('construction', 'double-wall')} "
            f"({RIM_OPTIONS.get(rim_name, {}).get('width_mm', 'N/A')}mm)"
        ),
    )

    selected_specs = RIM_OPTIONS.get(selected_rim_name, {})
    final_width = selected_specs.get("width_mm", "Standard")
    final_construction = selected_specs.get("construction", "double-wall")

    selected_color = get_text_choice(
        "Choose Rim Color",
        AVAILABLE_RIM_COLORS,
        default=AVAILABLE_RIM_COLORS[0],
    )

    return {
        "rim_model": selected_rim_name,
        "rim_color": selected_color,
        "width_mm": final_width,
        "construction": final_construction,
    }


def crank_opts() -> dict[str, str]:
    """Configure crank arms, including length and color."""
    CRANK_OPTIONS = get_catalog()["CRANK_OPTIONS"]
    print(f"\n\n")
    print(f"\t{'=' * 35:^35}")
    print(f"\t{'CRANK ARM SELECTION':^35}")
    print(f"\t{'=' * 35:^35}")

    crank_names = list(CRANK_OPTIONS.keys())
    selected_crank_name = get_menu_choice(
        "Available Crank Models:",
        crank_names,
        option_label=lambda name: (
            f"{name} ({CRANK_OPTIONS.get(name, {}).get('interface', 'Standard')})"
        ),
    )

    crank_info = CRANK_OPTIONS.get(selected_crank_name, {})
    interface = crank_info.get("interface", "Standard")
    available_lengths = crank_info.get("lengths", ["125mm"])
    colors = crank_info.get("available_colors", ["Black"])

    selected_length = get_menu_choice(
        "Available Lengths:",
        available_lengths,
    )

    color_choice = get_text_choice(
        "Select Crank Color",
        colors,
        default=colors[0],
    )

    return {
        "crank_model": selected_crank_name,
        "interface": interface,
        "length": selected_length,
        "color": color_choice,
    }


def pedal_opts() -> dict[str, str]:
    """Select pedals and their color."""
    PEDAL_OPTIONS = get_catalog()["PEDAL_OPTIONS"]
    print(f"\n\n")
    print(f"\t{'=' * 35:^35}")
    print(f"\t{'PEDAL SELECTION':^35}")
    print(f"\t{'=' * 35:^35}")

    pedal_brands = list(PEDAL_OPTIONS.keys())
    selected_brand = get_menu_choice(
        "Available Pedal Makes:",
        pedal_brands,
        option_label=lambda brand: (
            f"{brand} — {PEDAL_OPTIONS.get(brand, {}).get('material', 'Plastic platform')} "
            f"({PEDAL_OPTIONS.get(brand, {}).get('pins', 'Molded studs')})"
        ),
    )

    pedal_info = PEDAL_OPTIONS.get(selected_brand, {})
    material = pedal_info.get("material", "Plastic platform")
    pins = pedal_info.get("pins", "Molded studs")
    colors = pedal_info.get("available_colors", ["Black"])

    selected_color = get_text_choice(
        "Choose Pedal Color",
        colors,
        default=colors[0],
    )

    return {
        "pedal_brand": selected_brand,
        "material": material,
        "pins": pins,
        "color": selected_color,
    }


def brake_opts(brakes_enabled: bool = True) -> dict[str, bool | str | int]:
    """Configure disc brakes or return a bypassed configuration."""
    print(f"\n\n")
    print(f"\t{'=' * 35:^35}")
    print(f"\t{'BRAKE SYSTEM SELECTION':^35}")
    print(f"\t{'=' * 35:^35}")

    if not brakes_enabled:
        print("\tℹ️ Disc brakes omitted based on frame choice or user preference.")
        return {
            "brakes_installed": False,
            "brake_model": "None",
            "type": "N/A",
            "rotor_diameter_mm": "N/A",
        }

    BRAKE_OPTIONS = get_catalog()["BRAKE_OPTIONS"]
    brake_models = list(BRAKE_OPTIONS.keys())
    selected_brake_name = get_menu_choice(
        "Available Brake Systems:",
        brake_models,
        option_label=lambda model_name: (
            f"{model_name} — "
            f"{BRAKE_OPTIONS.get(model_name, {}).get('manufacturer', 'Generic')} "
            f"({BRAKE_OPTIONS.get(model_name, {}).get('type', 'Standard Disc')})"
        ),
    )

    brake_spec = BRAKE_OPTIONS.get(selected_brake_name, {})
    brake_type = brake_spec.get("type", "Hydraulic Disc")
    supported_rotors = brake_spec.get("supported_rotors_mm", [180])
    default_rotor = brake_spec.get("default_rotor_mm", 180)

    selected_rotor = "N/A"
    if supported_rotors:
        selected_rotor = get_menu_choice(
            "Available Rotor Sizes:",
            supported_rotors,
            option_label=lambda size: f"{size}mm Rotor",
            default=default_rotor,
        )

    return {
        "brakes_installed": True,
        "brake_model": selected_brake_name,
        "type": brake_type,
        "rotor_diameter_mm": selected_rotor,
    }
