import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

PROJECT_DIRECTORY = Path(__file__).resolve().parents[1]
APP_PATH = PROJECT_DIRECTORY / "streamlit_app.py"
sys.path.insert(0, str(PROJECT_DIRECTORY))

import order_storage
import pricing

REAL_QUOTE_BUILD = pricing.quote_build


def quote_with_test_prices(order):
    starter = {
        "price_cents": 45000,
        "source": "test fixture",
        "included": {
            category: {"key": key, "source": "test fixture"}
            for category, key in pricing.build_components(order).items()
        },
    }
    return REAL_QUOTE_BUILD(order, {
        "starters": {
            pricing.part_key(order["frame_brand"], order["selected_model"]): starter
        },
        "parts": {},
    })


class GuidedOrderFlowTests(unittest.TestCase):
    def setUp(self) -> None:
        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)
        patcher = patch.object(
            order_storage, "ORDERS_FILE", Path(temp_dir.name) / "orders.json"
        )
        patcher.start()
        self.addCleanup(patcher.stop)
        price_patcher = patch.object(pricing, "quote_build", side_effect=quote_with_test_prices)
        price_patcher.start()
        self.addCleanup(price_patcher.stop)

    def click(self, app, label):
        next(button for button in app.button if button.label == label).click().run()
        self.assertFalse(app.exception, [str(error) for error in app.exception])

    def create_order(self, app):
        for label in (
            "Continue to saddle & seatpost",
            "Continue to rim & drivetrain",
            "Review build",
            "Confirm build and continue to billing & shipping",
        ):
            self.click(app, label)
        for key, value in {
            "billing_name": "Test Rider",
            "billing_email": "rider@example.com",
            "billing_address": "1 Test Street",
            "billing_city": "Test City",
            "billing_state": "CA",
            "billing_zip": "90210",
        }.items():
            app.text_input(key=key).set_value(value)
        next(
            checkbox for checkbox in app.checkbox
            if checkbox.label == "I have reviewed the order and want to submit it."
        ).check()
        self.click(app, "Submit order")

    def test_billing_fields_are_shown_only_after_build_confirmation(self) -> None:
        app = AppTest.from_file(str(APP_PATH), default_timeout=30).run()
        self.assertFalse(app.exception, [str(error) for error in app.exception])
        self.assertEqual(len(app.text_input), 0)

        for label in (
            "Continue to saddle & seatpost",
            "Continue to rim & drivetrain",
            "Review build",
        ):
            next(button for button in app.button if button.label == label).click().run()
            self.assertFalse(app.exception, [str(error) for error in app.exception])
            self.assertEqual(len(app.text_input), 0)

        next(
            button
            for button in app.button
            if button.label == "Confirm build and continue to billing & shipping"
        ).click().run()
        self.assertFalse(app.exception, [str(error) for error in app.exception])
        self.assertIn("Full name", {widget.label for widget in app.text_input})
        self.assertIn("Street address", {widget.label for widget in app.text_input})

    def test_missing_prices_block_checkout_without_a_placeholder_total(self) -> None:
        with patch.object(pricing, "quote_build", REAL_QUOTE_BUILD):
            app = AppTest.from_file(str(APP_PATH), default_timeout=30).run()
            self.assertTrue(any("New build checkout is currently unavailable" in item.value for item in app.warning))
            for label in (
                "Continue to saddle & seatpost",
                "Continue to rim & drivetrain",
                "Review build",
            ):
                self.click(app, label)
            self.assertTrue(any("Price unavailable" in item.value for item in app.warning))
            self.assertFalse(app.metric)
            self.assertTrue(next(
                button for button in app.button
                if button.label == "Confirm build and continue to billing & shipping"
            ).disabled)

    def test_hatchet_brake_default_and_changed_selection(self) -> None:
        app = AppTest.from_file(str(APP_PATH), default_timeout=30).run()
        self.click(app, "Continue to saddle & seatpost")
        self.click(app, "Continue to rim & drivetrain")
        brake = next(widget for widget in app.selectbox if widget.label == "Brake system")
        rotor = next(widget for widget in app.selectbox if widget.label == "Rotor size (mm)")
        self.assertEqual(brake.value, "Shimano Deore M6100")
        self.assertEqual(rotor.value, 180)
        self.assertTrue(any("Shimano SM-RT66 180mm" in caption.value for caption in app.caption))

        brake.select("Shimano SLX M7100").run()
        next(widget for widget in app.selectbox if widget.label == "Rotor size (mm)").select(160).run()
        self.click(app, "Review build")
        self.click(app, "Edit rim & drivetrain")
        self.assertEqual(next(widget for widget in app.selectbox if widget.label == "Brake system").value, "Shimano SLX M7100")
        self.assertEqual(next(widget for widget in app.selectbox if widget.label == "Rotor size (mm)").value, 160)

    def test_hatchet_saddle_default_and_changed_selection(self) -> None:
        app = AppTest.from_file(str(APP_PATH), default_timeout=30).run()
        self.click(app, "Continue to saddle & seatpost")
        saddle = next(widget for widget in app.selectbox if widget.label == "Saddle")
        self.assertEqual(saddle.value, "Nimbus Stadium")
        self.assertEqual(next(widget for widget in app.selectbox if widget.label == "Cushion width").value, "Medium")
        self.assertEqual(next(widget for widget in app.selectbox if widget.label == "Cushion color").value, "Black")

        saddle.select("Nimbus Air Saddle").run()
        self.click(app, "Continue to rim & drivetrain")
        self.click(app, "Review build")
        self.click(app, "Edit saddle & seatpost")
        self.assertEqual(next(widget for widget in app.selectbox if widget.label == "Saddle").value, "Nimbus Air Saddle")

    def test_removable_pin_pedals_are_separately_selectable(self) -> None:
        app = AppTest.from_file(str(APP_PATH), default_timeout=30).run()
        self.click(app, "Continue to saddle & seatpost")
        self.click(app, "Continue to rim & drivetrain")
        pedals = next(widget for widget in app.selectbox if widget.label == "Pedal brand")
        self.assertIn("Nimbus", pedals.options)
        self.assertIn("Nimbus Removable-Pin", pedals.options)
        self.assertEqual(pedals.value, "Nimbus Removable-Pin")
        pedals.select("Nimbus").run()
        self.click(app, "Review build")
        self.click(app, "Edit rim & drivetrain")
        self.assertEqual(next(widget for widget in app.selectbox if widget.label == "Pedal brand").value, "Nimbus")

    def test_hatchet_cranks_default_and_changed_selection(self) -> None:
        app = AppTest.from_file(str(APP_PATH), default_timeout=30).run()
        self.click(app, "Continue to saddle & seatpost")
        self.click(app, "Continue to rim & drivetrain")
        cranks = next(widget for widget in app.selectbox if widget.label == "Crank model")
        self.assertEqual(cranks.value, "Nimbus VCX Plus")
        self.assertEqual(next(widget for widget in app.selectbox if widget.label == "Crank length").value, "114/142/170mm triple hole")
        self.assertEqual(next(widget for widget in app.selectbox if widget.label == "Crank color").value, "Silver")
        cranks.select("Nimbus VCX").run()
        self.click(app, "Review build")
        self.click(app, "Edit rim & drivetrain")
        self.assertEqual(next(widget for widget in app.selectbox if widget.label == "Crank model").value, "Nimbus VCX")

    def test_hatchet_stock_tire_is_not_offered_for_other_frames(self) -> None:
        app = AppTest.from_file(str(APP_PATH), default_timeout=30).run()
        tire_size = next(widget for widget in app.selectbox if widget.label == "Tire size")
        self.assertEqual(tire_size.value, '27.5 x 3.8" Minion FBR 120 TPI')
        for label in (
            "Continue to saddle & seatpost",
            "Continue to rim & drivetrain",
            "Review build",
            "Edit frame & tire",
        ):
            self.click(app, label)
        app.selectbox(key="frame_brand").select("Kris Holm Unicycles (KHU)").run()
        app.selectbox(key="model_Kris Holm Unicycles (KHU)").select("KH27.5 Mountain").run()
        tire_size = next(widget for widget in app.selectbox if widget.label == "Tire size")
        self.assertNotIn('27.5 x 3.8" Minion FBR 120 TPI', tire_size.options)
        self.assertTrue(any("previous tire" in warning.value for warning in app.warning))

    def test_hatchet_rim_default_and_changed_selection(self) -> None:
        app = AppTest.from_file(str(APP_PATH), default_timeout=30).run()
        self.click(app, "Continue to saddle & seatpost")
        self.click(app, "Continue to rim & drivetrain")
        rim = next(widget for widget in app.selectbox if widget.label == "Rim")
        self.assertEqual(rim.value, 'Nimbus Hatchet 27.5" Rim')
        rim.select('KH Freeride 27.5" Rim').run()
        self.click(app, "Review build")
        self.click(app, "Edit rim & drivetrain")
        self.assertEqual(next(widget for widget in app.selectbox if widget.label == "Rim").value, 'KH Freeride 27.5" Rim')

    def test_color_charge_appears_in_review_invoice_and_saved_order(self) -> None:
        app = AppTest.from_file(str(APP_PATH), default_timeout=30).run()
        self.click(app, "Continue to saddle & seatpost")
        next(widget for widget in app.selectbox if widget.label == "Cushion color").select("Red").run()
        self.click(app, "Continue to rim & drivetrain")
        self.click(app, "Review build")
        self.assertEqual(next(metric for metric in app.metric if metric.label == "Build subtotal").value, "$498.00")
        self.assertTrue(any("Cushion color: $24.00" in item.value for item in app.markdown))
        self.click(app, "Confirm build and continue to billing & shipping")
        self.assertIn("Cushion color: $24.00", app.code[0].value)
        for key, value in {
            "billing_name": "Test Rider", "billing_email": "rider@example.com",
            "billing_address": "1 Test Street", "billing_city": "Test City",
            "billing_state": "CA", "billing_zip": "90210",
        }.items():
            app.text_input(key=key).set_value(value)
        next(checkbox for checkbox in app.checkbox if checkbox.label == "I have reviewed the order and want to submit it.").check()
        self.click(app, "Submit order")
        saved = order_storage.read_orders()[0]
        self.assertEqual(saved["financials"]["subtotal"], 498.0)
        self.assertEqual(saved["pricing_breakdown"]["Cushion color"], 2400)
        self.assertIn("Cushion color: $24.00", app.code[0].value)

    def test_saddle_and_seatpost_follow_frame_diameter_and_mount(self) -> None:
        app = AppTest.from_file(str(APP_PATH), default_timeout=30).run()
        app.selectbox(key="frame_brand").select("Qu-Ax Unicycles").run()
        app.selectbox(key="model_Qu-Ax Unicycles").select('RGB 29" Cross/Muni').run()
        self.click(app, "Continue to saddle & seatpost")
        saddle = next(widget for widget in app.selectbox if widget.label == "Saddle")
        self.assertEqual(saddle.options, ["Kris Holm Fusion One"])
        post = next(widget for widget in app.selectbox if widget.label == "Seatpost")
        self.assertEqual(post.options, ["QU-AX Pivotal Seatpost"])

    def test_editing_frame_requires_review_of_compatible_components(self) -> None:
        app = AppTest.from_file(str(APP_PATH), default_timeout=30).run()
        for label in (
            "Continue to saddle & seatpost",
            "Continue to rim & drivetrain",
            "Review build",
            "Edit frame & tire",
        ):
            self.click(app, label)
        app.selectbox(key="frame_brand").select("Qu-Ax Unicycles").run()
        app.selectbox(key="model_Qu-Ax Unicycles").select('RGB 29" Cross/Muni').run()
        self.assertTrue(any("previous tire" in item.value for item in app.warning))
        self.click(app, "Continue to saddle & seatpost")
        self.assertTrue(any("previous saddle" in item.value for item in app.warning))
        self.assertTrue(any("previous seatpost" in item.value for item in app.warning))
        self.click(app, "Continue to rim & drivetrain")
        self.click(app, "Review build")
        self.assertFalse(app.error, [item.value for item in app.error])
        self.assertFalse(
            next(
                button for button in app.button
                if button.label == "Confirm build and continue to billing & shipping"
            ).disabled
        )

    def test_separate_shipping_survives_toggle_and_edit_build(self) -> None:
        app = AppTest.from_file(str(APP_PATH), default_timeout=30).run()
        for label in (
            "Continue to saddle & seatpost",
            "Continue to rim & drivetrain",
            "Review build",
            "Confirm build and continue to billing & shipping",
        ):
            self.click(app, label)
        app.checkbox(key="same_as_billing").uncheck().run()
        shipping_fields = {
            "shipping_name": "Test Recipient",
            "shipping_address": "123 Test Way",
            "shipping_city": "Test City",
            "shipping_state": "CA",
            "shipping_zip": "90210",
        }
        for key, value in shipping_fields.items():
            app.text_input(key=key).set_value(value).run()
        app.checkbox(key="same_as_billing").check().run()
        app.checkbox(key="same_as_billing").uncheck().run()
        for key, value in shipping_fields.items():
            self.assertEqual(app.text_input(key=key).value, value)
        app.radio(key="app_page").set_value("Manage orders").run()
        self.click(app, "Keep editing")
        for key, value in shipping_fields.items():
            self.assertEqual(app.text_input(key=key).value, value)
        app.checkbox(key="same_as_billing").check().run()
        self.click(app, "Edit build")
        self.click(app, "Confirm build and continue to billing & shipping")
        app.checkbox(key="same_as_billing").uncheck().run()
        for key, value in shipping_fields.items():
            self.assertEqual(app.text_input(key=key).value, value)

    def test_navigation_requires_confirmation_before_discarding_draft(self) -> None:
        app = AppTest.from_file(str(APP_PATH), default_timeout=30).run()
        app.selectbox(key="frame_brand").select("Club Unicycles").run()
        app.radio(key="app_page").set_value("Manage orders").run()
        self.assertTrue(any("discard" in warning.value.lower() for warning in app.warning))
        self.click(app, "Keep editing")
        self.assertEqual(app.selectbox(key="frame_brand").value, "Club Unicycles")
        self.click(app, "Continue to saddle & seatpost")
        app.radio(key="app_page").set_value("Manage orders").run()
        self.click(app, "Discard and switch")
        app.radio(key="app_page").set_value("Build a unicycle").run()
        self.assertEqual(app.selectbox(key="frame_brand").value, "Nimbus Unicycles")
        self.assertTrue(any("1 of 5" in caption.value for caption in app.caption))

    def test_navigation_protects_saved_order_edit(self) -> None:
        app = AppTest.from_file(str(APP_PATH), default_timeout=30)
        app.secrets["admin_password"] = "test-password"
        app.run()
        self.create_order(app)
        app.radio(key="app_page").set_value("Manage orders").run()
        app.text_input(key="admin_password_input").set_value("test-password")
        self.click(app, "Sign in")
        self.click(app, "Edit selected order")
        app.radio(key="app_page").set_value("Build a unicycle").run()
        self.click(app, "Keep editing")
        self.assertEqual(app.radio(key="app_page").value, "Manage orders")
        self.assertEqual(len(order_storage.read_orders()), 1)
        app.selectbox(key="frame_brand").select("Club Unicycles").run()
        self.click(app, "Return to saved orders")
        self.click(app, "Keep editing")
        self.assertEqual(app.selectbox(key="frame_brand").value, "Club Unicycles")
        app.radio(key="app_page").set_value("Build a unicycle").run()
        self.click(app, "Discard and switch")
        self.assertEqual(app.selectbox(key="frame_brand").value, "Nimbus Unicycles")
        self.assertEqual(len(order_storage.read_orders()), 1)

    def test_admin_login_edit_and_confirmed_delete(self) -> None:
        app = AppTest.from_file(str(APP_PATH), default_timeout=30)
        app.secrets["admin_password"] = "test-password"
        app.run()
        self.create_order(app)
        self.assertEqual(len(order_storage.read_orders()), 1)

        app.radio(key="app_page").set_value("Manage orders").run()
        self.assertNotIn("Select an order", {item.label for item in app.selectbox})
        app.text_input(key="admin_password_input").set_value("wrong")
        self.click(app, "Sign in")
        self.assertTrue(app.error)
        self.assertNotIn("Select an order", {item.label for item in app.selectbox})
        app.text_input(key="admin_password_input").set_value("test-password")
        self.click(app, "Sign in")
        self.assertIn("Select an order", {item.label for item in app.selectbox})
        self.click(app, "Edit selected order")
        for label in (
            "Continue to saddle & seatpost",
            "Continue to rim & drivetrain",
            "Review build",
            "Confirm build and continue to billing & shipping",
        ):
            self.click(app, label)
        self.assertEqual(app.text_input(key="billing_name").value, "Test Rider")
        app.text_input(key="billing_name").set_value("Updated Rider")
        next(
            checkbox for checkbox in app.checkbox
            if checkbox.label == "I have reviewed the order and want to save the changes."
        ).check()
        self.click(app, "Save order changes")
        self.assertEqual(order_storage.read_orders()[0]["billing"]["full_name"], "Updated Rider")
        self.click(app, "Return to saved orders")
        self.assertTrue(next(button for button in app.button if button.label == "Delete selected order").disabled)
        next(checkbox for checkbox in app.checkbox if checkbox.label == "Confirm deletion").check().run()
        self.click(app, "Delete selected order")
        self.assertEqual(order_storage.read_orders(), [])

    def test_editing_shipping_preserves_saved_subtotal_and_tax(self) -> None:
        app = AppTest.from_file(str(APP_PATH), default_timeout=30)
        app.secrets["admin_password"] = "test-password"
        app.run()
        self.create_order(app)
        saved = order_storage.read_orders()[0]
        order_storage.update_order(saved["invoice_num"], {
            "financials": {
                "subtotal": 275.0, "tax_amount": 22.0,
                "shipping_cost": 25.0, "total_cost": 322.0,
            },
        })
        app.radio(key="app_page").set_value("Manage orders").run()
        app.text_input(key="admin_password_input").set_value("test-password")
        self.click(app, "Sign in")
        self.click(app, "Edit selected order")
        for label in (
            "Continue to saddle & seatpost", "Continue to rim & drivetrain",
            "Review build", "Confirm build and continue to billing & shipping",
        ):
            self.click(app, label)
        app.selectbox(key="shipping_choice").select("2").run()
        self.assertEqual(next(metric for metric in app.metric if metric.label == "Total with shipping").value, "$352.00")
        next(checkbox for checkbox in app.checkbox if checkbox.label == "I have reviewed the order and want to save the changes.").check()
        self.click(app, "Save order changes")
        self.assertEqual(order_storage.read_orders()[0]["financials"], {
            "subtotal": 275.0, "tax_amount": 22.0,
            "shipping_cost": 55.0, "total_cost": 352.0,
        })

    def test_missing_admin_password_disables_order_management(self) -> None:
        app = AppTest.from_file(str(APP_PATH), default_timeout=30)
        app.secrets["admin_password"] = ""
        app.run()
        app.radio(key="app_page").set_value("Manage orders").run()
        self.assertFalse(app.exception, [str(error) for error in app.exception])
        self.assertTrue(any("admin_password" in error.value for error in app.error))
        self.assertNotIn("Select an order", {item.label for item in app.selectbox})

    def test_edit_cannot_overwrite_changed_order(self) -> None:
        app = AppTest.from_file(str(APP_PATH), default_timeout=30)
        app.secrets["admin_password"] = "test-password"
        app.run()
        self.create_order(app)
        invoice_num = order_storage.read_orders()[0]["invoice_num"]
        app.radio(key="app_page").set_value("Manage orders").run()
        app.text_input(key="admin_password_input").set_value("test-password")
        self.click(app, "Sign in")
        self.click(app, "Edit selected order")
        order_storage.update_order(invoice_num, {"external_change": True})
        for label in (
            "Continue to saddle & seatpost",
            "Continue to rim & drivetrain",
            "Review build",
            "Confirm build and continue to billing & shipping",
        ):
            self.click(app, label)
        next(
            checkbox for checkbox in app.checkbox
            if checkbox.label == "I have reviewed the order and want to save the changes."
        ).check()
        self.click(app, "Save order changes")
        self.assertTrue(any("changed or was deleted" in error.value for error in app.error))
        self.assertTrue(order_storage.read_orders()[0]["external_change"])
        self.click(app, "Sign out")
        self.assertTrue(any("discard" in warning.value.lower() for warning in app.warning))
        self.click(app, "Discard and continue")
        self.assertNotIn("Select an order", {item.label for item in app.selectbox})
        self.assertIn("Administrator password", {item.label for item in app.text_input})


if __name__ == "__main__":
    unittest.main()
