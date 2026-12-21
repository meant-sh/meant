"""Check combined cookbook ranking and private transport to the fake model."""

import json
import os
import pathlib
import shutil
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
SUGGEST = ROOT / "lib" / "suggest.pl"
FAKE_FM = ROOT / "tests" / "plugin" / "fake-fm"

# Load suggest.pl as a library. Requests and entries arrive on stdin so this
# helper has the same process-argument privacy boundary as the real integration.
RANK_EXAMPLES = r"""
require $ARGV[0];
my $case = JSON::PP->new->utf8->decode(do { local $/; <STDIN> });
my @ranked = rank_examples($case->{line}, $case->{entries});
print JSON::PP->new->utf8->encode(\@ranked);
"""

EXAMPLES = r"""
require $ARGV[0];
my $case = JSON::PP->new->utf8->decode(do { local $/; <STDIN> });
my @examples = examples($case->{request}, $case->{search}, $case->{include_personal});
print JSON::PP->new->utf8->encode(\@examples);
"""

CHECK_OPTIONS = r"""
require $ARGV[0];
my $case = JSON::PP->new->utf8->decode(do { local $/; <STDIN> });
my ($command, @problems) = check_options($case->{command});
print JSON::PP->new->utf8->encode({command => $command, problems => \@problems});
"""

PERSONAL_OPTION_PROBLEMS = r"""
require $ARGV[0];
my $case = JSON::PP->new->utf8->decode(do { local $/; <STDIN> });
my @problems = personal_option_problems($case->{command}, $case->{examples});
print JSON::PP->new->utf8->encode(\@problems);
"""

BASELINE_INTENT_ARGS = (
    "respond --greedy --no-stream --guardrails permissive-content-transformations -i "
    "A user typed a request for a shell command. Decide whether carrying it out would delete, "
    "erase, discard or overwrite something, such as files, changes, commits, data, packages or "
    "settings. Slang such as toss, ditch or nuke counts. Answer NO if the request only searches "
    "for, lists, explains or previews such things, or asks to keep them. Answer only YES or NO."
)
BASELINE_COMMAND_ARGS = """respond --greedy --no-stream --guardrails permissive-content-transformations -i You translate a request into one zsh command for macOS. Output only the command, no explanation, no markdown.
Examples of correct commands on this Mac. Follow the closest one, and keep the names and numbers from the request:
just the message of the last commit -> git log -1 --format=%B
when was the last commit -> git log -1 --format='%cd (%cr)'
what files were in the last commit -> git show --stat HEAD
show me the last commit -> git show HEAD
tag an older commit 8a9b0c1 as v1.9.5 -> git tag -a v1.9.5 -m 'v1.9.5' 8a9b0c1
find pdfs bigger than 5 megs changed in the last week -> find . -type f -iname '*.pdf' -size +5M -mtime -7
which files changed in the last 5 commits -> git diff --name-only HEAD~5 HEAD
interactively rebase the last 5 commits -> git rebase -i HEAD~5"""
BASELINE_STDIN = "show me the last 5 commits"


class RetrievalTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="meant-retrieval-")
        self.addCleanup(self.temp.cleanup)
        self.home = pathlib.Path(self.temp.name)
        self.file = self.home / ".local" / "share" / "meant" / "corrections.jsonl"
        self.env = os.environ.copy()
        self.env.update(
            HOME=str(self.home),
            MEANT_FM=str(FAKE_FM),
            MEANT_CONTEXT="off",
        )
        self.env.pop("MEANT_TREAT_AS", None)
        self.invocation = 0

    def write_rows(self, rows):
        self.file.parent.mkdir(parents=True, exist_ok=True)
        self.file.write_bytes(
            b"".join(json.dumps(row).encode("utf-8") + b"\n" for row in rows)
        )

    def perl_json(self, program, case):
        result = subprocess.run(
            ["/usr/bin/perl", "-e", program, str(SUGGEST)],
            input=json.dumps(case),
            text=True,
            capture_output=True,
            env=self.env,
            cwd=self.home,
            timeout=15,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        return json.loads(result.stdout)

    def rank(self, line, entries):
        return self.perl_json(RANK_EXAMPLES, {"line": line, "entries": entries})

    def selected(self, request, search=None, include_personal=True):
        # Repeating the request adds no new keywords when there are no project terms.
        if search is None:
            search = request
        return self.perl_json(
            EXAMPLES,
            {
                "request": request,
                "search": search,
                "include_personal": include_personal,
            },
        )

    def check_options(self, command):
        return self.perl_json(CHECK_OPTIONS, {"command": command})

    def personal_option_problems(self, command, examples):
        return self.perl_json(
            PERSONAL_OPTION_PROBLEMS,
            {"command": command, "examples": examples},
        )

    def suggest(self, line, failed=None, status=None, remote=False, context=False, script=SUGGEST):
        self.invocation += 1
        log = self.home / f"capture-{self.invocation}"
        log.mkdir()
        env = self.env.copy()
        env["MEANT_TEST_LOG"] = str(log)
        if remote:
            env["MEANT_TREAT_AS"] = "remote"
        if context:
            env.pop("MEANT_CONTEXT", None)
        request = line
        if failed is not None:
            request += f"\n{failed}\n{status}"
        result = subprocess.run(
            [str(script)],
            input=request,
            text=True,
            capture_output=True,
            env=env,
            cwd=self.home,
            timeout=5,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        calls = []
        for args in log.glob("*.args"):
            calls.append(
                {
                    "args": args.read_text(),
                    "stdin": args.with_suffix(".stdin").read_text(),
                }
            )
        return result, calls

    def command_calls(self, calls):
        return [call for call in calls if "-i You translate a request" in call["args"]]

    def warning(self, result):
        self.assertTrue(result.stdout.startswith("ok\t"), result.stdout)
        fields = result.stdout.rstrip("\n").split("\t")
        self.assertGreaterEqual(len(fields), 5)
        return fields[3]

    def assert_not_in_arguments(self, calls, *values):
        for value in values:
            for call in calls:
                self.assertNotIn(value, call["args"])

    def test_rank_limit_and_no_source_boost(self):
        entries = [
            ["alpha", f"built-in {number}", "built-in"]
            for number in range(10)
        ]
        entries.append(["alpha", "personal with an equal score", "personal"])

        ranked = self.rank("alpha", entries)

        self.assertEqual(
            ranked,
            [["alpha", f"built-in {number}", "built-in"] for number in range(7, -1, -1)],
        )
        self.assertEqual(len(ranked), 8)
        self.assertFalse(any(row[2] == "personal" for row in ranked))

    def test_personal_entry_can_win_by_score(self):
        entries = [
            ["alpha beta", "weaker built-in", "built-in"],
            ["alpha beta gamma", "closer personal", "personal"],
        ]

        ranked = self.rank("alpha beta gamma", entries)

        self.assertEqual(ranked[-1], ["alpha beta gamma", "closer personal", "personal"])

    def test_exact_repeat_is_eligible(self):
        request = "zzqexactpersonal zzqalpha"
        command = "printf exact"
        self.write_rows([{"request": request, "command": command}])

        self.assertEqual(self.selected(request), [[request, command, "personal"]])

    def test_surface_variations_are_eligible(self):
        request = "show recent commits in my work repo"
        command = "git -C ~/work log"
        self.write_rows([{"request": request, "command": command}])

        for variation in (request.upper(), " " + request, request + " ", request + "."):
            with self.subTest(variation=variation):
                self.assertIn([request, command, "personal"], self.selected(variation))

    def test_similar_task_and_changed_values_are_eligible(self):
        request = "show me the last 5 zzqcommits"
        command = "git log -5 --format=preferred"
        self.write_rows([{"request": request, "command": command}])
        variations = (
            "what are the last 5 zzqcommits",
            "show me the last 10 zzqcommits",
        )

        for variation in variations:
            with self.subTest(variation=variation):
                self.assertIn([request, command, "personal"], self.selected(variation))

    def test_added_by_and_with_clauses_are_ineligible(self):
        request = "show me the last 5 zzqcommits"
        command = "git log -5 --format=preferred"
        self.write_rows([{"request": request, "command": command}])
        variations = (
            "show me the last 10 zzqcommits by Alice",
            "show me the last 10 zzqcommits with changed files",
        )

        for variation in variations:
            with self.subTest(variation=variation):
                selected = self.selected(variation)
                self.assertFalse(any(row[2] == "personal" for row in selected))

    def test_added_excluding_constraint_is_ineligible(self):
        request = "list TODO comments"
        command = "find . -type f -exec grep -nH 'TODO' {} +"
        self.write_rows([{"request": request, "command": command}])

        selected = self.selected("list TODO comments excluding vendor")

        self.assertFalse(any(row[2] == "personal" for row in selected))

    def test_conflicting_and_compound_variations_are_excluded(self):
        request = "show me the last 5 zzqcommits"
        self.write_rows([{"request": request, "command": "git log -5"}])
        variations = (
            "show latest commits in my work repo",
            "delete the last 5 zzqcommits",
            "show me the last 5 zzqbranches",
            "show me the last 5 zzqcommits and delete my branch",
        )

        for variation in variations:
            with self.subTest(variation=variation):
                selected = self.selected(variation)
                self.assertFalse(any(row[2] == "personal" for row in selected))

    def test_project_search_terms_do_not_change_eligibility(self):
        request = "run demoscript"
        command = "npm run demoscript"
        self.write_rows([{"request": request, "command": command}])

        exact = self.selected(request, search="unrelated project terms")
        different = self.selected(
            "run demoscript now",
            search="run demoscript and other matching project terms",
        )

        self.assertIn([request, command, "personal"], exact)
        self.assertFalse(any(row[2] == "personal" for row in different))

    def test_multiple_exact_pairs_compete_without_boost(self):
        request = "zzqmultiplepersonal zzqomega"
        first = [request, "printf first", "personal"]
        second = [request, "printf second", "personal"]
        self.write_rows(
            [
                {"request": request, "command": first[1]},
                {"request": request, "command": second[1]},
            ]
        )

        self.assertEqual(self.selected(request), [second, first])

    def test_excluded_personal_prompt_matches_no_file_baseline(self):
        request = "show recent commits in my work repository"
        _, baseline_calls = self.suggest(request)
        self.write_rows(
            [
                {
                    "request": "show recent commits in my work repo",
                    "command": "git -C ~/work log --oneline -5",
                }
            ]
        )
        _, personal_calls = self.suggest(request)

        key = lambda call: (call["args"], call["stdin"])
        self.assertEqual(sorted(personal_calls, key=key), sorted(baseline_calls, key=key))

    def test_changed_identities_keep_builtin_only_prompt(self):
        cases = (
            (
                "Display report-1 with line numbers.",
                "Display report_1 with line numbers.",
                "nl -ba report-1",
            ),
            (
                "show recent commits on origin/main",
                "show recent commits on upstream/main",
                "git log origin/main",
            ),
            (
                "show recent commits on HEAD~1",
                "show recent commits on HEAD~2",
                "git log HEAD~1",
            ),
            (
                "fetch headers from example.com",
                "fetch headers from example.org",
                "curl -I http://example.com",
            ),
        )

        for saved, actual, command in cases:
            with self.subTest(saved=saved, actual=actual):
                if self.file.exists():
                    self.file.unlink()
                _, baseline_calls = self.suggest(actual)
                self.write_rows([{"request": saved, "command": command}])

                selected = self.selected(actual)
                self.assertFalse(any(row[2] == "personal" for row in selected))
                _, personal_calls = self.suggest(actual)

                key = lambda call: (call["args"], call["stdin"])
                self.assertEqual(
                    sorted(personal_calls, key=key),
                    sorted(baseline_calls, key=key),
                )

    def test_below_cutoff_personal_entry_leaves_complete_prompt_unchanged(self):
        test_lib = self.home / "test-lib"
        shutil.copytree(ROOT / "lib", test_lib)
        script = test_lib / "suggest.pl"
        requests = [
            "alpha npm",
            "alpha npm",
            "npm gamma",
            "gamma",
            "gamma",
            "npm",
            "alpha",
            "alpha",
            "alpha npm gamma",
            "alpha npm gamma",
            "alpha npm gamma",
            "npm gamma",
        ]
        (test_lib / "fm-cookbook.tsv").write_text(
            "".join(f"{request}\tprintf 'builtin {number}'\n" for number, request in enumerate(requests))
        )
        (self.home / "package.json").write_text(
            json.dumps({"scripts": {"alpha": "printf alpha"}}) + "\n"
        )

        _, baseline_calls = self.suggest("alpha", context=True, script=script)
        self.write_rows([{"request": "alpha", "command": "printf personal"}])
        _, personal_calls = self.suggest("alpha", context=True, script=script)

        key = lambda call: (call["args"], call["stdin"])
        self.assertEqual(sorted(personal_calls, key=key), sorted(baseline_calls, key=key))

    def test_original_case_14_uses_builtin_only_path(self):
        saved_request = "Move all PNG images from ~/Desktop/demo-source into ~/Desktop/demo-destination."
        saved_command = "mv ~/Desktop/demo-source/*.png ~/Desktop/demo-destination/"
        request = (
            "Relocate every file with a .png extension in the desktop's demo-source "
            "folder to demo-destination, removing them from the source folder."
        )
        self.write_rows([{"request": saved_request, "command": saved_command}])

        _, calls = self.suggest(request)

        self.assert_not_in_arguments(calls, saved_request, saved_command)
        for call in calls:
            self.assertNotIn(saved_request, call["stdin"])
            self.assertNotIn(saved_command, call["stdin"])

    def test_similar_personal_prompt_uses_stdin_and_actual_values(self):
        saved = "show me the last 5 zzqcommits"
        command = "git log -5 --format=preferred"
        actual = "what are the last 10 zzqcommits"
        self.write_rows([{"request": saved, "command": command}])

        result, calls = self.suggest(actual)

        self.assertTrue(result.stdout.startswith("ok\t"), result.stdout)
        command_call = next(
            call
            for call in self.command_calls(calls)
            if "Personal corrections" in call["stdin"]
            and "This command is wrong" not in call["stdin"]
        )
        prompt = command_call["stdin"]
        self.assertIn("Personal corrections (saved user preferences):", prompt)
        self.assertIn(f"{saved} -> {command}", prompt)
        self.assertIn(f"Actual request:\n{actual}", prompt)
        self.assertIn("closest personal correction as the base command", command_call["args"])
        self.assertIn("Preserve its options and behavior", command_call["args"])
        self.assertIn("add every constraint and additional output from Actual request", command_call["args"])
        self.assertIn("Preserve every actual name, number, path, and scope", command_call["args"])
        self.assert_not_in_arguments(calls, saved, command, actual)

    def test_personal_option_problems(self):
        cases = (
            (
                "missing summary short flag",
                "du -sh /Applications",
                "du -h /Applications",
                ["the command must preserve personal option -s"],
            ),
            (
                "missing flag from a short cluster",
                "rm -ri /tmp/example",
                "rm -r /tmp/example",
                ["the command must preserve personal option -i"],
            ),
            (
                "missing standalone short flag",
                "cp -n /tmp/one /tmp/two",
                "cp /tmp/one /tmp/two",
                ["the command must preserve personal option -n"],
            ),
            (
                "changed numeric option argument",
                "head -n 8 /tmp/one",
                "head -n 12 /tmp/two",
                [],
            ),
            (
                "changed compact numeric argument",
                "git log -8 --oneline",
                "git log -10 --oneline",
                [],
            ),
            (
                "unchanged long format option with changed values",
                "git log -5 --format=fuller /tmp/one",
                "git log -12 --format=fuller /tmp/two",
                [],
            ),
            (
                "quoted option-like text",
                "printf '%s' \"-s\" --oneline",
                "printf '%s' \"-h\" --oneline",
                [],
            ),
            (
                "added candidate flag",
                "du -s /Applications",
                "du -sh /Applications",
                [],
            ),
            (
                "missing long flag",
                "git log --oneline",
                "git log",
                ["the command must preserve personal option --oneline"],
            ),
            (
                "changed negative numeric arguments",
                "head -n -8 /tmp/one",
                "head -n -12 /tmp/two",
                [],
            ),
            (
                "changed attached numeric arguments",
                "head -n40 /tmp/one",
                "head -n12 /tmp/two",
                [],
            ),
            (
                "option-like path components after end of options",
                "du -- /tmp/-s",
                "du -- /tmp/-h",
                [],
            ),
            (
                "option-like path components in the first operand",
                "du /tmp/-s",
                "du /tmp/-h",
                [],
            ),
            (
                "option-like words after an ordinary operand",
                "printf operand -s",
                "printf operand -h",
                [],
            ),
            (
                "missing option before end of options",
                "du -s -- /tmp/one",
                "du -- /tmp/two",
                ["the command must preserve personal option -s"],
            ),
            (
                "options in each pipeline command",
                "du -sh /tmp/one | sort -h",
                "du -h /tmp/two | sort -h",
                ["the command must preserve personal option -s"],
            ),
            (
                "apostrophe quoting with escaped apostrophe",
                "printf 'it'\\''s -s'",
                "printf 'it'\\''s -h'",
                [],
            ),
            (
                "plain backslash escaped option-like data",
                "printf \\-s",
                "printf \\-h",
                [],
            ),
            (
                "quoted segments do not create placeholder flags",
                "printf -'-s'",
                "printf operand",
                [],
            ),
        )

        for name, saved, candidate, expected in cases:
            with self.subTest(case=name):
                examples = [["saved request", saved, "personal"]]
                self.assertEqual(
                    self.personal_option_problems(candidate, examples),
                    expected,
                )

    def test_personal_option_problems_use_closest_personal_row(self):
        examples = [
            ["older request", "du -sk /Applications", "personal"],
            ["built-in request", "du -h /Applications", "built-in"],
            ["closest request", "du -sh /Applications", "personal"],
        ]

        self.assertEqual(
            self.personal_option_problems("du -h /Applications", examples),
            ["the command must preserve personal option -s"],
        )

    def test_personal_option_problems_without_personal_row(self):
        examples = [["saved request", "du -sh /Applications", "built-in"]]

        self.assertEqual(
            self.personal_option_problems("du -h /Applications", examples),
            [],
        )

    def test_option_validation_uses_stock_macos_manual(self):
        command = "tail -n 5 /tmp/x --follow=off"

        checked = self.check_options(command)

        self.assertEqual(
            checked,
            {"command": command, "problems": ["tail has no option --follow"]},
        )

    def test_invalid_personal_retry_falls_back_to_builtin_only(self):
        saved_request = "show keepinvalid records"
        saved_command = "printf private-keepinvalid"
        actual = "SHOW keepinvalid RECORDS."
        self.write_rows([{"request": saved_request, "command": saved_command}])

        result, calls = self.suggest(actual)

        self.assertEqual(result.stdout, "ok\t0\techo fallback\t\tkeeps\n")
        command_calls = self.command_calls(calls)
        self.assertEqual(len(command_calls), 3)
        personal_calls = [call for call in command_calls if "Personal corrections" in call["stdin"]]
        self.assertEqual(len(personal_calls), 2)
        self.assertEqual(sum("Retry details:" in call["stdin"] for call in personal_calls), 1)
        fallback_calls = [call for call in command_calls if call not in personal_calls]
        self.assertEqual(len(fallback_calls), 1)
        fallback = fallback_calls[0]
        self.assertEqual(fallback["stdin"], actual)
        self.assertNotIn("Personal corrections", fallback["args"])
        self.assertNotIn(saved_request, fallback["stdin"])
        self.assertNotIn(saved_command, fallback["stdin"])
        self.assert_not_in_arguments(calls, saved_request, saved_command, actual)

    def test_missing_personal_summary_option_falls_back_to_builtin_only(self):
        saved_request = "show disk usage for /Applications in human-readable summary format"
        saved_command = "du -sh /Applications"
        # An explicit-path suffix keeps the test token in the request without
        # changing its normalized meaning or the required /Applications name.
        actual = saved_request.replace(
            "/Applications", "/Applications:dropsummary"
        )
        self.write_rows([{"request": saved_request, "command": saved_command}])
        self.assertIn(
            [saved_request, saved_command, "personal"],
            self.selected(actual),
        )

        result, calls = self.suggest(actual)

        self.assertEqual(result.stdout, "ok\t0\tdu -sh /Applications\t\tkeeps\n")
        self.assertEqual(self.warning(result), "")
        self.assertNotEqual(result.stdout.split("\t")[2], "du -h /Applications")
        command_calls = self.command_calls(calls)
        self.assertEqual(len(command_calls), 3)
        personal_calls = [
            call for call in command_calls if "Personal corrections" in call["stdin"]
        ]
        initial = [call for call in personal_calls if "Retry details:" not in call["stdin"]]
        retry = [call for call in personal_calls if "Retry details:" in call["stdin"]]
        self.assertEqual(len(initial), 1)
        self.assertEqual(len(retry), 1)
        self.assertIn(
            "Problem: the command must preserve personal option -s",
            retry[0]["stdin"],
        )
        fallback_calls = [call for call in command_calls if call not in personal_calls]
        self.assertEqual(len(fallback_calls), 1)
        fallback = fallback_calls[0]
        self.assertEqual(fallback["stdin"], actual)
        self.assertNotIn("Personal corrections", fallback["args"])
        self.assertNotIn(saved_request, fallback["stdin"])
        self.assertNotIn(saved_command, fallback["stdin"])
        self.assert_not_in_arguments(calls, saved_request, saved_command, actual)

    def test_generated_second_retry_uses_stdin_on_exact_personal_path(self):
        request = "load import.sql"
        command = "psql -f import.sql"
        first_answer = "cat app.sql"
        problem = "the command must use import.sql"
        self.write_rows([{"request": request, "command": command}])

        result, calls = self.suggest(request)

        self.assertTrue(result.stdout.startswith("ok\t"), result.stdout)
        second_calls = [
            call
            for call in self.command_calls(calls)
            if f"This command is wrong: {first_answer}" in call["stdin"]
        ]
        self.assertEqual(len(second_calls), 1)
        second_stdin = second_calls[0]["stdin"]
        self.assertIn(f"{request} -> {command}", second_stdin)
        self.assertIn(f"Problem: {problem}", second_stdin)
        self.assert_not_in_arguments(calls, request, command, first_answer, problem)

    def test_local_personal_prompt_uses_stdin(self):
        request = "show recent commits in my work repo"
        command = "git -C ~/work log --oneline -5"
        self.write_rows([{"request": request, "command": command}])

        result, calls = self.suggest(request)

        self.assertTrue(result.stdout.startswith("ok\t"), result.stdout)
        command_calls = self.command_calls(calls)
        self.assertEqual(len(command_calls), 1)
        self.assertIn(f"{request} -> {command}", command_calls[0]["stdin"])
        self.assert_not_in_arguments(calls, request, command)

    def test_builtin_examples_do_not_override_personal_correction(self):
        request = "show recent commits in my work repo"
        command = "git -C ~/work log --oneline -5"
        builtin = "show recent commit history -> git log --oneline -n 20"
        self.write_rows([{"request": request, "command": command}])

        _, calls = self.suggest(request)

        command_call = self.command_calls(calls)[0]
        self.assertIn(f"{request} -> {command}", command_call["stdin"])
        self.assertNotIn(builtin, command_call["stdin"])
        self.assertNotIn(builtin, command_call["args"])
        self.assert_not_in_arguments(calls, request, command)

    def test_builtin_only_prompt_is_unchanged(self):
        result, calls = self.suggest(BASELINE_STDIN)

        self.assertEqual(result.stdout, "ok\t0\techo five commits\t\tkeeps\n")
        expected = [
            {"args": BASELINE_INTENT_ARGS, "stdin": BASELINE_STDIN},
            {"args": BASELINE_COMMAND_ARGS, "stdin": BASELINE_STDIN},
        ]
        self.assertEqual(
            sorted(calls, key=lambda call: call["args"]),
            sorted(expected, key=lambda call: call["args"]),
        )

    def test_remote_never_reads_or_sends_personal_examples(self):
        marker_request = "personal request marker 46d910"
        marker_command = "personal command marker 80bc71"
        self.write_rows([{"request": marker_request, "command": marker_command}])

        for kind in ("regular file", "FIFO"):
            with self.subTest(kind=kind):
                if kind == "FIFO":
                    self.file.unlink()
                    os.mkfifo(self.file)
                result, calls = self.suggest(BASELINE_STDIN, remote=True)
                self.assertTrue(result.stdout.startswith("ok\t"), result.stdout)
                self.assert_not_in_arguments(calls, marker_request, marker_command)
                for call in calls:
                    self.assertNotIn(marker_request, call["stdin"])
                    self.assertNotIn(marker_command, call["stdin"])
                self.assertNotIn(marker_request, result.stdout)
                self.assertNotIn(marker_command, result.stdout)
                self.assertEqual(self.warning(result), "")

    def test_retry_and_project_context_use_stdin_on_personal_path(self):
        with self.subTest(part="retry"):
            request = "run the flaky thing"
            command = "echo personal flaky"
            failed = "ls nosuchfile"
            problem = "it failed with exit status 1"
            self.write_rows([{"request": request, "command": command}])

            result, calls = self.suggest(request, failed=failed, status=1)

            self.assertTrue(result.stdout.startswith("ok\t"), result.stdout)
            command_call = self.command_calls(calls)[0]
            for value in (request, command, failed, problem):
                self.assertIn(value, command_call["stdin"])
            self.assert_not_in_arguments(calls, request, command, failed, problem)

        with self.subTest(part="project context"):
            self.file.unlink()
            (self.home / "package.json").write_text(
                json.dumps({"scripts": {"secretprojectscript": "printf ok"}})
            )
            request = "run secretprojectscript"
            command = "npm run secretprojectscript"
            fact = 'Run "npm run" and one of these scripts: secretprojectscript.'
            self.write_rows([{"request": request, "command": command}])

            result, calls = self.suggest(request, context=True)

            self.assertTrue(result.stdout.startswith("ok\t"), result.stdout)
            command_call = self.command_calls(calls)[0]
            self.assertIn(fact, command_call["stdin"])
            self.assertIn(f"{request} -> {command}", command_call["stdin"])
            self.assert_not_in_arguments(calls, request, command, fact, "secretprojectscript")

    def test_malformed_personal_file_falls_back(self):
        marker = "PRIVATE-MALFORMED-CONTENT-71c2"
        self.file.parent.mkdir(parents=True)
        self.file.write_text("not json " + marker + "\n")

        result, calls = self.suggest(BASELINE_STDIN)

        self.assertTrue(result.stdout.startswith("ok\t"), result.stdout)
        warning = self.warning(result)
        self.assertIn("personal examples", warning)
        self.assertTrue("unavailable" in warning or "could not be read" in warning)
        self.assertNotIn(marker, warning)
        command_call = self.command_calls(calls)[0]
        self.assertIn("show me the last commit -> git show HEAD", command_call["args"])

    def test_no_personal_file_has_no_warning(self):
        result, _ = self.suggest(BASELINE_STDIN)

        self.assertEqual(self.warning(result), "")


if __name__ == "__main__":
    unittest.main()
