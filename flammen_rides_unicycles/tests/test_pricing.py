import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pricing import (
    PricingUnavailable, build_components, financials_for, part_key, quote_build,
)


class PricingTests(unittest.TestCase):
    def setUp(self):
        self.order = {
            "frame_brand": "Brand",
            "selected_model": "Model",
            "wheel_size": '24"',
            "tire": "Tire 24",
            "saddle": {
                "saddle_name": "Saddle", "width": "Medium",
                "cushion_color": "Black", "leather_color": "N/A",
            },
            "seat_post": {
                "post_model": "Post", "length_mm": 300,
                "clamp_style": "Clamp", "clamp_color": "Standard Black",
            },
            "rim": {"rim_model": "Rim", "rim_color": "Black"},
            "cranks": {"crank_model": "Cranks", "length": "125mm", "color": "Black"},
            "pedals": {"pedal_brand": "Pedals", "color": "Black"},
            "brakes": {"brakes_installed": False, "brake_model": "None", "rotor_diameter_mm": "N/A"},
            "shipping": {"shipping_cost": 10.0},
        }
        self.starter = {
            "price_cents": 45001,
            "source": "test starter",
            "included": {
                category: {"key": key, "price_cents": 1000, "source": "test part"}
                for category, key in build_components(self.order).items()
            },
        }
        self.prices = {
            "starters": {part_key("Brand", "Model"): self.starter},
            "parts": {},
        }

    def test_included_parts_are_not_double_charged_and_tax_rounds(self):
        quote = quote_build(self.order, self.prices)
        self.assertEqual(quote["subtotal_cents"], 45001)
        self.assertEqual(financials_for(self.order, quote=quote), {
            "subtotal": 450.01, "tax_amount": 36.0,
            "shipping_cost": 10.0, "total_cost": 496.01,
        })

    def test_replacements_and_each_non_black_color_are_charged(self):
        self.order["tire"] = "New tire"
        self.prices["parts"]["tire"] = {
            part_key("New tire"): {"price_cents": 2500, "source": "test part"}
        }
        self.order["saddle"]["cushion_color"] = "Red"
        self.order["saddle"]["leather_color"] = "Blue"
        self.order["seat_post"]["clamp_color"] = "Silver"
        self.order["rim"]["rim_color"] = "Red"
        self.order["cranks"]["color"] = "Silver"
        self.order["pedals"]["color"] = "Blue"
        self.starter["included"]["handle_leather"]["price_cents"] = 0
        self.prices["parts"]["handle_leather"] = {
            part_key("Custom handle leather"): {"price_cents": 3000, "source": "test part"}
        }
        quote = quote_build(self.order, self.prices)
        self.assertEqual(quote["subtotal_cents"], 45001 + 1500 + 3000 + 6 * 2400)
        self.assertEqual(quote["lines"]["Handle leather color"], 2400)

    def test_cheaper_replacements_receive_credit(self):
        self.order["tire"] = "New tire"
        self.prices["parts"]["tire"] = {
            part_key("New tire"): {"price_cents": 500, "source": "test part"}
        }
        quote = quote_build(self.order, self.prices)
        self.assertEqual(quote["lines"]["Tire replacement"], -500)
        self.assertEqual(quote["subtotal_cents"], 44501)
        self.starter["price_cents"] = 100
        with self.assertRaisesRegex(PricingUnavailable, "credits exceed"):
            quote_build(self.order, self.prices)

    def test_unverified_replacements_block_quote(self):
        self.order["tire"] = "New tire"
        with self.assertRaisesRegex(PricingUnavailable, "Missing verified price"):
            quote_build(self.order, self.prices)
        del self.starter["included"]["tire"]
        with self.assertRaisesRegex(PricingUnavailable, "included tire"):
            quote_build(self.order, self.prices)

    def test_historical_totals_are_preserved_for_shipping_only_edits(self):
        original = copy.deepcopy(self.order)
        original["financials"] = {"subtotal": 275.0, "tax_amount": 22.0}
        self.order["shipping"]["shipping_cost"] = 25.0
        self.assertEqual(financials_for(self.order, original=original)["total_cost"], 322.0)
        self.order["tire"] = "New tire"
        with self.assertRaisesRegex(PricingUnavailable, "verified build price"):
            financials_for(self.order, original=original)
        del original["financials"]
        with self.assertRaisesRegex(PricingUnavailable, "no recorded"):
            financials_for(original, original=original)
