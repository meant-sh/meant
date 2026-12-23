#!/usr/bin/env python3
"""Unit tests for the stable-wrong-answers diagnostic sampler."""

import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import sample_wrong  # noqa: E402


class SampleWrongTest(unittest.TestCase):
    def test_stability_requires_five_matching_commands(self):
        self.assertTrue(
            sample_wrong.is_stable("find .  -type f", ["find . -type f"] * 5)
        )
        self.assertFalse(
            sample_wrong.is_stable(
                "find . -type f", ["find . -type f"] * 4 + ["find . -type d"]
            )
        )
        self.assertFalse(
            sample_wrong.is_stable(
                "find . -type f", ["find . -type f"] * 4 + [None]
            )
        )
        self.assertFalse(sample_wrong.is_stable("find . -type f", ["find . -type f"] * 4))
        self.assertFalse(sample_wrong.is_stable(None, [None] * 5))
        self.assertEqual(
            sample_wrong.normalize("printf 'a  b'"),
            sample_wrong.normalize("printf 'a b'"),
        )

    def test_selects_only_baseline_wrong_cases_with_prompt_evidence(self):
        grades = [
            {"set": "broad", "case": "1", "baseline_correct": "no"},
            {"set": "broad", "case": "2", "baseline_correct": "yes"},
            {"set": "focused", "case": "1", "baseline_correct": "no"},
        ]
        sources = {
            ("broad", 1): {"request": "wrong one", "command": "wrong command"},
            ("broad", 2): {"request": "right one", "command": "right command"},
            ("focused", 1): {"request": "wrong two", "command": "wrong again"},
        }
        selected = sample_wrong.select_wrong_cases(grades, sources)
        self.assertEqual(
            [(row["set"], row["case"]) for row in selected],
            [("broad", 1), ("focused", 1)],
        )
        self.assertEqual(selected[0]["request"], "wrong one")
        self.assertEqual(selected[0]["command"], "wrong command")
        with self.assertRaisesRegex(ValueError, "missing prompt evidence"):
            sample_wrong.select_wrong_cases(
                [{"set": "broad", "case": "3", "baseline_correct": "no"}],
                sources,
            )

    def test_sampling_shim_changes_only_command_translation(self):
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
            shim = sample_wrong.write_sampling_fm(root, fake)
            for instructions, expected_greedy in (
                ("You translate a request into one zsh command for macOS.", False),
                ("Answer only YES or NO.", True),
            ):
                result = subprocess.run(
                    [str(shim), "respond", "--greedy", "--no-stream", "-i", instructions],
                    input="fixture",
                    text=True,
                    capture_output=True,
                    env=os.environ.copy(),
                    timeout=5,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                args = json.loads(result.stdout)
                self.assertEqual("--greedy" in args, expected_greedy)


if __name__ == "__main__":
    unittest.main()
