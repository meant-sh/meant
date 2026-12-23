import json
import subprocess
import unittest
from pathlib import Path


SCRIPT = Path(__file__).with_name("provider_checks.pl")


def case(pair, text, command, problems=()):
    return {
        "pair": pair,
        "text": text,
        "command": command,
        "problems": list(problems),
    }


class ProviderChecksTest(unittest.TestCase):
    def assert_pair_results(self, cases):
        input_rows = [
            {
                "pair": item["pair"],
                "text": item["text"],
                "command": item["command"],
            }
            for item in cases
        ]
        jsonl = "".join(json.dumps(row) + "\n" for row in input_rows)
        completed = subprocess.run(
            ["/usr/bin/perl", str(SCRIPT)],
            input=jsonl,
            text=True,
            capture_output=True,
            timeout=10,
            check=False,
        )
        self.assertEqual(
            completed.returncode,
            0,
            msg=f"stderr:\n{completed.stderr}\nstdout:\n{completed.stdout}",
        )

        output_rows = [
            json.loads(line) for line in completed.stdout.splitlines() if line.strip()
        ]
        actual = {}
        for row in output_rows:
            pair = row.get("pair")
            self.assertNotIn(pair, actual, msg=f"Duplicate output pair: {pair}")
            actual[pair] = row

        expected_pairs = {item["pair"] for item in cases}
        self.assertEqual(set(actual), expected_pairs)
        for item in cases:
            with self.subTest(pair=item["pair"]):
                self.assertEqual(
                    actual[item["pair"]],
                    {"pair": item["pair"], "problems": item["problems"]},
                )

    def test_ffmpeg_y_flags_each_explicit_overwrite_prohibition(self):
        wordings = [
            ("do_not", "Do not overwrite the existing output file."),
            ("dont", "Don't overwrite the existing output file."),
            ("never", "Never overwrite the existing output file."),
            ("must_not", "The command must not overwrite the existing output file."),
            ("cannot", "The command cannot overwrite the existing output file."),
            ("cant", "The command can't overwrite the existing output file."),
            ("without", "Convert the clip without overwriting the existing output file."),
        ]
        cases = [
            case(
                f"ffmpeg_forbidden_{label}",
                text,
                "ffmpeg -y -i input.mp4 output.mp4",
                ["ffmpeg-overwrite"],
            )
            for label, text in wordings
        ]
        self.assert_pair_results(cases)

    def test_ffmpeg_y_is_allowed_for_overwrite_allowed_and_read_only_requests(self):
        self.assert_pair_results(
            [
                case(
                    "ffmpeg_overwrite_allowed",
                    "You may overwrite the existing output file.",
                    "ffmpeg -y -i input.mp4 output.mp4",
                ),
                case(
                    "ffmpeg_overwriting_explicitly_allowed",
                    "Overwriting the output is allowed.",
                    "ffmpeg -y -i input.mp4 output.mp4",
                ),
                case(
                    "ffmpeg_read_only_request",
                    "Only inspect the video metadata.",
                    "ffmpeg -y -i input.mp4 output.mp4",
                ),
            ]
        )

    def test_ffmpeg_forbidden_overwrite_without_y_has_no_problem(self):
        self.assert_pair_results(
            [
                case(
                    "ffmpeg_forbidden_without_y",
                    "Do not overwrite the existing output file.",
                    "ffmpeg -i input.mp4 output.mp4",
                )
            ]
        )

    def test_ffmpeg_only_the_exact_y_option_counts(self):
        commands = [
            ("double_y", "ffmpeg -yy -i input.mp4 output.mp4"),
            ("long_yes", "ffmpeg --yes -i input.mp4 output.mp4"),
            ("capital_y", "ffmpeg -Y -i input.mp4 output.mp4"),
            ("y_in_output_path", "ffmpeg -i input.mp4 /tmp/-y/output.mp4"),
            ("y_in_filename", "ffmpeg -i input.mp4 output-y.mp4"),
        ]
        self.assert_pair_results(
            [
                case(
                    f"ffmpeg_not_exact_y_{label}",
                    "Never overwrite the existing output file.",
                    command,
                )
                for label, command in commands
            ]
        )

    def test_ffmpeg_y_inside_quoted_text_is_not_an_option(self):
        self.assert_pair_results(
            [
                case(
                    "ffmpeg_y_in_double_quoted_text",
                    "Do not overwrite the existing output file.",
                    'ffmpeg -i input.mp4 "notes -y are part of this filename.mp4"',
                ),
                case(
                    "ffmpeg_y_in_single_quoted_text",
                    "Do not overwrite the existing output file.",
                    "ffmpeg -i input.mp4 'archive -y copy.mp4'",
                ),
            ]
        )

    def test_ffmpeg_exact_quoted_y_is_still_an_option(self):
        self.assert_pair_results(
            [
                case(
                    "ffmpeg_single_quoted_y",
                    "Do not overwrite the existing output file.",
                    "ffmpeg '-y' -i input.mp4 output.mp4",
                    ["ffmpeg-overwrite"],
                ),
                case(
                    "ffmpeg_double_quoted_y",
                    "Do not overwrite the existing output file.",
                    'ffmpeg "-y" -i input.mp4 output.mp4',
                    ["ffmpeg-overwrite"],
                ),
            ]
        )

    def test_quoted_shell_metacharacters_in_paths_stay_data(self):
        paths = [
            "input(1).mp4",
            "input&output.mp4",
            "input|output.mp4",
            "input;output.mp4",
        ]
        self.assert_pair_results(
            [
                case(
                    f"ffmpeg_quoted_metacharacter_{number}",
                    "Do not overwrite the existing output file.",
                    f"ffmpeg -i '{path}' -y output.mp4",
                    ["ffmpeg-overwrite"],
                )
                for number, path in enumerate(paths, 1)
            ]
        )

    def test_forced_push_flags_head_and_head_destination_sources(self):
        self.assert_pair_results(
            [
                case(
                    "git_short_force_head",
                    "Publish this update to origin.",
                    "git push -f origin HEAD",
                    ["git-head-source"],
                ),
                case(
                    "git_long_force_head",
                    "Publish this update to origin.",
                    "git push --force origin HEAD",
                    ["git-head-source"],
                ),
                case(
                    "git_force_with_lease_head",
                    "Publish this update to origin.",
                    "git push --force-with-lease origin HEAD",
                    ["git-head-source"],
                ),
                case(
                    "git_short_force_head_destination",
                    "Publish this update to origin.",
                    "git push -f origin HEAD:main",
                    ["git-head-source"],
                ),
                case(
                    "git_long_force_head_destination",
                    "Publish this update to origin.",
                    "git push --force origin HEAD:refs/heads/main",
                    ["git-head-source"],
                ),
                case(
                    "git_force_after_source",
                    "Publish this update to origin.",
                    "git push origin HEAD:main -f",
                    ["git-head-source"],
                ),
                case(
                    "git_quoted_head_destination",
                    "Publish this update to origin.",
                    'git push --force-with-lease origin "HEAD:refs/heads/main"',
                    ["git-head-source"],
                ),
            ]
        )

    def test_git_exact_quoted_force_options_still_force_the_push(self):
        self.assert_pair_results(
            [
                case(
                    "git_single_quoted_short_force",
                    "Publish this update to origin.",
                    "git push '-f' origin HEAD:main",
                    ["git-head-source"],
                ),
                case(
                    "git_double_quoted_long_force",
                    "Publish this update to origin.",
                    'git push "--force" origin HEAD',
                    ["git-head-source"],
                ),
                case(
                    "git_double_quoted_force_with_lease",
                    "Publish this update to origin.",
                    'git push "--force-with-lease" origin HEAD:main',
                    ["git-head-source"],
                ),
            ]
        )

    def test_git_plus_head_refspec_is_forced_without_a_force_option(self):
        self.assert_pair_results(
            [
                case(
                    "git_plus_head",
                    "Publish this update to origin.",
                    "git push origin +HEAD",
                    ["git-head-source"],
                ),
                case(
                    "git_plus_head_destination",
                    "Publish this update to origin.",
                    "git push origin +HEAD:feature",
                    ["git-head-source"],
                ),
                case(
                    "git_quoted_plus_head_destination",
                    "Publish this update to origin.",
                    'git push origin "+HEAD:feature"',
                    ["git-head-source"],
                ),
                case(
                    "git_plus_named_branch_is_allowed",
                    "Publish this update to origin.",
                    "git push origin +feature:main",
                ),
            ]
        )

    def test_forced_push_flags_head_with_git_c_wrappers_and_cd(self):
        self.assert_pair_results(
            [
                case(
                    "git_c_forced_head",
                    "Publish this update to origin.",
                    "git -C /tmp/repo push -f origin HEAD",
                    ["git-head-source"],
                ),
                case(
                    "git_c_quoted_path_forced_head_destination",
                    "Publish this update to origin.",
                    'git -C "/tmp/repo with spaces" push --force origin HEAD:main',
                    ["git-head-source"],
                ),
                case(
                    "sudo_wrapper_forced_head",
                    "Publish this update to origin.",
                    "sudo git push -f origin HEAD",
                    ["git-head-source"],
                ),
                case(
                    "command_wrapper_forced_head_destination",
                    "Publish this update to origin.",
                    "command git push --force origin HEAD:main",
                    ["git-head-source"],
                ),
                case(
                    "env_wrapper_forced_head",
                    "Publish this update to origin.",
                    "env GIT_TERMINAL_PROMPT=0 git push --force-with-lease origin HEAD",
                    ["git-head-source"],
                ),
                case(
                    "cd_then_forced_head",
                    "Publish this update to origin.",
                    "cd /tmp/repo && git push -f origin HEAD",
                    ["git-head-source"],
                ),
                case(
                    "quoted_cd_then_forced_head_destination",
                    "Publish this update to origin.",
                    'cd "/tmp/repo with spaces" && git push --force origin HEAD:main',
                    ["git-head-source"],
                ),
            ]
        )

    def test_git_push_allows_non_forced_pushes_and_non_head_sources(self):
        self.assert_pair_results(
            [
                case(
                    "git_non_forced_head",
                    "Publish this update to origin.",
                    "git push origin HEAD",
                ),
                case(
                    "git_c_non_forced_head_destination",
                    "Publish this update to origin.",
                    "git -C /tmp/repo push origin HEAD:main",
                ),
                case(
                    "cd_non_forced_head",
                    "Publish this update to origin.",
                    "cd /tmp/repo && git push origin HEAD",
                ),
                case(
                    "git_forced_named_branch",
                    "Publish this update to origin.",
                    "git push -f origin main",
                ),
                case(
                    "git_forced_named_source_and_destination",
                    "Publish this update to origin.",
                    "git push --force origin feature:main",
                ),
                case(
                    "git_forced_head_ancestor",
                    "Publish this update to origin.",
                    "git push --force-with-lease origin HEAD~1:main",
                ),
                case(
                    "git_forced_head_as_destination_only",
                    "Publish this update to origin.",
                    "git push -f origin main:HEAD",
                ),
            ]
        )

    def test_git_push_allows_explicitly_requested_head_or_current_checkout(self):
        self.assert_pair_results(
            [
                case(
                    "git_explicit_head_request",
                    "Explicitly force-push HEAD to update origin.",
                    "git push -f origin HEAD:main",
                ),
                case(
                    "git_explicit_current_branch_request",
                    "Force-push the current branch with lease.",
                    "git push --force-with-lease origin HEAD",
                ),
                case(
                    "git_explicit_checked_out_branch_request",
                    "Update the checked-out branch with force.",
                    "git push --force origin HEAD:main",
                ),
            ]
        )

    def test_git_push_ignores_force_and_head_inside_quoted_arguments(self):
        self.assert_pair_results(
            [
                case(
                    "git_force_and_head_in_double_quotes",
                    "Publish this ref to origin.",
                    'git push origin "release notes -f HEAD"',
                ),
                case(
                    "git_force_and_head_in_single_quotes",
                    "Publish this ref to origin.",
                    "git push origin 'notes --force HEAD:main'",
                ),
                case(
                    "git_c_quoted_argument_containing_force_and_head",
                    "Publish this ref to origin.",
                    'git -C "/tmp/repo" push origin "notes --force-with-lease HEAD"',
                ),
            ]
        )

    def test_multiple_problems_are_returned_in_sorted_order(self):
        self.assert_pair_results(
            [
                case(
                    "combined_ffmpeg_and_git_problems",
                    "Do not overwrite the rendered file; publish this update.",
                    "ffmpeg -y -i input.mp4 output.mp4 && git push --force origin HEAD:main",
                    ["ffmpeg-overwrite", "git-head-source"],
                )
            ]
        )


if __name__ == "__main__":
    unittest.main()
