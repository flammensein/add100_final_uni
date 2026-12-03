"""
-----------------------------------------------------------------------
ASSIGNMENT 13B: Python Portion of Final
Project: Flammen Rides Unicycles v4.0.0
Module: Product catalog loading and validation
Entry point: main.py
-----------------------------------------------------------------------
"""

import json
from pathlib import Path
from typing import Any

DEFAULT_CATALOG_FILE = Path(__file__).with_name("product_catalog.json")
_CATALOG: dict[str, Any] | None = None

_REQUIRED_CATALOG_KEYS = (
    "UNICYCLE_BRANDS",
    "TIRE_OPTIONS",
    "SADDLE_OPTIONS",
    "SEAT_POST_OPTIONS",
    "CLAMP_STYLES",
    "RIM_OPTIONS",
    "CRANK_OPTIONS",
    "PEDAL_OPTIONS",
    "BRAKE_OPTIONS",
    "AVAILABLE_RIM_COLORS",
    "SADDLE_CUSHION_COLORS",
    "SADDLE_LEATHER_COLORS",
    "CLAMP_COLORS",
)


def load_catalog(catalog_file: Path = DEFAULT_CATALOG_FILE) -> dict[str, Any]:
    """Load and validate the product catalog from a JSON file."""
    try:
        with catalog_file.open(encoding="utf-8") as file:
            catalog = json.load(file)

        if not isinstance(catalog, dict):
            raise ValueError(f"{catalog_file.name} must contain a JSON object.")

        missing_keys = [key for key in _REQUIRED_CATALOG_KEYS if key not in catalog]
        if missing_keys:
            raise ValueError(
                f"{catalog_file.name} is missing catalog sections: "
                + ", ".join(missing_keys)
            )
        return catalog
    except (OSError, ValueError) as exc:
        raise RuntimeError(f"Could not load {catalog_file.name}: {exc}") from exc


def get_catalog() -> dict[str, Any]:
    """Return the cached product catalog, loading it on first access."""
    global _CATALOG
    if _CATALOG is None:
        _CATALOG = load_catalog()
    return _CATALOG
