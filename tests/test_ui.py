"""Exercise the Streamlit forms in demo mode without an API key."""

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest


class DashboardTest(unittest.TestCase):
    def test_demo_workflow(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {
            "SOCIAL_CONTENT_DB": str(Path(directory) / "ui.db"), "OPENAI_API_KEY": "", "GROQ_API_KEY": "",
        }):
            app = AppTest.from_file("app.py", default_timeout=20).run()
            self.assertFalse(app.exception)
            for page, values in [
                ("Content Generator", ["Northstar", "Coffee", "Summer blend", "Coffee lovers"]),
                ("Post Ideas", ["Coffee"]),
                ("Hashtag Generator", ["Summer blend", "Coffee"]),
                ("Content Calendar", ["Northstar", "Coffee", "Summer blend", "Coffee lovers"]),
            ]:
                app.radio[0].set_value(page).run()
                for field, value in zip(app.text_input, values):
                    field.set_value(value)
                app.button[0].click().run()
                self.assertFalse(app.exception, page)
                self.assertFalse(app.error, page)
                app.button[1].click().run()
                self.assertFalse(app.exception, page)
            app.radio[0].set_value("Saved Content").run()
            self.assertEqual(len(app.expander), 4)
            app.button[0].click().run()
            self.assertFalse(app.exception)
            self.assertEqual(len(app.expander), 3)
