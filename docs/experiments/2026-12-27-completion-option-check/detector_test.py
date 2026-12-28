#!/usr/bin/env python3
"""Implementation tests for the evaluation-only completion option detector."""

import pathlib
import sys
import unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import detector  # noqa: E402


class DetectorTest(unittest.TestCase):
    def check(self, command, enabled_tools=None):
        self.assertTrue(callable(getattr(detector, "check", None)), "check() is missing")
        return detector.check(command, enabled_tools)

    def assert_result(self, command, options=(), checked=True, enabled_tools=None):
        result = self.check(command, enabled_tools)
        self.assertEqual(result["command"], command)
        self.assertEqual(result["checked"], checked)
        self.assertEqual([warning["option"] for warning in result["warnings"]], list(options))
        for warning in result["warnings"]:
            self.assertEqual(warning["tool"], command.split()[0].strip("'\""))
        return result

    def test_audit_allowlist_enables_only_head_and_stat(self):
        enabled = {"head", "stat"}
        for tool in ("head", "stat"):
            with self.subTest(tool=tool, allowed=True):
                self.assert_result(f"{tool} -Z file", ["-Z"], enabled_tools=enabled)
        for tool in ("cut", "tail"):
            with self.subTest(tool=tool, allowed=False):
                self.assert_result(f"{tool} -Z file", checked=False, enabled_tools=enabled)

    def test_invalid_single_option_for_each_target_tool(self):
        for tool in ("cut", "head", "stat", "tail"):
            with self.subTest(tool=tool):
                self.assert_result(f"{tool} -Z file", ["-Z"])

    def test_valid_clusters_are_accepted(self):
        self.assert_result("cut -ns file")
        self.assert_result("stat -Ln file")
        self.assert_result("tail -qr file")

    def test_required_arguments_work_separately_and_attached(self):
        for command in (
            "cut -d , -f 1 file",
            "cut -d, -f1 file",
            "head -n -5 file",
            "head -n5 file",
            "stat -f %z file",
            "stat -f%z file",
            "tail -n +2 file",
            "tail -n+2 file",
        ):
            with self.subTest(command=command):
                self.assert_result(command)

    def test_dash_prefixed_option_arguments_are_not_options(self):
        self.assert_result("cut -d -Z -f 1 file")
        self.assert_result("cut -d '-Z' -f 1 file")
        self.assert_result("stat -f -Z file")
        self.assert_result("tail -n -Z file")

    def test_attached_argument_ends_its_option_cluster(self):
        self.assert_result("cut -dZ file")
        self.assert_result("cut -sf 1 file")
        self.assert_result("cut -fs 1 file")
        self.assert_result("stat -fZ file")

    def test_invalid_letter_inside_a_cluster_is_reported(self):
        self.assert_result("stat -LnZ file", ["-Z"])
        self.assert_result("cut -nsZ file", ["-Z"])
        self.assert_result("tail -qrZ file", ["-Z"])

    def test_only_the_first_invalid_option_is_reported(self):
        result = self.assert_result("stat -ZY file", ["-Z"])
        self.assertEqual(len(result["warnings"]), 1)

    def test_quoting_does_not_hide_an_option_from_the_shell(self):
        self.assert_result("stat '-Z' file", ["-Z"])
        self.assert_result("stat '-f' '%z' file")

    def test_checking_stops_at_the_first_operand(self):
        self.assert_result("stat file -Z")
        self.assert_result("cut -f 1 file -Z")
        self.assert_result("stat '' -Z")

    def test_checking_stops_at_end_of_options(self):
        self.assert_result("stat -- -Z")
        self.assert_result("cut -f 1 -- -Z")

    def test_long_options_make_the_command_out_of_scope(self):
        self.assert_result("stat --format=%z -Z", checked=False)
        self.assert_result("tail --follow=name -Z", checked=False)

    def test_outer_shell_syntax_is_skipped(self):
        for command in (
            "sudo stat -Z file",
            "FOO=1 stat -Z file",
            "stat -Z file | cat",
            "stat -Z file && head -n 1 file",
            "stat -Z file > out",
            "stat -Z \"$file\"",
            "stat -Z `other`",
            "stat -Z file\nhead -Z file",
        ):
            with self.subTest(command=command):
                self.assert_result(command, checked=False)

    def test_non_target_and_pathed_commands_are_skipped(self):
        self.assert_result("grep -Z file", checked=False)
        self.assert_result("/usr/bin/stat -Z file", checked=False)

    def test_unsupported_short_forms_are_skipped(self):
        self.assert_result("head -5 -Z file", checked=False)
        self.assert_result("stat -1Z file", checked=False)

    def test_malformed_quoting_is_skipped_without_raising(self):
        self.assert_result("stat '-Z", checked=False)

    def test_empty_input_is_skipped(self):
        self.assert_result("", checked=False)
        self.assert_result("   ", checked=False)


if __name__ == "__main__":
    unittest.main()
