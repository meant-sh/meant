#!/usr/bin/env python3
"""Tests for the evaluation-only Chat Completions provider wrapper."""

import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import provider  # noqa: E402


class ProviderTest(unittest.TestCase):
    def test_wrapper_adds_provider_and_removes_system_guardrails(self):
        with tempfile.TemporaryDirectory() as folder:
            root = pathlib.Path(folder)
            fake = root / "fake-fm.py"
            fake.write_text(
                f"#!{sys.executable}\n"
                "import json, sys\n"
                "sys.stdin.read()\n"
                "print(json.dumps(sys.argv[1:]))\n",
                encoding="utf-8",
            )
            fake.chmod(0o700)
            wrapper = provider.write_provider_fm(
                root, "http://127.0.0.1:8765/v1", "test-model", fake
            )
            result = subprocess.run(
                [
                    str(wrapper),
                    "respond",
                    "--greedy",
                    "--guardrails",
                    "permissive-content-transformations",
                    "--no-stream",
                    "-i",
                    "fixed instructions",
                ],
                input="fixture",
                text=True,
                capture_output=True,
                env=os.environ.copy(),
                timeout=5,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(
                json.loads(result.stdout),
                [
                    "respond",
                    "--no-stream",
                    "-i",
                    "fixed instructions",
                    "--model-provider",
                    "http://127.0.0.1:8765/v1",
                    "--model",
                    "test-model",
                ],
            )


if __name__ == "__main__":
    unittest.main()
