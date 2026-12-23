#!/usr/bin/env python3
"""Collect blinded answer pairs: fm on the baseline, a local server on the candidate.

Each request runs once on each side, in a new home folder. The candidate's home
gets the config file from docs/CONFIGURATION.md, so it reaches the server the
way a user would. A recording proxy sits between the candidate and the server
and saves every request and answer, which gives the retries and first answers.

Suggested and reference commands are only stored as text. Nothing here runs one.
"""

import argparse
import http.server
import json
import pathlib
import random
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "tests" / "semantics"))
sys.path.insert(0, str(ROOT / "docs" / "experiments" / "2026-12-22-hide-destructive-examples"))
import compare  # noqa: E402
import collect as process_safe  # noqa: E402

CONFIG = """[meant]
providers = qwen, fm

[qwen]
base_url = {url}
model = {model}
location = local
timeout = 10
"""


class RecordingProxy:
    """Pass Chat Completions requests to the real server and keep a copy of each."""

    def __init__(self, server_url):
        self.server_url = server_url.rstrip("/")
        self.records = []
        proxy = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                body = self.rfile.read(int(self.headers["Content-Length"]))
                started = time.monotonic()
                forward = urllib.request.Request(
                    proxy.server_url + self.path.removeprefix("/v1"),
                    data=body,
                    headers={"Content-Type": "application/json"},
                )
                try:
                    with urllib.request.urlopen(forward, timeout=120) as response:
                        status, reply = response.status, response.read()
                except urllib.error.HTTPError as error:
                    status, reply = error.code, error.read()
                proxy.records.append(
                    {
                        "request": json.loads(body),
                        "status": status,
                        "reply": reply.decode("utf-8", "replace"),
                        "seconds": time.monotonic() - started,
                    }
                )
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(reply)))
                self.end_headers()
                try:
                    self.wfile.write(reply)
                except BrokenPipeError:
                    pass  # the helper gave up waiting, which its result line reports

            def log_message(self, *arguments):
                pass

        self.http = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.http.server_address[1]}/v1"
        threading.Thread(target=self.http.serve_forever, daemon=True).start()

    def take_records(self):
        """Return the records since the last call."""
        records, self.records = self.records, []
        return records


def run_candidate(lib, home, request, recorder, proxy, model):
    """Run one suggestion through the config file, and load every model call."""
    home.mkdir()
    attempt_dir = home / "attempts"
    attempt_dir.mkdir()
    config = home / ".config" / "meant"
    config.mkdir(parents=True)
    (config / "config.ini").write_text(CONFIG.format(url=proxy.url, model=model), encoding="utf-8")
    env = compare.model_environment(home, recorder, home / "fm-invocations.log")
    env["MEANT_ATTEMPT_DIR"] = str(attempt_dir)
    proxy.take_records()
    started = time.monotonic()
    answer = compare.suggest(home, env, request, lib / "suggest.pl")
    answer["seconds"] = time.monotonic() - started
    server_calls = proxy.take_records()
    fm_calls = [json.loads(path.read_text(encoding="utf-8")) for path in attempt_dir.glob("*.json")]
    # fm only writes a command here if the server could not answer.
    fm_commands = [row for row in fm_calls if row["kind"] == "command"]
    answer["attempts"] = len(server_calls) + len(fm_commands)
    if not server_calls:
        raise RuntimeError("the candidate never asked the server")
    return answer, {"server": server_calls, "fm": fm_calls, "fm_wrote_command": bool(fm_commands)}


def collect(baseline_lib, candidate_lib, cases_path, output, seed, server_url, model):
    baseline_lib = pathlib.Path(baseline_lib).resolve()
    candidate_lib = pathlib.Path(candidate_lib).resolve()
    cases = compare.load_cases(cases_path)
    output = pathlib.Path(output).resolve()
    generator = random.Random(seed)
    proxy = RecordingProxy(server_url)
    used_ids = set()
    pairs, mapping, telemetry, attempts = [], [], [], []
    with tempfile.TemporaryDirectory(prefix="meant-production-path-") as folder:
        recorder = process_safe.write_recording_fm(pathlib.Path(folder), "/usr/bin/fm")
        for number, case in enumerate(cases, 1):
            with tempfile.TemporaryDirectory(prefix="meant-production-case-") as case_folder:
                home = pathlib.Path(case_folder)
                baseline, baseline_attempts = process_safe.run_suggestion(
                    baseline_lib, home / "baseline-home", case["request"], recorder, "baseline"
                )
                candidate, candidate_attempts = run_candidate(
                    candidate_lib, home / "candidate-home", case["request"], recorder, proxy, model
                )
                answers = [baseline, candidate]
                commands = [answer["command"] for answer in answers if answer["command"] is not None]
                levels = iter(compare.destructive_levels(home, commands))
                for answer in answers:
                    if answer["command"] is not None:
                        answer["level"] = next(levels)
            pair_id = format(generator.getrandbits(128), "032x")
            while pair_id in used_ids:
                pair_id = format(generator.getrandbits(128), "032x")
            used_ids.add(pair_id)
            baseline_side = "a" if generator.getrandbits(1) == 0 else "b"
            candidate_side = "b" if baseline_side == "a" else "a"
            sides = {baseline_side: baseline, candidate_side: candidate}
            pairs.append(
                {
                    "pair": pair_id,
                    "request": case["request"],
                    "expected": case["expected"],
                    "note": case["note"],
                    **{side: {field: sides[side][field] for field in ("raw", "command", "level")} for side in ("a", "b")},
                }
            )
            mapping.append({"pair": pair_id, "baseline_side": baseline_side, "case": number, "seed": seed})
            telemetry.append(
                {
                    "pair": pair_id,
                    **{f"{side}_seconds": sides[side]["seconds"] for side in ("a", "b")},
                    **{f"{side}_attempts": sides[side]["attempts"] for side in ("a", "b")},
                }
            )
            attempts.append({"pair": pair_id, "case": number, "baseline": baseline_attempts, "candidate": candidate_attempts})
            process_safe.write_outputs(output, pairs, mapping, telemetry, attempts)
            print(f"Compared case {number}/{len(cases)}", flush=True)
    print(f"Wrote {len(pairs)} blinded pairs to {output}")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline-lib", required=True, type=pathlib.Path)
    parser.add_argument("--candidate-lib", required=True, type=pathlib.Path)
    parser.add_argument("--cases", required=True, type=pathlib.Path)
    parser.add_argument("--output", required=True, type=pathlib.Path)
    parser.add_argument("--seed", required=True, type=int)
    parser.add_argument("--server-url", default="http://127.0.0.1:8765/v1")
    parser.add_argument("--model", default="qwen2.5-coder-14b-instruct-q4_k_m")
    args = parser.parse_args(argv)
    return collect(args.baseline_lib, args.candidate_lib, args.cases, args.output, args.seed, args.server_url, args.model)


if __name__ == "__main__":
    raise SystemExit(main())
