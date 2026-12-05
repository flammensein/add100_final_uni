import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pricing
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
        with self.assertRaisesRegex(PricingUnavailable, "Missing approved price"):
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
        with self.assertRaisesRegex(PricingUnavailable, "approved build price"):
            financials_for(self.order, original=original)
        del original["financials"]
        with self.assertRaisesRegex(PricingUnavailable, "no recorded"):
            financials_for(original, original=original)

    def test_quote_loads_prices_from_inventory_catalog(self):
        self.order["tire"] = "New tire"
        self.prices["parts"]["tire"] = {
            part_key("New tire"): {"price_cents": 2500, "source": "test listing"}
        }
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "product_catalog.json"
            path.write_text(json.dumps({"PRICING": self.prices}), encoding="utf-8")
            with patch.object(pricing, "PRICING_FILE", path):
                quote = quote_build(self.order)
            self.assertEqual(quote["subtotal_cents"], 46501)

    def test_brake_only_price_does_not_quote_a_brake_with_rotor(self):
        self.order["brakes"] = {
            "brakes_installed": True, "brake_model": "Brake", "rotor_diameter_mm": 180,
        }
        self.prices["partial_parts"] = {
            "brakes": {part_key("Brake"): {"price_cents": 9000, "source": "test listing"}}
        }
        self.starter["included"]["brakes"]["price_cents"] = 0
        with self.assertRaisesRegex(PricingUnavailable, "Missing approved price"):
            quote_build(self.order, self.prices)

    def test_removable_pin_pedals_have_an_accepted_replacement_price(self):
        self.order["pedals"]["pedal_brand"] = "Nimbus Removable-Pin"
        self.prices["parts"]["pedals"] = pricing.load_prices()["parts"]["pedals"]
        quote = quote_build(self.order, self.prices)
        self.assertEqual(quote["lines"]["Pedals replacement"], 2000)

    def test_hatchet_assigned_brake_is_included_with_approved_credit(self):
        hatchet = pricing.load_prices()["starters"][
            part_key("Nimbus Unicycles", 'Hatchet 27.5" Mountain')
        ]
        self.starter["included"]["brakes"] = hatchet["included"]["brakes"]
        self.order["brakes"] = {
            "brakes_installed": True,
            "brake_model": "Shimano Deore M6100",
            "rotor_diameter_mm": 180,
        }
        self.assertEqual(quote_build(self.order, self.prices)["subtotal_cents"], 45001)
        self.order["brakes"]["brakes_installed"] = False
        quote = quote_build(self.order, self.prices)
        self.assertEqual(quote["lines"]["Brakes replacement"], -12450)
        self.assertEqual(quote["subtotal_cents"], 32551)

    def test_hatchet_stock_crank_credit_is_applied_when_replaced(self):
        hatchet = pricing.load_prices()["starters"][
            part_key("Nimbus Unicycles", 'Hatchet 27.5" Mountain')
        ]
        self.starter["included"]["cranks"] = hatchet["included"]["cranks"]
        self.order["cranks"].update({"crank_model": "Nimbus VCX Plus", "length": "114/142/170mm triple hole"})
        self.assertEqual(quote_build(self.order, self.prices)["subtotal_cents"], 45001)
        self.order["cranks"].update({"crank_model": "Nimbus VCX", "length": "125mm"})
        self.prices["parts"]["cranks"] = pricing.load_prices()["parts"]["cranks"]
        self.assertEqual(quote_build(self.order, self.prices)["lines"]["Cranks replacement"], -4000)

    def test_hatchet_stock_tire_credit_is_applied_when_replaced(self):
        hatchet = pricing.load_prices()["starters"][
            part_key("Nimbus Unicycles", 'Hatchet 27.5" Mountain')
        ]
        self.starter["included"]["tire"] = hatchet["included"]["tire"]
        self.order["tire"] = 'Maxxis 27.5 x 3.8" Minion FBR 120 TPI'
        self.assertEqual(quote_build(self.order, self.prices)["subtotal_cents"], 45001)
        self.order["tire"] = 'Duro 24 x 3.0"'
        self.prices["parts"]["tire"] = pricing.load_prices()["parts"]["tire"]
        self.assertEqual(quote_build(self.order, self.prices)["lines"]["Tire replacement"], -7212)
        self.starter["included"]["tire"] = {
            "key": part_key('Duro 24 x 3.0"'), "price_cents": 5621, "source": "test part"
        }
        self.order["tire"] = 'Maxxis 27.5 x 3.8" Minion FBR 120 TPI'
        self.assertEqual(quote_build(self.order, self.prices)["lines"]["Tire replacement"], 7212)

    def test_hatchet_stock_rim_uses_approved_provisional_credit(self):
        hatchet = pricing.load_prices()["starters"][
            part_key("Nimbus Unicycles", 'Hatchet 27.5" Mountain')
        ]
        self.order["wheel_size"] = '27.5"'
        self.starter["included"]["rim"] = hatchet["included"]["rim"]
        self.order["rim"]["rim_model"] = 'Nimbus Hatchet 27.5" Rim'
        self.assertEqual(quote_build(self.order, self.prices)["subtotal_cents"], 45001)
        self.order["rim"]["rim_model"] = "Replacement rim"
        self.prices["parts"]["rim"] = {
            part_key("Replacement rim", '27.5"'): {"price_cents": 10000, "source": "test listing"}
        }
        self.assertEqual(quote_build(self.order, self.prices)["lines"]["Rim replacement"], 1000)
        self.starter["included"]["rim"] = {
            "key": part_key("Replacement rim", '27.5"'), "price_cents": 10000, "source": "test listing"
        }
        self.order["rim"]["rim_model"] = 'Nimbus Hatchet 27.5" Rim'
        self.prices["parts"]["rim"] = pricing.load_prices()["parts"]["rim"]
        self.assertEqual(quote_build(self.order, self.prices)["lines"]["Rim replacement"], -1000)

    def test_oracle_provisional_stock_prices_are_used_as_replacement_credits(self):
        prices = pricing.load_prices()
        oracle = prices["starters"][part_key("Nimbus Unicycles", 'Oracle 24" Mountain')]
        self.order["wheel_size"] = '24"'
        self.starter["included"]["tire"] = oracle["included"]["tire"]
        self.starter["included"]["rim"] = oracle["included"]["rim"]
        self.order["tire"] = 'Duro 24 x 3.0"'
        self.order["rim"]["rim_model"] = 'Nimbus Dominator 24" Rim'
        self.prices["parts"]["tire"] = prices["parts"]["tire"]
        self.prices["parts"]["rim"] = prices["parts"]["rim"]
        quote = quote_build(self.order, self.prices)
        self.assertEqual(quote["lines"]["Tire replacement"], 0)
        self.assertEqual(quote["lines"]["Rim replacement"], 0)

    def test_kh_parts_can_be_selected_as_replacements(self):
        prices = pricing.load_prices()
        prices["starters"] = self.prices["starters"]
        self.order["tire"] = 'Duro 27.5 x 3.25"'
        self.order["seat_post"]["post_model"] = "KH Forged Fixed Pivotal Seatpost"
        self.order["seat_post"]["length_mm"] = 320
        self.order["rim"]["rim_model"] = "KH24 stock Freeride rim ERD 468mm"
        self.order["brakes"] = {
            "brakes_installed": True, "brake_model": "Shimano Deore M6100",
            "rotor_diameter_mm": 203,
        }
        quote = quote_build(self.order, prices)
        self.assertEqual(quote["lines"]["Tire replacement"], 5000)
        self.assertEqual(quote["lines"]["Seat Post replacement"], 3000)
        self.assertEqual(quote["lines"]["Rim replacement"], 10372)
        self.assertEqual(quote["lines"]["Brakes replacement"], 13200)
        self.order["brakes"]["rotor_diameter_mm"] = 180
        self.assertEqual(quote_build(self.order, prices)["lines"]["Brakes replacement"], 11450)

    def test_new_starter_components_can_be_selected_as_replacements(self):
        prices = pricing.load_prices()
        prices["starters"] = self.prices["starters"]
        self.order["saddle"].update({"saddle_name": "Mad4One Super Comfy", "width": "Medium"})
        self.order["seat_post"].update({"post_model": "Club Steel Seatpost", "length_mm": 300})
        self.order["cranks"].update({"crank_model": "Qu-Ax Zero Q-Axle", "length": "145mm"})
        self.order["pedals"]["pedal_brand"] = "Penta BX"
        quote = quote_build(self.order, prices)
        self.assertEqual(quote["lines"]["Saddle replacement"], 3000)
        self.assertEqual(quote["lines"]["Seat Post replacement"], 800)
        self.assertEqual(quote["lines"]["Cranks replacement"], 7326)
        self.assertEqual(quote["lines"]["Pedals replacement"], 408)

    def test_provisional_replacements_and_custom_leather_are_quoted(self):
        prices = pricing.load_prices()
        prices["starters"] = self.prices["starters"]
        self.order["tire"] = 'Maxxis 20 x 2.5"'
        self.order["saddle"].update({
            "saddle_name": "Mad4One Handle Saddle",
            "width": "Medium",
            "leather_color": "Black",
        })
        self.starter["included"]["handle_leather"]["price_cents"] = 0
        quote = quote_build(self.order, prices)
        self.assertEqual(quote["lines"]["Tire replacement"], 3877)
        self.assertEqual(quote["lines"]["Saddle replacement"], 11374)
        self.assertEqual(quote["lines"]["Handle Leather replacement"], 7461)
        self.assertEqual(quote["subtotal_cents"], 67713)

    def test_new_brake_prices_include_rotor_or_rim_brake_only(self):
        prices = pricing.load_prices()
        prices["starters"] = self.prices["starters"]
        self.starter["included"]["brakes"]["price_cents"] = 0
        for model, rotor, amount in (
            ("Shimano SLX M7100", 160, 20100),
            ("Hope Tech 4 E4", 200, 34183),
            ("Bengal Helix 7.B", 160, 5075),
            ("Magura HS33", "N/A", 21000),
        ):
            with self.subTest(model=model, rotor=rotor):
                self.order["brakes"] = {
                    "brakes_installed": True,
                    "brake_model": model,
                    "rotor_diameter_mm": rotor,
                }
                quote = quote_build(self.order, prices)
                self.assertEqual(quote["lines"]["Brakes replacement"], amount)
                self.assertEqual(quote["subtotal_cents"], 45001 + amount)

    def test_accepted_listing_averages_are_used_for_quotes(self):
        prices = pricing.load_prices()
        expected = {
            ("cranks", part_key("KH Boundary", "117/137mm dual hole")): 13283,
            ("cranks", part_key("KH Boundary", "127/150mm dual hole")): 13484,
            ("saddle", part_key("Kris Holm Fusion Freeride", "Medium")): 7743,
            ("saddle", part_key("Kris Holm Fusion Freeride", "Wide")): 7743,
            ("saddle", part_key("Qu-Ax QX Eleven", "Slim")): 6793,
            ("saddle", part_key("Qu-Ax QX Eleven", "Medium")): 6793,
            ("tire", part_key('Nimbus 36 x 2.25"')): 13291,
        }
        for (category, key), amount in expected.items():
            with self.subTest(category=category, key=key):
                self.assertEqual(prices["parts"][category][key]["price_cents"], amount)

        self.order["wheel_size"] = '36"'
        self.order["tire"] = 'Nimbus 36 x 2.25"'
        self.starter["included"]["rim"]["key"] = build_components(self.order)["rim"]
        prices["starters"] = self.prices["starters"]
        self.assertEqual(quote_build(self.order, prices)["subtotal_cents"], 57292)
