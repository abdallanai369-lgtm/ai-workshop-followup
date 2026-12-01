# -*- coding: utf-8 -*-
"""اختبارات v7 للسكربت: التوليد، التنضيف، واجهة الأوامر، والتصدير."""
import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "script.py")
sys.path.insert(0, ROOT)

import script  # noqa: E402


def run_cli(*args, stdin=None):
    return subprocess.run(
        [sys.executable, SCRIPT, *args],
        stdin=stdin, capture_output=True, text=True, timeout=30,
    )


class GenerateTests(unittest.TestCase):
    def test_generate_with_samples(self):
        values = script.sample_values()
        msg = script.generate(values)
        self.assertIsInstance(msg, str)
        self.assertTrue(msg.strip())
        self.assertNotIn("{", msg)
        self.assertNotIn("}", msg)

    def test_generate_uses_values(self):
        values = script.sample_values()
        msg = script.generate(values)
        self.assertTrue(any(sample in msg for _, _, sample in script.FIELDS))

    def test_field_count(self):
        self.assertGreaterEqual(len(script.FIELDS), 2)
        for key, label, sample in script.FIELDS:
            self.assertTrue(key and label and sample)


class CleanTests(unittest.TestCase):
    def test_empty_falls_back_to_sample(self):
        values = script.clean({})
        self.assertEqual(values, script.sample_values())

    def test_whitespace_and_newlines_removed(self):
        key = script.FIELDS[0][0]
        values = script.clean({key: "  أحمد \n محمود  "})
        self.assertEqual(values[key], "أحمد محمود")

    def test_length_cap(self):
        key = script.FIELDS[0][0]
        values = script.clean({key: "x" * 500})
        self.assertLessEqual(len(values[key]), 160)


class CliTests(unittest.TestCase):
    def test_demo_runs_without_keyboard(self):
        r = run_cli("--demo")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(r.stdout.strip())

    def test_eof_interactive_falls_back(self):
        r = run_cli(stdin=subprocess.DEVNULL)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(r.stdout.strip())

    def test_json_output(self):
        r = run_cli("--demo", "--count", "2", "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        start = r.stdout.index("{")
        data = json.loads(r.stdout[start:])
        self.assertEqual(len(data["messages"]), 2)
        self.assertIn("values", data)

    def test_out_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "msg.txt")
            r = run_cli("--demo", "--out", out)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertTrue(os.path.exists(out))
            with open(out, encoding="utf-8") as fh:
                self.assertTrue(fh.read().strip())

    def test_help(self):
        r = run_cli("--help")
        self.assertEqual(r.returncode, 0)
        self.assertIn("--demo", r.stdout)


if __name__ == "__main__":
    unittest.main()
