#!/usr/bin/env python3
"""Development fixtures for the evaluation-only missing-input detector."""

import pathlib
import tempfile
import unittest

from detector import find_missing_inputs, note_for


class DetectorTest(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="missing-path-detector-")
        self.root = pathlib.Path(self.temporary.name).resolve()
        self.cwd = self.root / "work"
        self.home = self.root / "home"
        self.cwd.mkdir()
        self.home.mkdir()

    def tearDown(self):
        self.temporary.cleanup()

    def make_file(self, name, home=False):
        path = (self.home if home else self.cwd) / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("data\n", encoding="utf-8")

    def assert_finding(self, command, expected):
        actual = find_missing_inputs(command, self.cwd, self.home)
        if expected is None:
            self.assertEqual(actual, [], command)
        else:
            self.assertEqual(actual, [expected], command)

    def test_reads_a_missing_quoted_input(self):
        self.assert_finding("cat 'missing file.txt'", "missing file.txt")

    def test_existing_input_is_quiet(self):
        self.make_file("present file.txt")
        self.assert_finding("cat 'present file.txt'", None)

    def test_output_paths_are_not_inputs(self):
        self.make_file("input.txt")
        self.assert_finding("cp input.txt new-output.txt", None)
        self.assert_finding("sort -o new-output.txt input.txt", None)

    def test_glob_with_no_matches_is_reported(self):
        self.assert_finding("cat *.missing", "*.missing")

    def test_glob_with_a_match_is_quiet(self):
        self.make_file("present.txt")
        self.assert_finding("cat *.txt", None)

    def test_existing_literal_glob_characters_are_quiet(self):
        self.make_file("file[1].txt")
        self.assert_finding("cat 'file[1].txt'", None)

    def test_quoted_tilde_is_not_expanded(self):
        self.make_file("~/present.txt")
        self.assert_finding("cat '~/present.txt'", None)
        self.assert_finding('cat "~/present.txt"', None)
        self.assert_finding("cat \\~/present.txt", None)

    def test_symlink_cannot_escape_the_case(self):
        outside = self.root / "outside"
        outside.mkdir()
        (self.cwd / "link").symlink_to(outside, target_is_directory=True)
        self.assert_finding("cat link/absent.txt", None)

    def test_parenthesized_glob_qualifiers_are_skipped(self):
        self.make_file("present.txt")
        self.assert_finding("cat *.txt(N)", None)
        self.assert_finding("cat *.txt(e:touch should-not-exist:)", None)
        self.assertFalse((self.cwd / "should-not-exist").exists())

    def test_tilde_uses_the_case_home(self):
        self.assert_finding("cat ~/missing.txt", "~/missing.txt")
        self.make_file("present.txt", home=True)
        self.assert_finding("cat ~/present.txt", None)

    def test_dynamic_and_unknown_commands_are_quiet(self):
        self.assert_finding("cat $(print missing.txt)", None)
        self.assert_finding("unknown-tool missing.txt", None)

    def test_dynamic_text_is_never_executed(self):
        self.assert_finding("cat $(touch should-not-exist)", None)
        self.assert_finding("cat *(e:touch should-not-exist:)", None)
        self.assertFalse((self.cwd / "should-not-exist").exists())

    def test_input_redirection_is_checked(self):
        self.assert_finding("wc -l < missing.txt", "missing.txt")

    def test_output_redirection_is_quiet(self):
        self.assert_finding("print data > missing.txt", None)

    def test_created_file_can_be_read_later(self):
        self.assert_finding("touch new.txt && cat new.txt", None)
        self.assert_finding("print data > new.txt && cat new.txt", None)

    def test_existence_test_is_not_a_read_error(self):
        self.assert_finding("[ -e missing.txt ] || print missing", None)
        self.assert_finding("test -f missing.txt || print missing", None)
        self.assert_finding("[ -d missing-dir ] && find missing-dir", None)
        self.assert_finding("[ -r missing.txt ] && cat missing.txt", None)

    def test_stock_option_values_are_not_file_operands(self):
        self.assert_finding("du -d 1 .", None)
        self.assert_finding("du -I '*.tmp' .", None)
        self.assert_finding("ls -D %Y .", None)

    def test_common_readers_report_missing_operands(self):
        for command in (
            "head -n 5 missing.txt",
            "tail -n 5 missing.txt",
            "wc -l missing.txt",
            "file missing.txt",
            "stat -f %z missing.txt",
            "du -h missing.txt",
            "ls -l missing.txt",
        ):
            with self.subTest(command=command):
                self.assert_finding(command, "missing.txt")

    def test_copy_and_move_check_sources_but_not_destination(self):
        self.assert_finding("cp missing.txt output.txt", "missing.txt")
        self.assert_finding("mv missing.txt output.txt", "missing.txt")
        self.make_file("input.txt")
        self.assert_finding("cp input.txt output.txt", None)

    def test_rm_without_force_checks_operands(self):
        self.assert_finding("rm missing.txt", "missing.txt")
        self.assert_finding("rm -f missing.txt", None)

    def test_find_checks_starting_directory_only(self):
        self.assert_finding("find missing-dir -type f", "missing-dir")
        self.make_file("dir/file.txt")
        self.assert_finding("find dir -name missing.txt", None)

    def test_sort_excludes_output_option_value(self):
        self.assert_finding("sort -o sorted.txt missing.txt", "missing.txt")
        self.make_file("input.txt")
        self.assert_finding("sort -t , -k 2 input.txt", None)

    def test_uniq_has_one_input_and_one_output(self):
        self.assert_finding("uniq missing.txt output.txt", "missing.txt")
        self.make_file("input.txt")
        self.assert_finding("uniq input.txt output.txt", None)

    def test_grep_skips_pattern_and_checks_files(self):
        self.assert_finding("grep pattern missing.txt", "missing.txt")
        self.assert_finding("grep -e pattern missing.txt", "missing.txt")
        self.make_file("input.txt")
        self.assert_finding("grep -f patterns.txt input.txt", "patterns.txt")
        self.make_file("patterns.txt")
        self.assert_finding("grep -f patterns.txt input.txt", None)
        self.assert_finding("grep -f patterns.txt missing.txt", "missing.txt")

    def test_sed_skips_script_and_checks_files(self):
        self.assert_finding("sed -n '5p' missing.txt", "missing.txt")
        self.make_file("input.txt")
        self.assert_finding("sed -f script.sed input.txt", "script.sed")
        self.make_file("script.sed")
        self.assert_finding("sed -f script.sed input.txt", None)

    def test_cut_checks_file_operands(self):
        self.assert_finding("cut -d , -f 2 missing.csv", "missing.csv")

    def test_git_dash_c_checks_directory(self):
        self.assert_finding("git -C missing-repo status", "missing-repo")

    def test_ffmpeg_dash_i_checks_input(self):
        self.assert_finding("ffmpeg -i missing.mov output.mp4", "missing.mov")
        self.make_file("input.mov")
        self.assert_finding("ffmpeg -i input.mov output.mp4", None)

    def test_shell_script_is_an_input_but_inline_code_is_skipped(self):
        self.assert_finding("zsh missing.zsh", "missing.zsh")
        self.assert_finding("zsh -c 'cat missing.txt'", None)

    def test_cd_is_checked_and_later_commands_are_not_guessed(self):
        self.assert_finding("cd missing-dir && cat later.txt", "missing-dir")
        self.make_file("existing-dir/present.txt")
        self.assert_finding("cd existing-dir && cat later.txt", None)

    def test_absolute_paths_outside_case_home_are_skipped(self):
        self.assert_finding("cat /outside/the/case/missing.txt", None)

    def test_relative_and_tilde_paths_cannot_escape_the_case(self):
        self.assert_finding("cat ../absent.txt", None)
        self.assert_finding("cat subdir/../../absent.txt", None)
        self.assert_finding("cat ~/../../absent.txt", None)

    def test_absolute_path_inside_case_home_is_checked(self):
        missing = self.home / "missing.txt"
        self.assert_finding(f"cat {missing}", str(missing))

    def test_standard_input_and_devices_are_skipped(self):
        self.assert_finding("cat -", None)
        self.assert_finding("cat /dev/null", None)

    def test_unmatched_quotes_are_skipped(self):
        self.assert_finding("cat 'missing.txt", None)
        self.assert_finding("cat foo'bar", None)
        self.assert_finding('cat foo"bar', None)

    def test_comments_are_skipped_conservatively(self):
        self.make_file("existing.txt")
        self.assert_finding("cat existing.txt # comment", None)

    def test_trailing_continuations_are_skipped(self):
        self.assert_finding("cat missing.txt &&", None)
        self.assert_finding("cat missing.txt |", None)

    def test_missing_redirection_target_is_skipped(self):
        self.assert_finding("cat missing.txt >", None)

    def test_note_contains_one_finding(self):
        self.assertEqual(
            note_for("cat missing.txt", self.cwd, self.home),
            "missing input: missing.txt",
        )
        self.assertEqual(note_for("print hello", self.cwd, self.home), "")


if __name__ == "__main__":
    unittest.main()
