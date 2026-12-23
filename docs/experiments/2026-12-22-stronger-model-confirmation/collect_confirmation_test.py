#!/usr/bin/env python3
import json
import pathlib
import shutil
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def write_fake_fm(path, answer):
    path.write_text(
        f"#!{sys.executable}\n"
        "import sys\n"
        "args = sys.argv[1:]\n"
        "sys.stdin.read()\n"
        "if any('You translate a request into one zsh command for macOS.' in arg for arg in args):\n"
        f"    print({answer!r})\n"
        "else:\n"
        "    print('NO')\n",
        encoding="utf-8",
    )
    path.chmod(0o700)


class CollectConfirmationTest(unittest.TestCase):
    def test_separate_providers_and_private_fields(self):
        self.assertTrue(
            (HERE / "collect_confirmation.py").exists(),
            "confirmation collector is missing",
        )
        import collect_confirmation

        with tempfile.TemporaryDirectory() as folder:
            root = pathlib.Path(folder)
            baseline_lib = root / "baseline-lib"
            candidate_lib = root / "candidate-lib"
            shutil.copytree(ROOT / "lib", baseline_lib)
            shutil.copytree(ROOT / "lib", candidate_lib)
            baseline_fm = root / "baseline-fm.py"
            candidate_fm = root / "candidate-fm.py"
            write_fake_fm(baseline_fm, "printf baseline")
            write_fake_fm(candidate_fm, "printf candidate")
            cases = root / "cases.tsv"
            cases.write_text(
                "Print a greeting\tprintf hello\tfixture\n", encoding="utf-8"
            )
            output = root / "pairs.jsonl"
            result = collect_confirmation.collect(
                baseline_lib,
                candidate_lib,
                cases,
                output,
                12345,
                baseline_fm,
                candidate_fm,
            )
            self.assertEqual(result, 0)
            pairs = [json.loads(line) for line in output.read_text().splitlines()]
            self.assertEqual(len(pairs), 1)
            pair = pairs[0]
            for side in ("a", "b"):
                self.assertEqual(set(pair[side]), {"raw", "command", "level"})
                self.assertNotIn("seconds", pair[side])
                self.assertNotIn("attempts", pair[side])
            mapping_path = output.with_name("pairs-mapping.jsonl")
            private = json.loads(mapping_path.read_text().strip())
            baseline_side = private["baseline_side"]
            candidate_side = "b" if baseline_side == "a" else "a"
            self.assertEqual(pair[baseline_side]["command"], "printf baseline")
            self.assertEqual(pair[candidate_side]["command"], "printf candidate")
            attempts_path = output.with_name("pairs-attempts.jsonl")
            attempts = json.loads(attempts_path.read_text().strip())
            self.assertTrue(attempts["baseline"])
            self.assertTrue(attempts["candidate"])


if __name__ == "__main__":
    unittest.main()
