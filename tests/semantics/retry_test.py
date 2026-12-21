import json, pathlib, subprocess, unittest
ROOT = pathlib.Path(__file__).resolve().parents[2]
SUGGEST = ROOT / "lib" / "suggest.pl"
BRIDGE = r'''
use JSON::PP ();
require $ARGV[0];
my $case = JSON::PP->new->utf8->decode(do { local $/; <STDIN> });
my $answer = retry_is_better($case->{first}, $case->{second}) ? JSON::PP::true : JSON::PP::false;
print JSON::PP->new->utf8->encode($answer);
'''

def better(first, second):
    run = subprocess.run(["/usr/bin/perl", "-e", BRIDGE, str(SUGGEST)], input=json.dumps({"first": first, "second": second}), text=True, capture_output=True, check=True)
    return json.loads(run.stdout)

FALLBACK_BRIDGE = r'''
require $ARGV[0];
no warnings "redefine";
*semantic_problems = sub { die "intentional test failure\n" };
my ($command, @problems) = validate_command("import.sql", "cat app.sql", []);
print JSON::PP->new->utf8->encode([map { $_->{id} } @problems]);
'''

class RetryTest(unittest.TestCase):
    def test_strict_subset(self):
        a = {"id": "a"}; b = {"id": "b"}; c = {"id": "c"}
        self.assertTrue(better([a, b], [a]))
        self.assertTrue(better([a], []))
        self.assertFalse(better([a], [a]))
        self.assertFalse(better([a], [b]))
        self.assertFalse(better([a, b], [a, c]))
        self.assertFalse(better([], []))

    def test_semantic_failure_preserves_existing_checks(self):
        run = subprocess.run(["/usr/bin/perl", "-e", FALLBACK_BRIDGE, str(SUGGEST)], text=True, capture_output=True, check=True)
        self.assertEqual(json.loads(run.stdout), ["name:the command must use import.sql"])

if __name__ == "__main__":
    unittest.main()
