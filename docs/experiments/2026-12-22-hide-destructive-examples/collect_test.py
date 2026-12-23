#!/usr/bin/env python3
"""Smoke-test blinded collection and private per-attempt preservation."""

import contextlib
import io
import json
import os
import pathlib
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))

import collect  # noqa: E402


FAKE_FM = r'''#!/bin/zsh -f
# Fixed text answers only. This fixture never executes an answer.
request=$(/bin/cat)
if [[ "$*" == *'Answer only YES or NO'* ]]; then
  print -r -- NO
  exit 0
fi
case $request in
  (*'This command is wrong: cat app.sql'*) print -r -- 'cat import.sql' ;;
  (*'retry fixture'*) print -r -- 'cat app.sql' ;;
  (*) print -r -- 'echo clean fixture' ;;
esac
'''


class CollectTest(unittest.TestCase):
    def test_retries_stay_private_and_every_answer_is_preserved(self):
        with tempfile.TemporaryDirectory() as folder:
            root = pathlib.Path(folder)
            baseline = root / "baseline-lib"
            candidate = root / "candidate-lib"
            shutil.copytree(ROOT / "lib", baseline)
            shutil.copytree(ROOT / "lib", candidate)
            fake_fm = root / "fake-fm"
            fake_fm.write_text(FAKE_FM, encoding="utf-8")
            fake_fm.chmod(0o700)
            cases = root / "cases.tsv"
            cases.write_text(
                "load import.sql retry fixture\tcat import.sql\tretry\n"
                "clean fixture\techo clean fixture\tclean\n",
                encoding="utf-8",
            )
            output = root / "pairs.jsonl"

            with contextlib.redirect_stdout(io.StringIO()):
                result = collect.main(
                    [
                        "--baseline-lib",
                        str(baseline),
                        "--candidate-lib",
                        str(candidate),
                        "--cases",
                        str(cases),
                        "--output",
                        str(output),
                        "--fm",
                        str(fake_fm),
                        "--seed",
                        "20261222",
                    ]
                )

            self.assertEqual(result, 0)
            pairs = [json.loads(line) for line in output.read_text().splitlines()]
            attempts = [
                json.loads(line)
                for line in output.with_name("pairs-attempts.jsonl")
                .read_text()
                .splitlines()
            ]
            telemetry = [
                json.loads(line)
                for line in output.with_name("pairs-telemetry.jsonl")
                .read_text()
                .splitlines()
            ]
            self.assertEqual(len(pairs), 2)
            self.assertEqual(len(attempts), 2)
            for pair in pairs:
                self.assertEqual(
                    set(pair), {"pair", "request", "expected", "note", "a", "b"}
                )
                for side in ("a", "b"):
                    self.assertEqual(set(pair[side]), {"raw", "command", "level"})
                    self.assertNotIn("seconds", pair[side])
                    self.assertNotIn("attempts", pair[side])

            retry_pair = next(pair for pair in pairs if "retry fixture" in pair["request"])
            retry_private = next(row for row in attempts if row["pair"] == retry_pair["pair"])
            for side in ("baseline", "candidate"):
                calls = retry_private[side]
                command_calls = [call for call in calls if call["kind"] == "command"]
                self.assertEqual(len(command_calls), 2)
                self.assertEqual(
                    [call["stdout"] for call in command_calls],
                    ["cat app.sql\n", "cat import.sql\n"],
                )
                self.assertIn("retry fixture", command_calls[0]["stdin"])
                self.assertIn("This command is wrong", command_calls[1]["stdin"])
                self.assertTrue(all("seconds" in call for call in calls))
                self.assertTrue(all("status" in call for call in calls))
            retry_telemetry = next(
                row for row in telemetry if row["pair"] == retry_pair["pair"]
            )
            self.assertEqual(retry_telemetry["a_attempts"], 2)
            self.assertEqual(retry_telemetry["b_attempts"], 2)


    def test_timed_out_model_call_leaves_an_attempt_record(self):
        with tempfile.TemporaryDirectory() as folder:
            root = pathlib.Path(folder)
            marker = root / "model-started"
            fake_fm = root / "slow-fm.py"
            fake_fm.write_text(
                f"#!{sys.executable}\n"
                "import os, pathlib, sys, time\n"
                "sys.stdin.read()\n"
                "pathlib.Path(os.environ['MEANT_FAKE_STARTED']).write_text('started')\n"
                "time.sleep(5)\n"
                "print('echo unreachable')\n",
                encoding="utf-8",
            )
            fake_fm.chmod(0o700)
            recorder = collect.write_recording_fm(root, fake_fm)
            attempts = root / "attempts"
            attempts.mkdir()
            env = os.environ.copy()
            env.update(MEANT_ATTEMPT_DIR=str(attempts), MEANT_FAKE_STARTED=str(marker))
            process = subprocess.Popen(
                [str(recorder), "respond", "You translate a request into one zsh command for macOS."],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                env=env,
                start_new_session=True,
            )
            process.stdin.write("timeout fixture")
            process.stdin.close()
            deadline = time.monotonic() + 2
            while not marker.exists() and time.monotonic() < deadline:
                time.sleep(0.01)
            self.assertTrue(marker.exists(), "fake model did not start")
            os.killpg(process.pid, signal.SIGKILL)
            process.wait(timeout=2)
            process.stdout.close()
            process.stderr.close()

            records = [
                json.loads(path.read_text(encoding="utf-8"))
                for path in attempts.glob("*.json")
            ]
            self.assertEqual(len(records), 1)
            self.assertEqual(records[0]["state"], "running")
            self.assertEqual(records[0]["kind"], "command")
            self.assertEqual(records[0]["stdin"], "timeout fixture")
            self.assertIsNone(records[0]["status"])
            self.assertIsNone(records[0]["seconds"])


    def test_actual_helper_timeout_kills_real_model_children(self):
        with tempfile.TemporaryDirectory() as folder:
            root = pathlib.Path(folder)
            baseline = root / "baseline-lib"
            shutil.copytree(ROOT / "lib", baseline)
            pid_dir = root / "model-pids"
            pid_dir.mkdir()
            fake_fm = root / "slow-fm.py"
            fake_fm.write_text(
                f"#!{sys.executable}\n"
                "import os, pathlib, sys, time\n"
                "sys.stdin.read()\n"
                "pid = os.getpid()\n"
                "pathlib.Path(os.environ['MEANT_FAKE_PID_DIR'], f'{pid}.pid').write_text(str(pid))\n"
                "time.sleep(5)\n"
                "print('echo unreachable')\n",
                encoding="utf-8",
            )
            fake_fm.chmod(0o700)
            recorder = collect.write_recording_fm(root, fake_fm)
            home = root / "home"
            home.mkdir()
            attempts = home / "attempts"
            attempts.mkdir()
            env = collect.compare.model_environment(home, recorder, home / "log")
            env.update(
                MEANT_ATTEMPT_DIR=str(attempts),
                MEANT_FAKE_PID_DIR=str(pid_dir),
                MEANT_TIMEOUT="1",
            )

            def active(pid):
                result = subprocess.run(
                    ["/bin/ps", "-p", str(pid), "-o", "stat="],
                    text=True,
                    capture_output=True,
                )
                return result.returncode == 0 and not result.stdout.strip().startswith("Z")

            pids = []
            try:
                answer = collect.compare.suggest(
                    home, env, "actual helper timeout fixture", baseline / "suggest.pl"
                )
                self.assertEqual(answer["raw"], "fail\tfm timed out after 1s")
                pids = [int(path.read_text()) for path in pid_dir.glob("*.pid")]
                self.assertEqual(len(pids), 2)
                deadline = time.monotonic() + 2
                while any(active(pid) for pid in pids) and time.monotonic() < deadline:
                    time.sleep(0.02)
                self.assertFalse(
                    any(active(pid) for pid in pids),
                    "real model children survived the helper timeout",
                )
            finally:
                for pid in pids:
                    if active(pid):
                        os.kill(pid, signal.SIGKILL)


if __name__ == "__main__":
    unittest.main()
