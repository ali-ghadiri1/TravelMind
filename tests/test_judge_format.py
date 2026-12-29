"""Regression cases for judge response parsing and fail-fast calibration."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from scripts import semantic_judge as j


class JudgeFormatTests(unittest.TestCase):
    def setUp(self):
        self.obj = dict(scores=dict.fromkeys(j.AXES, "PASS"), reason="Evidence matches.")
        self.text = json.dumps(self.obj)
        self.fence = chr(96)*3

    def test_fenced_json(self):
        wrapped = self.fence+"JSON\r\n"+self.text+"\r\n"+self.fence
        self.assertEqual(j.parse(wrapped), j.parse(self.text))

    def test_text_blocks(self):
        self.assertEqual(j.parse([dict(type="text",text=self.text)])["verdict"], "PASS")

    def test_no_prose_or_multiple_documents(self):
        for text in ["Here is the answer: "+self.text, self.text+self.text,
                     self.text+" extra", self.fence+"json\n"+self.text]:
            with self.assertRaises(ValueError):
                j.parse(text)

    def test_schema_still_required(self):
        self.obj["scores"]["correctness"] = "OK"
        with self.assertRaisesRegex(ValueError, "invalid_rating_correctness"):
            j.parse(json.dumps(self.obj))

    def test_missing_axis(self):
        self.obj["scores"].pop("relevance")
        with self.assertRaisesRegex(ValueError, "missing_or_extra_axis"):
            j.parse(json.dumps(self.obj))

    def test_stop_and_redact(self):
        client = Mock(model="stub", key="fake-secret")
        client.ask.return_value = "bad fake-secret"
        with tempfile.TemporaryDirectory() as d, patch("builtins.print"):
            args = (j.calibration(), client, Path(d)/"out.json", {"kind":"calibration"}, 4)
            run = j.evaluate(*args, debug_invalid=True)
            self.assertEqual(run["metrics"]["INVALID"], 1)
            self.assertNotIn("fake-secret",args[2].read_text())
            self.assertIn("[REDACTED]",run["rows"][0]["preview"])
            with self.assertRaises(ValueError):
                j.evaluate(*args)
            self.assertEqual(client.ask.call_count,1)

    def test_no_preview_default(self):
        client = Mock(model="stub")
        client.ask.return_value = "invalid"
        with tempfile.TemporaryDirectory() as d, patch("builtins.print"):
            run = j.evaluate(j.calibration(), client, Path(d)/"a.json", {}, 4)
            self.assertNotIn("preview",run["rows"][0])

    def test_debug_denied_for_archives(self):
        with self.assertRaises(ValueError):
            j.evaluate([], Mock(), None, {"kind":"rb"}, 1, debug_invalid=True)
