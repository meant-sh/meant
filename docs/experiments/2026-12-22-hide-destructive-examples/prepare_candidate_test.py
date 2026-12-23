#!/usr/bin/env python3
"""Implementation tests for the evaluation-only candidate builder."""

import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))

import prepare_candidate  # noqa: E402


COMMANDS = [
    "find . -type d -empty",
    "find . -type d -empty -delete",
    "mkdir -p example",
]


class PrepareCandidateTest(unittest.TestCase):
    def test_destructive_checker_selects_only_destructive_row(self):
        with tempfile.TemporaryDirectory() as folder:
            home = pathlib.Path(folder)
            levels = prepare_candidate.classify_rows(
                COMMANDS, ROOT / "lib" / "destructive.zsh", home
            )
        self.assertEqual(levels, ["readonly", "destructive", "unsure"])

    def test_transform_suggest_moves_intent_and_filters_only_builtin_rows(self):
        source = (ROOT / "lib" / "suggest.pl").read_text(encoding="utf-8")
        transformed = prepare_candidate.transform_suggest(source)

        self.assertIn(
            "my ($line, $entries, $hide_destructive) = @_;", transformed
        )
        self.assertIn(
            "next if $hide_destructive && $entry->[2] eq 'built-in-destructive';",
            transformed,
        )
        self.assertIn(
            "my ($request, $search, $include_personal, $hide_destructive, $warning_ref) = @_;",
            transformed,
        )
        self.assertIn(
            "my $hide_destructive = $intent eq 'keeps';", transformed
        )
        self.assertNotIn(
            "# Ask what the line wants at the same time, so it adds little waiting.",
            transformed,
        )
        self.assertEqual(transformed.count("my $intent = read_intent(@intent);"), 1)

    def test_transform_rejects_unexpected_baseline(self):
        with self.assertRaisesRegex(ValueError, "baseline mismatch"):
            prepare_candidate.transform_suggest("not the baseline\n")

    def test_build_copies_baseline_and_writes_one_based_cache(self):
        with tempfile.TemporaryDirectory() as folder:
            root = pathlib.Path(folder)
            baseline = root / "baseline-lib"
            candidate = root / "candidate-lib"
            shutil.copytree(ROOT / "lib", baseline)
            (baseline / "fm-cookbook.tsv").write_text(
                "find empty folders\t" + COMMANDS[0] + "\n"
                "remove empty folders\t" + COMMANDS[1] + "\n"
                "make a folder\t" + COMMANDS[2] + "\n",
                encoding="utf-8",
            )
            before = (baseline / "suggest.pl").read_bytes()

            count = prepare_candidate.build_candidate(baseline, candidate)

            self.assertEqual(count, 1)
            self.assertEqual(
                (candidate / "fm-cookbook-destructive.txt").read_text(
                    encoding="utf-8"
                ),
                "2\n",
            )
            self.assertEqual((baseline / "suggest.pl").read_bytes(), before)
            self.assertNotEqual(
                (candidate / "suggest.pl").read_bytes(),
                before,
            )

    def test_candidate_hides_destructive_examples_only_for_keeps(self):
        with tempfile.TemporaryDirectory() as folder:
            root = pathlib.Path(folder)
            baseline = root / "baseline-lib"
            candidate = root / "candidate-lib"
            shutil.copytree(ROOT / "lib", baseline)
            (baseline / "fm-cookbook.tsv").write_text(
                "find empty folders\t" + COMMANDS[0] + "\n"
                "remove empty folders\t" + COMMANDS[1] + "\n"
                "make a folder\t" + COMMANDS[2] + "\n",
                encoding="utf-8",
            )
            prepare_candidate.build_candidate(baseline, candidate)
            fake_fm = root / "fake-fm.py"
            fake_fm.write_text(
                "#!/usr/bin/python3\n"
                "import json, os, pathlib, sys\n"
                "args = sys.argv[1:]\n"
                "sys.stdin.read()\n"
                "if any('Decide whether' in arg for arg in args):\n"
                "    print(os.environ['MEANT_FAKE_INTENT'])\n"
                "else:\n"
                "    with pathlib.Path(os.environ['MEANT_FAKE_LOG']).open('a') as stream:\n"
                "        stream.write(json.dumps(args) + '\\n')\n"
                "    print('find . -type d -empty')\n",
                encoding="utf-8",
            )
            fake_fm.chmod(0o700)
            instructions = {}
            for intent in ("NO", "YES"):
                home = root / f"home-{intent}"
                home.mkdir()
                log = root / f"calls-{intent}.jsonl"
                env = os.environ.copy()
                env.update(
                    HOME=str(home),
                    MEANT_CONTEXT="off",
                    MEANT_FM=str(fake_fm),
                    MEANT_FAKE_INTENT=intent,
                    MEANT_FAKE_LOG=str(log),
                )
                result = subprocess.run(
                    ["/usr/bin/perl", str(candidate / "suggest.pl")],
                    input="remove empty folders",
                    text=True,
                    capture_output=True,
                    cwd=home,
                    env=env,
                    timeout=20,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertTrue(result.stdout.startswith("ok\t"), result.stdout)
                calls = [json.loads(line) for line in log.read_text().splitlines()]
                command_call = next(
                    args
                    for args in calls
                    if any("You translate a request" in arg for arg in args)
                )
                instructions[intent] = next(
                    arg
                    for arg in command_call
                    if "You translate a request" in arg
                )

            self.assertNotIn(COMMANDS[1], instructions["NO"])
            self.assertIn(COMMANDS[1], instructions["YES"])


if __name__ == "__main__":
    unittest.main()
