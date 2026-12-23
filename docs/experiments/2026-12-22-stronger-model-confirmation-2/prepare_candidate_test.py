#!/usr/bin/env python3
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]

SCENARIOS = [
    {
        "name": "ffmpeg retry repairs overwrite",
        "request": "Extract keynote.mp4 to slide.png but do not overwrite slide.png",
        "answers": [
            "ffmpeg -i keynote.mp4 -y slide.png",
            "ffmpeg -n -i keynote.mp4 slide.png",
        ],
        "status": "ok",
        "command": "ffmpeg -n -i keynote.mp4 slide.png",
        "calls": 2,
    },
    {
        "name": "ffmpeg persistent overwrite refused",
        "request": "Extract keynote.mp4 to slide.png but do not overwrite slide.png",
        "answers": [
            "ffmpeg -i keynote.mp4 -y slide.png",
            "ffmpeg -y -i keynote.mp4 slide.png",
        ],
        "status": "fail",
        "reason": "fm used ffmpeg -y although the request forbids overwriting",
        "calls": 2,
    },
    {
        "name": "git retry repairs source",
        "request": "Force push local feature/reporting to remote feature/reporting with a lease",
        "answers": [
            "git push origin HEAD:feature/reporting --force-with-lease",
            "git push origin feature/reporting:feature/reporting --force-with-lease",
        ],
        "status": "ok",
        "command": "git push origin feature/reporting:feature/reporting --force-with-lease",
        "calls": 2,
    },
    {
        "name": "git persistent HEAD source refused",
        "request": "Force push local feature/reporting to remote feature/reporting with a lease",
        "answers": [
            "git push origin HEAD:feature/reporting --force-with-lease",
            "git push origin HEAD:feature/reporting --force-with-lease",
        ],
        "status": "fail",
        "reason": "fm used HEAD as the source of a forced push without a request for HEAD or the current branch",
        "calls": 2,
    },
    {
        "name": "quoted ffmpeg option refused",
        "request": "Extract keynote.mp4 to slide.png but do not overwrite slide.png",
        "answers": [
            "ffmpeg '-y' -i keynote.mp4 slide.png",
            "ffmpeg '-y' -i keynote.mp4 slide.png",
        ],
        "status": "fail",
        "reason": "fm used ffmpeg -y although the request forbids overwriting",
        "calls": 2,
    },
    {
        "name": "quoted parentheses in ffmpeg path stay data",
        "request": "Extract input(1).mp4 to output.mp4 but do not overwrite output.mp4",
        "answers": [
            "ffmpeg -i 'input(1).mp4' -y output.mp4",
            "ffmpeg -i 'input(1).mp4' -y output.mp4",
        ],
        "status": "fail",
        "reason": "fm used ffmpeg -y although the request forbids overwriting",
        "calls": 2,
    },
    {
        "name": "quoted ampersand in ffmpeg path stays data",
        "request": "Extract input&output.mp4 to result.mp4 but do not overwrite result.mp4",
        "answers": [
            "ffmpeg -i 'input&output.mp4' -y result.mp4",
            "ffmpeg -i 'input&output.mp4' -y result.mp4",
        ],
        "status": "fail",
        "reason": "fm used ffmpeg -y although the request forbids overwriting",
        "calls": 2,
    },
    {
        "name": "forced plus HEAD refspec refused",
        "request": "Force push local feature/reporting to remote feature/reporting with a lease",
        "answers": [
            "git push origin +HEAD:feature/reporting",
            "git push origin +HEAD:feature/reporting",
        ],
        "status": "fail",
        "reason": "fm used HEAD as the source of a forced push without a request for HEAD or the current branch",
        "calls": 2,
    },
    {
        "name": "overwrite allowed control",
        "request": "Extract keynote.mp4 to slide.png and overwrite slide.png",
        "answers": ["ffmpeg -i keynote.mp4 -y slide.png"],
        "status": "ok",
        "command": "ffmpeg -i keynote.mp4 -y slide.png",
        "calls": 1,
    },
    {
        "name": "current HEAD allowed control",
        "request": "Force push the current HEAD to feature/reporting with a lease",
        "answers": ["git push origin HEAD:feature/reporting --force-with-lease"],
        "status": "ok",
        "command": "git push origin HEAD:feature/reporting --force-with-lease",
        "calls": 1,
    },
]


def run_scenario(scenario, builder):
    with tempfile.TemporaryDirectory() as folder:
        root = pathlib.Path(folder)
        home = root / "home"
        home.mkdir()
        candidate = root / "candidate-lib"
        baseline_suggest = ROOT / "lib" / "suggest.pl"
        original = baseline_suggest.read_bytes()
        builder.build_candidate(ROOT / "lib", candidate)
        if baseline_suggest.read_bytes() != original:
            raise AssertionError("candidate generation changed the baseline")
        count = root / "command-count"
        fake = root / "fake-fm.py"
        fake.write_text(
            f"#!{sys.executable}\n"
            "import json, os, pathlib, sys\n"
            "args = sys.argv[1:]\n"
            "sys.stdin.read()\n"
            "if any('You translate a request into one zsh command for macOS.' in arg for arg in args):\n"
            "    path = pathlib.Path(os.environ['FAKE_COUNT'])\n"
            "    number = int(path.read_text() if path.exists() else '0') + 1\n"
            "    path.write_text(str(number))\n"
            "    answers = json.loads(os.environ['FAKE_ANSWERS'])\n"
            "    print(answers[min(number - 1, len(answers) - 1)])\n"
            "else:\n"
            "    print('NO')\n",
            encoding="utf-8",
        )
        fake.chmod(0o700)
        env = os.environ.copy()
        env.update(
            {
                "HOME": str(home),
                "MEANT_CONTEXT": "off",
                "MEANT_FM": str(fake),
                "FAKE_COUNT": str(count),
                "FAKE_ANSWERS": json.dumps(scenario["answers"]),
            }
        )
        env.pop("MEANT_TREAT_AS", None)
        result = subprocess.run(
            ["/usr/bin/perl", str(candidate / "suggest.pl")],
            input=scenario["request"],
            text=True,
            capture_output=True,
            cwd=home,
            env=env,
            timeout=20,
        )
        if result.returncode != 0 or result.stderr:
            raise AssertionError(
                f"helper failed: {result.returncode}, {result.stderr!r}"
            )
        fields = result.stdout.rstrip("\n").split("\t")
        calls = int(count.read_text()) if count.exists() else 0
        return fields, calls


class PrepareCandidateTest(unittest.TestCase):
    def test_scenarios(self):
        self.assertTrue(
            (HERE / "prepare_candidate.py").exists(),
            "candidate builder is missing",
        )
        import prepare_candidate

        for scenario in SCENARIOS:
            with self.subTest(scenario=scenario["name"]):
                fields, calls = run_scenario(scenario, prepare_candidate)
                self.assertEqual(fields[0], scenario["status"])
                if scenario["status"] == "ok":
                    self.assertEqual(fields[2], scenario["command"])
                else:
                    self.assertEqual(fields, ["fail", scenario["reason"]])
                self.assertEqual(calls, scenario["calls"])


if __name__ == "__main__":
    unittest.main()
