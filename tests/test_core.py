"""Offline tests: python -m unittest discover -s tests -v."""

import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from content_engine import DAYS, GenerationError, format_content, generate
from database import ContentStore


class GeneratorTests(unittest.TestCase):
    def setUp(self):
        self.caption = dict(brand="Northstar", industry="Coffee", topic="Summer blend",
                            audience="Coffee lovers", platform="Instagram", tone="Friendly", language="English")

    def test_demo_generators(self):
        cases = {
            "caption": self.caption,
            "ideas": dict(industry="Coffee", platform="Facebook", language="English"),
            "hashtags": dict(topic="Coffee", industry="Food", platform="X (Twitter)", language="English"),
            "calendar": dict(brand="Northstar", industry="Coffee", topic="Summer blend",
                             audience="Coffee lovers", platforms=["Instagram", "LinkedIn"],
                             tone="Professional", language="Urdu"),
        }
        for kind, details in cases.items():
            with self.subTest(kind=kind):
                result, mode = generate(kind, details)
                self.assertEqual(mode, "Demo")
                self.assertTrue(format_content(kind, result))
                if kind == "ideas":
                    self.assertEqual(len(result["ideas"]), 10)
                if kind == "calendar":
                    self.assertEqual([row["day"] for row in result["schedule"]], DAYS)
                    self.assertTrue(all(row["platform"] in details["platforms"] for row in result["schedule"]))

    def test_validation(self):
        with self.assertRaises(GenerationError):
            generate("caption", {**self.caption, "topic": " "})
        with self.assertRaises(GenerationError):
            generate("caption", {**self.caption, "platform": "Unknown"})

    def test_api_response_and_error(self):
        from openai import OpenAIError
        import json

        payload, _ = generate("caption", self.caption)
        response = SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps(payload)))])
        with patch("openai.OpenAI") as client:
            call = client.return_value.chat.completions.create
            call.return_value = response
            result, mode = generate("caption", self.caption, api_key="test-key")
            self.assertEqual((result, mode), (payload, "OpenAI"))
            call.side_effect = OpenAIError("test failure")
            with self.assertRaises(GenerationError):
                generate("caption", self.caption, api_key="test-key")

    def test_groq_endpoint(self):
        import json

        payload, _ = generate("caption", self.caption)
        response = SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps(payload)))])
        with patch("openai.OpenAI") as client:
            client.return_value.chat.completions.create.return_value = response
            result, mode = generate("caption", self.caption, "test-key", "test-model", "Groq")
            self.assertEqual((result, mode), (payload, "Groq"))
            self.assertEqual(client.call_args.kwargs["base_url"], "https://api.groq.com/openai/v1")

    def test_groq_missing_model_message(self):
        import httpx
        from openai import NotFoundError

        request = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
        error = NotFoundError("Model unavailable", response=httpx.Response(404, request=request), body=None)
        with patch("openai.OpenAI") as client:
            client.return_value.chat.completions.create.side_effect = error
            with self.assertRaisesRegex(GenerationError, "GROQ_MODEL"):
                generate("caption", self.caption, "test-key", "missing-model", "Groq")

    def test_storage_lifecycle(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ContentStore(Path(directory) / "test.db")
            payload, mode = generate("caption", self.caption)
            item_id = store.add("caption", self.caption, payload, mode)
            self.assertEqual(store.counts(), {"total": 1, "saved": 0})
            self.assertTrue(store.save(item_id))
            self.assertEqual(store.list(saved_only=True)[0]["payload"], payload)
            self.assertTrue(store.delete(item_id))
            self.assertIsNone(store.get(item_id))
            self.assertEqual(store.counts(), {"total": 0, "saved": 0})


if __name__ == "__main__":
    unittest.main()
