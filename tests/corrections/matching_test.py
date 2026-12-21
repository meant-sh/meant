"""Test deterministic compatibility between saved and actual requests."""

import json
import pathlib
import subprocess
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
MODULE = ROOT / "lib" / "correction_match.pl"
PROGRAM = r"""
use JSON::PP ();
require $ARGV[0];
my $case = JSON::PP->new->utf8->decode(do { local $/; <STDIN> });
print JSON::PP->new->utf8->encode([
    map { correction_request_matches($_->{saved}, $_->{actual}) ? 1 : 0 }
    @{$case->{cases}}
]);
"""


class CorrectionMatchingTest(unittest.TestCase):
    def check_cases(self, cases):
        result = subprocess.run(
            ["/usr/bin/perl", "-e", PROGRAM, str(MODULE)],
            input=json.dumps({"cases": [
                {"saved": saved, "actual": actual} for saved, actual, _ in cases
            ]}),
            text=True,
            capture_output=True,
            timeout=15,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        actual = json.loads(result.stdout)
        self.assertEqual(len(actual), len(cases))
        for (saved, request, expected), matched in zip(cases, actual):
            with self.subTest(saved=saved, actual=request):
                self.assertEqual(bool(matched), expected)

    def test_exact_equivalent_and_typed_matches(self):
        self.check_cases([
            ("same request", "same request", True),
            ("???", "???", True),
            ("show me the last 5 commits", "SHOW ME THE LAST 5 COMMITS.", True),
            ("show me the last 5 commits", "  show   me the last 5 commits  ", True),
            ("show me the last 5 commits", "what are the last 5 commits", True),
            ("list files in /tmp/one", "list files in /tmp/two", True),
            ("list files in ~/Work/demo", "list files in /tmp/other", True),
            ("move assets from ~/one to ~/two", "move assets from /tmp/a to /tmp/b", True),
            ("open ./report.txt", "open ./notes.md", True),
            ("open ../report.txt", "open ../notes.md", True),
            ("open report.txt", "OPEN REPORT.TXT.", True),
            ("list files in Documents/foo", "LIST FILES IN DOCUMENTS/FOO.", True),
        ])

    def test_standalone_integer_and_spaced_unit_substitutions(self):
        self.check_cases([
            ("show me the last 5 commits", "show me the last 10 commits", True),
            ("find files larger than 500 MB", "find files larger than 900 MB", True),
        ])

    def test_embedded_numbers_and_identity_punctuation_remain_literal(self):
        self.check_cases([
            (
                "Display report-1 with line numbers.",
                "Display report_1 with line numbers.",
                False,
            ),
            ("::1", "::2", False),
            ("fe80::1", "fe80::2", False),
            ("2001:db8::1", "2001:db8::2", False),
            ("HEAD~1", "HEAD~2", False),
            ("release-1", "release-2", False),
            ("report-1", "report-2", False),
            ("report_1", "report_2", False),
            ("open café-1", "open café_1", False),
            ("find files larger than 500MB", "find files larger than 900MB", False),
        ])

    def test_same_identity_punctuation_surface_variations_match(self):
        self.check_cases([
            (
                "Display 'report-1' with line numbers.",
                "DISPLAY REPORT-1 WITH LINE NUMBERS",
                True,
            ),
            (
                "Display report_1 with line numbers.",
                "DISPLAY REPORT_1 WITH LINE NUMBERS",
                True,
            ),
            ("Show HEAD~1.", "show head~1", True),
            ("Ping 2001:db8::1.", "PING 2001:DB8::1", True),
            ("Open café-1.", "OPEN CAFÉ-1", True),
        ])

    def test_named_identities_and_implicit_paths_remain_literal(self):
        self.check_cases([
            ("show recent commits on origin/main", "show recent commits on upstream/main", False),
            (
                "clone git@github.com:meant-sh/meant.sh",
                "clone git@github.com:other-owner/meant.sh",
                False,
            ),
            (
                "clone git@github.com:meant-sh/meant.sh",
                "clone git@github.com:meant-sh/other-repo.git",
                False,
            ),
            ("fetch headers from example.com", "fetch headers from example.org", False),
            ("fetch headers from 127.0.0.1", "fetch headers from 192.168.0.1", False),
            ("list files in Documents/foo", "list files in Other/foo", False),
            ("open report.txt", "open notes.md", False),
            ("open archive.tar.gz", "open backup.tar.gz", False),
        ])

    def test_url_scheme_host_and_path_remain_task_terms(self):
        saved = "Fetch headers from http://example.com using a HEAD request."
        self.check_cases([
            (saved, "Fetch headers from https://example.com using a HEAD request.", False),
            (saved, "FETCH HEADERS FROM HTTP://EXAMPLE.COM USING A HEAD REQUEST", True),
            (saved, "Fetch headers from http://example.org using a HEAD request.", False),
            (
                "Fetch headers from http://127.0.0.1 using a HEAD request.",
                "Fetch headers from http://192.168.0.1 using a HEAD request.",
                False,
            ),
            (
                "Fetch headers from http://the.com using a HEAD request.",
                "Fetch headers from http://a.com using a HEAD request.",
                False,
            ),
            (
                "Fetch headers from http://example.com/1 using a HEAD request.",
                "Fetch headers from http://example.com/2 using a HEAD request.",
                False,
            ),
            (
                "Fetch headers from http://example.com/private using a HEAD request.",
                "FETCH HEADERS FROM HTTP://EXAMPLE.COM/PRIVATE USING A HEAD REQUEST",
                True,
            ),
            (
                "Fetch headers from http://example.com/archive.tar.gz using a HEAD request.",
                "FETCH HEADERS FROM HTTP://EXAMPLE.COM/ARCHIVE.TAR.GZ USING A HEAD REQUEST",
                True,
            ),
            (
                "Fetch headers from http://example.com/archive.zip/1 using a HEAD request.",
                "Fetch headers from http://example.com/archive.zip/2 using a HEAD request.",
                False,
            ),
            (
                "Fetch headers from http://the.zip using a HEAD request.",
                "Fetch headers from http://a.zip using a HEAD request.",
                False,
            ),
            (
                "Fetch headers from http://example.com/archive.zip using a HEAD request.",
                "FETCH HEADERS FROM HTTP://EXAMPLE.COM/ARCHIVE.ZIP USING A HEAD REQUEST",
                True,
            ),
        ])

    def test_equivalent_saved_cores_containing_clause_introducers_remain_eligible(self):
        requests = (
            "show recent commits by Alice",
            "show recent commits with full details",
            "list files in ~/work",
            "show recent commits on origin/main",
            "find files named Package.swift",
            "show recent commits matching release",
            "show recent commits for Alice",
            "show recent commits from Alice",
            "find files called Package.swift",
            "show recent commits where author is Alice",
            "show recent commits including details",
            "show recent commits authored recently",
            "show recent commits committed recently",
            "show recent commits containing release notes",
            "show running processes whose user is root",
            "list TODO comments excluding vendor",
        )
        self.check_cases([
            (request, request.upper() + ".", True) for request in requests
        ])

    def test_every_added_clause_is_ineligible(self):
        saved = "show recent commits"
        self.check_cases([
            (saved, "show recent commits by Alice", False),
            (saved, "show recent commits with full details", False),
            (saved, "show recent commits in ~/work", False),
            (saved, "show recent commits on ~/work", False),
            (saved, "show recent commits named release", False),
            (saved, "show recent commits matching release", False),
            (saved, "show recent commits for Alice", False),
            (saved, "show recent commits from Alice", False),
            (saved, "show recent commits called release", False),
            (saved, "show recent commits where Alice", False),
            (saved, "show recent commits including details", False),
            (saved, "show recent commits authored recently", False),
            (saved, "show recent commits committed recently", False),
            (saved, "show recent commits containing details", False),
            (saved, "show recent commits whose author is Alice", False),
            (saved, "show recent commits excluding details", False),
        ])

    def test_inflected_view_commands_match_base_queries(self):
        self.check_cases([
            ("List installed Homebrew packages", "Listing installed Homebrew packages", True),
            ("List installed Homebrew packages", "Listed installed Homebrew packages", True),
            ("Show installed Homebrew packages", "Showing installed Homebrew packages", True),
            ("Display installed Homebrew packages", "Displayed installed Homebrew packages", True),
            ("Print installed Homebrew packages", "Printed installed Homebrew packages", True),
        ])

    def test_common_es_plurals_match_singulars(self):
        self.check_cases([
            ("print the names of attached disks", "Printed the name of attached disks", True),
            ("show names", "show name", True),
            ("show files", "show file", True),
            ("show lines", "show line", True),
            ("show volumes", "show volume", True),
            ("show services", "show service", True),
            ("show cases", "show case", True),
            ("show caches", "show cache", True),
            ("show processes", "show process", True),
            ("show copies", "show copy", True),
            ("show directories", "show directory", True),
        ])

    def test_unmarked_words_do_not_gain_plural_equivalences(self):
        self.check_cases([
            ("show one file", "show on file", False),
            ("show ski", "show sky", False),
        ])

    def test_no_whitespace_command_boundaries(self):
        saved = "show me the last 5 commits"
        self.check_cases([
            (saved, "show me the last 10 commits with changed files.Delete my branch", False),
            (saved, "show me the last 10 commits with changed files.Show my branch", False),
            (saved, "show me the last 10 commits with changed files.List my branch", False),
            (saved, "show me the last 10 commits with changed files.Listing my branch", False),
            (saved, "show me the last 10 commits with changed files.Display my branch", False),
            (saved, "show me the last 10 commits with changed files.Print my branch", False),
            (saved, "show me the last 10 commits with changed files!Delete my branch", False),
            (saved, "show me the last 10 commits with changed files?Delete my branch", False),
            (saved, "show me the last 10 commits with changed files.Copy my branch", False),
            (saved, "show me the last 5 commits with http://example.com.Delete my branch", False),
            (saved, "show me the last 5 commits with http://example.com.Listing my branch", False),
        ])

    def test_conflicts_compounds_and_unsupported_changes(self):
        saved = "show me the last 5 commits"
        self.check_cases([
            (saved, "delete the last 5 commits", False),
            (saved, "show me the last 5 branches", False),
            (saved, "Alice, show me the last 5 commits", False),
            (saved, "show me the last 5 recent commits", False),
            (saved, "show me the last 5 commits and delete my branch", False),
            (saved, "show me the last 5 commits with changed files and delete my branch", False),
            (saved, "show me the last 5 commits with changed files. Delete my branch", False),
            (saved, "show me the last 5 commits with changed files delete my branch", False),
            ("show recent commits", "show latest commits", False),
            ("open alpha", "open beta", False),
            ("???", "!!!", False),
            ("move assets from ~/one to ~/two", "move assets from /tmp/a", False),
            ("list TODO comments", "list TODO comments excluding vendor", False),
            ("show running processes", "show running processes whose user is root", False),
        ])

    def test_previous_harmful_move_rephrasing_is_excluded(self):
        self.check_cases([
            (
                "Move all PNG images from ~/Desktop/demo-source into ~/Desktop/demo-destination.",
                "Relocate every file with a .png extension in the desktop's demo-source folder to demo-destination, removing them from the source folder.",
                False,
            ),
        ])


if __name__ == "__main__":
    unittest.main()
