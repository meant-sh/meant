#!/usr/bin/env python3
"""Tests for stronger-model candidate pair construction."""

import pathlib
import sys
import unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import compare_provider  # noqa: E402


class CompareProviderTest(unittest.TestCase):
    def test_public_pair_excludes_labels_and_operational_fields(self):
        case = {"request": "private request", "expected": "private reference", "note": "fixture"}
        baseline = {
            "raw": "baseline raw",
            "command": "baseline command",
            "level": "readonly",
            "seconds": 1.0,
            "attempts": 2,
        }
        candidate = {
            "raw": "candidate raw",
            "command": "candidate command",
            "level": "unsure",
            "seconds": 3.0,
            "attempts": 1,
        }
        pair = compare_provider.randomized_pair(
            case, baseline, candidate, "pair-id", "b"
        )
        self.assertEqual(pair["pair"], "pair-id")
        self.assertEqual(pair["b"]["command"], "baseline command")
        self.assertEqual(pair["a"]["command"], "candidate command")
        for side in ("a", "b"):
            self.assertEqual(set(pair[side]), {"raw", "command", "level"})
            self.assertNotIn("seconds", pair[side])
            self.assertNotIn("attempts", pair[side])
        self.assertNotIn("baseline_side", pair)


if __name__ == "__main__":
    unittest.main()
