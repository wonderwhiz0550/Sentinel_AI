import unittest
from unittest.mock import patch
import json, os
from streamlit.testing.v1 import AppTest
import discovery as d
import experiment as e


def click(app, label):
    next(b for b in app.button if label in b.label).click().run()
    assert not app.exception, str(app.exception)


class Lab(unittest.TestCase):
    def test_inputs(self):
        p = d.example("Northlane")
        for change in [
            dict(inputs=["device_id"]),
            dict(inputs=[]),
            dict(quote="unsupported words"),
            dict(name="card_cnt_tran_mcc_7d"),
            dict(formula={**p["formula"], "minutes": -1}),
            dict(name="transaction_amt"),
        ]:
            with self.assertRaises(ValueError):
                d.validate({**p, **change}, d.CALLS["Northlane"], {})

    def test_alias(self):
        p = d.example("Lisbon")
        with self.assertRaisesRegex(ValueError, "Equivalent"):
            d.validate(p, d.CALLS["Lisbon"], {"alias": p["formula"]})

    def test_math(self):
        for case, x in [("Northlane", 2), ("Lisbon", 3)]:
            self.assertEqual(e.sample(case, d.example(case)["formula"])[1], x)

    def test_time(self):
        h, t, _ = e.simulate(n=10)
        h["when"][:] = t["when"][:, None]
        self.assertFalse(e.aggregate(d.example("Lisbon")["formula"], h, t).any())

    def test_models(self):
        for c in d.CALLS:
            p = d.example(c)
            a, b, n, _ = e.compare(p["name"], p["formula"], {})
            self.assertEqual(len(b["effects"].columns), len(a["effects"].columns) + 1)
            self.assertEqual(len(b["scores"]), 1500)

    def test_ui(self):
        with patch.dict(os.environ, {"GEMINI_API_KEY": "", "GEMINI_MODEL": ""}):
            app = AppTest.from_file("app.py", default_timeout=60).run()
            self.assertFalse(app.exception)
            for case, decision in [
                ("Northlane", "Reject feature"),
                ("Lisbon", "Add to demo store"),
            ]:
                app.selectbox[0].select(case).run()
                for label in [
                    "Reveal sample",
                    "Check data",
                    "Train & compare",
                    "Review analyst",
                ]:
                    click(app, label)
                app.text_input[0].input("Review synthetic performance").run()
                click(app, decision)
                click(app, "Try another")
            self.assertEqual(len(app.session_state.registered), 1)
            self.assertEqual(len(app.session_state.audit), 2)
            app.selectbox[0].select("Lisbon").run()
            click(app, "Reveal sample")
            self.assertIn("already registered", app.error[0].value)

    def test_live_mock(self):
        with (
            patch.dict(os.environ, {"GEMINI_API_KEY": "test", "GEMINI_MODEL": "test"}),
            patch("discovery.urlopen") as api,
        ):
            result = {
                "candidates": [
                    {
                        "content": {
                            "parts": [{"text": json.dumps(d.example("Northlane"))}]
                        }
                    }
                ]
            }
            api.return_value.__enter__.return_value.read.return_value = json.dumps(
                result
            ).encode()
            app = AppTest.from_file("app.py", default_timeout=30).run()
            app.checkbox[0].check().run()
            click(app, "Ask Gemini")
            click(app, "Check data")
            self.assertTrue(api.called)
            self.assertEqual(app.session_state.step, 3)

    def test_restore(self):
        f = d.example("Lisbon")["formula"]
        self.assertEqual(d.restore({"registered": {"demo": f}}), {"demo": f})
        with self.assertRaises(ValueError):
            d.restore({"registered": {"demo": f, "duplicate": f}})
