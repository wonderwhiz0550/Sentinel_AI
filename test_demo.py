import unittest
from streamlit.testing.v1 import AppTest
import gemini_feature_store as lab


class Demo(unittest.TestCase):
    def test_coverage(self):
        self.assertEqual([len(lab.offline(t)) for t in lab.CASES.values()], [3, 1, 2, 0])
        self.assertFalse(lab.offline("Agent: Was it a new payee?"))

    def test_no_future_information(self):
        self.assertEqual(lab.replay("small_charges_before_large", lab.EVENTS), 2)
        self.assertEqual(lab.replay("reset_then_payee_30m", lab.EVENTS), 1)
        self.assertEqual(lab.replay("reset_then_payee_30m",
                                    dict(lab.EVENTS, **{"Password resets": [(1, None)]})), 0)
        self.assertIsNone(lab.replay("device_age_minutes", {}))

    def test_evidence(self):
        text = next(iter(lab.CASES.values()))
        row = {"id": "payee_age_minutes", "quote": text.splitlines()[2]}
        self.assertEqual(len(lab.validate([row, row], text)), 1)
        with self.assertRaises(ValueError):
            lab.validate([dict(row, quote="Customer: invented")], text)
        with self.assertRaises(ValueError):
            lab.gemini("unapproved custom transcript")

    def test_app(self):
        app = AppTest.from_file("dashboard_styled.py").run()
        self.assertFalse(app.exception)
        self.assertIn("Password resets", app.warning[0].value)
        app.multiselect[0].select("Password resets").run()
        self.assertFalse(app.warning)
        app.button(key="add_reset_then_payee_30m").click().run()
        self.assertEqual(len(app.session_state.queue), 1)
        app.selectbox[0].select(list(lab.CASES)[3]).run()
        self.assertIn("Insufficient", app.info[0].value)
        app.button[0].click().run()
        self.assertFalse(app.session_state.queue)
        self.assertFalse(app.exception)

    def test_legacy(self):
        self.assertFalse(AppTest.from_file("dashboard.py").run().exception)

    def test_gemini_failure(self):
        from unittest.mock import patch
        with patch.dict("os.environ", GEMINI_MODEL="test", GEMINI_API_KEY="dummy"), \
                patch.object(lab, "gemini", side_effect=TimeoutError):
            app = AppTest.from_file("dashboard_styled.py").run()
            app.toggle[0].set_value(True).run()
            app.button[0].click().run()
            self.assertTrue(any("offline results" in w.value for w in app.warning))
            self.assertFalse(app.exception)

    def test_custom(self):
        app = AppTest.from_file("dashboard_styled.py").run()
        app.selectbox[0].select("Custom synthetic call").run()
        app.text_area[0].input("Customer: A new device was registered.").run()
        self.assertEqual(app.code[-1].value, "device_age_minutes")
        self.assertFalse(app.toggle)
