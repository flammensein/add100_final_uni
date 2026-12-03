"""
-----------------------------------------------------------------------
ASSIGNMENT 13B: Python Portion of Final
Project: Flammen Rides Unicycles v4.0.0
Module: Shared prompts and configuration display
Entry point: main.py
-----------------------------------------------------------------------
"""

from __future__ import annotations

from typing import Any, Callable, Sequence, TypeVar

T = TypeVar("T")

__all__ = [
    "_show_configuration",
    "get_menu_choice",
    "get_text_choice",
    "get_validated_input",
]


def get_menu_choice(
    prompt_text: str,
    options_list: Sequence[T],
    option_label: Callable[[T], str] | None = None,
    default: T | None = None,
) -> T:
    """Prompt the user to choose from a numbered list.

    Select a default only when the user submits a blank response.
    """
    if not options_list:
        raise ValueError("options_list must not be empty.")

    if option_label is None:
        option_label = lambda item: str(item)

    if default is not None and default not in options_list:
        raise ValueError("default must be one of options_list.")

    # ℹ️ The label controls display only; the original option is returned.
    while True:
        print(f"\n\t{prompt_text}")
        for index, option in enumerate(options_list, start=1):
            print(f"\t  [{index}] {option_label(option)}")

        default_hint = f" (blank for default: {default})" if default is not None else ""
        choice = input(f"\n\tSelect an option (Enter number){default_hint}: ").strip()

        if choice == "":
            if default is not None:
                print(f"\tℹ️ Blank input; using default: {default}")
                return default
            print("\n\tINVALID SELECTION - Please try again.")
            continue

        try:
            choice_number = int(choice)
        except ValueError:
            print("\n\tINVALID SELECTION - Please try again.")
            continue

        if choice_number < 1 or choice_number > len(options_list):
            print("\n\tINVALID SELECTION - Please try again.")
            continue

        return options_list[choice_number - 1]


def get_validated_input(
    prompt_text: str,
    validator: Callable[[str], bool] | None = None,
    invalid_message: str = "Invalid input. Please try again.",
    default: str | None = None,
    normalize: Callable[[str], str] = lambda value: value,
) -> str:
    """Prompt until a nonblank value passes validation; use defaults only for blank input."""
    default_hint = f" (blank for default: {default})" if default is not None else ""
    while True:
        value = input(f"\t{prompt_text}{default_hint}: ").strip()
        if value == "":
            if default is not None:
                print(f"\tℹ️ Blank input; using default: {default}")
                return default
            print("\tA value is required.")
            continue

        normalized_value = normalize(value)
        if validator is None or validator(normalized_value):
            return normalized_value
        print(f"\t{invalid_message}")


def get_text_choice(
    prompt_text: str,
    options_list: Sequence[str],
    default: str | None = None,
) -> str:
    """Prompt for one of a listed set of text options."""
    if not options_list:
        raise ValueError("options_list must not be empty.")
    if default is not None and default not in options_list:
        raise ValueError("default must be one of options_list.")

    print(f"\n\tAvailable Options: {', '.join(options_list)}")
    # ℹ️ Match case-insensitively while preserving the option's original casing.
    canonical_options = {option.casefold(): option for option in options_list}
    return get_validated_input(
        prompt_text,
        validator=lambda value: value.casefold() in canonical_options,
        invalid_message="INVALID SELECTION - Please choose an available option.",
        default=default,
        normalize=lambda value: canonical_options.get(value.casefold(), value),
    )


def _show_configuration(
    order_data: dict[str, Any],
    brakes_enabled: bool | None = None,
) -> None:
    """Display selections made so far, including pending edits."""
    print("\n\t--- Configuration selected so far ---")
    if not order_data:
        print("\t  No selections yet.")

    def show_fields(values: dict[str, Any], indent: str) -> None:
        for key, value in values.items():
            label = key.replace("_", " ").title()
            if isinstance(value, dict):
                print(f"{indent}{label}:")
                show_fields(value, indent + "  ")
            else:
                print(f"{indent}{label}: {value}")

    show_fields(order_data, "\t  ")
    if brakes_enabled is not None:
        print(f"\t  Brakes requested: {'Yes' if brakes_enabled else 'No'}")
