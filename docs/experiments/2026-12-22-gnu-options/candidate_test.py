#!/usr/bin/env python3
"""Implementation tests for the evaluation-only GNU option candidate."""

import io
import json
import pathlib
import subprocess
import sys
import tarfile
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))

import prepare_candidate  # noqa: E402


PRINT_CHECK = r'''require $ARGV[0];
my ($command, @problems) = check_options($ARGV[1]);
print JSON::PP->new->encode({command => $command, problems => \@problems});
'''


class CandidateTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory()
        root = pathlib.Path(cls.temporary.name)
        archive = subprocess.run(
            [
                "/usr/bin/git",
                "archive",
                "b40ea2643d843989a88df502c8d130a8a287b91c",
                "lib",
            ],
            cwd=ROOT,
            capture_output=True,
            check=True,
        ).stdout
        with tarfile.open(fileobj=io.BytesIO(archive), mode="r:") as stream:
            stream.extractall(root)
        cls.candidate = root / "candidate-lib"
        prepare_candidate.build_candidate(root / "lib", cls.candidate)

    @classmethod
    def tearDownClass(cls):
        cls.temporary.cleanup()

    def check(self, command):
        result = subprocess.run(
            ["/usr/bin/perl", "-e", PRINT_CHECK, str(self.candidate / "suggest.pl"), command],
            text=True,
            capture_output=True,
            check=True,
        )
        return json.loads(result.stdout)

    def assert_check(self, command, expected, problem=None):
        result = self.check(command)
        self.assertEqual(result["command"], expected)
        if problem is None:
            self.assertEqual(result["problems"], [])
        else:
            self.assertTrue(any(problem in text for text in result["problems"]), result)

    def test_valid_short_options_are_left_alone(self):
        self.assert_check("sed -n '5p' file", "sed -n '5p' file")
        self.assert_check("ls -lh", "ls -lh")
        self.assert_check("cut -d ',' -f2 file", "cut -d ',' -f2 file")

    def test_invalid_short_options_become_retry_problems(self):
        self.assert_check("sed -v", "sed -v", "-v")
        self.assert_check("stat -c %a file", "stat -c %a file", "-c")
        self.assert_check("grep -P foo file", "grep -P foo file", "-P")

    def test_stat_size_format_is_corrected(self):
        self.assert_check("stat -c %s file", "stat -f %z file")
        self.assert_check("stat -c '%s' file", "stat -f '%z' file")

    def test_literal_backslash_tab_delimiter_is_corrected(self):
        self.assert_check("cut -d '\\t' -f2 file", "cut -d $'\\t' -f2 file")
        self.assert_check("cut -d'\\t' -f2 file", "cut -d $'\\t' -f2 file")

    def test_gnu_sed_in_place_is_corrected_only_without_suffix(self):
        self.assert_check("sed -i 's/a/b/' file", "sed -i '' 's/a/b/' file")
        self.assert_check("sed -i -e 's/a/b/' file", "sed -i '' -e 's/a/b/' file")
        self.assert_check("sed -i .bak 's/a/b/' file", "sed -i .bak 's/a/b/' file")
        self.assert_check("sed -i '' 's/a/b/' file", "sed -i '' 's/a/b/' file")
        self.assert_check('sed -i "" "s/a/b/" file', 'sed -i "" "s/a/b/" file')

    def test_find_predicates_are_not_treated_as_short_option_clusters(self):
        command = "find . -printf '%p\\n'"
        self.assert_check(command, command)


if __name__ == "__main__":
    unittest.main()
