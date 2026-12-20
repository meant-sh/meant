"""Test local storage for personal cookbook examples."""

import concurrent.futures
import json
import os
import pathlib
import stat
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
MODULE = ROOT / "lib" / "corrections.pl"

# Load the module as a library instead of running its command-line interface.
READ_EXAMPLES = r"""
require $ARGV[0];
my ($examples, $warning) = correction_examples();
print JSON::PP->new->utf8->canonical->encode({
    examples => $examples,
    warning => $warning,
});
"""


class CorrectionStorageTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.home = pathlib.Path(self.temp.name)
        self.env = os.environ.copy()
        self.env["HOME"] = str(self.home)
        self.file = self.home / ".local" / "share" / "meant" / "corrections.jsonl"

    def save_raw(self, value):
        """Pass personal values only on stdin, never in process arguments."""
        return subprocess.run(
            ["/usr/bin/perl", str(MODULE), "--save"],
            input=value,
            capture_output=True,
            env=self.env,
            timeout=15,
        )

    def save(self, request, command):
        return self.save_raw(request.encode("utf-8") + b"\0" + command.encode("utf-8"))

    def ensure(self, value=b"", env=None):
        return subprocess.run(
            ["/usr/bin/perl", str(MODULE), "--ensure"],
            input=value,
            capture_output=True,
            env=self.env if env is None else env,
            timeout=15,
        )

    def assert_ensure_result(self, result, expected):
        self.assertEqual(result.stdout, expected, result.stderr.decode("utf-8", "replace"))
        self.assertEqual(result.stderr, b"")
        self.assertEqual(result.returncode, 0)

    def sensitive_raw(self, value, module=MODULE):
        """Check sensitivity without putting either field in process arguments."""
        return subprocess.run(
            ["/usr/bin/perl", str(module), "--sensitive"],
            input=value,
            capture_output=True,
            env=self.env,
            timeout=15,
        )

    def sensitive(self, request, command, module=MODULE):
        return self.sensitive_raw(request.encode("utf-8") + b"\0" + command.encode("utf-8"), module)

    def assert_sensitive_result(self, result, expected):
        self.assertEqual(result.stdout, expected, result.stderr.decode("utf-8", "replace"))
        self.assertEqual(result.stderr, b"")
        self.assertEqual(result.returncode, 0)

    def assert_saved(self, request, command):
        result = self.save(request, command)
        self.assertEqual(result.stdout, b"ok\n", result.stderr.decode("utf-8", "replace"))
        self.assertEqual(result.stderr, b"")
        self.assertEqual(result.returncode, 0)

    def assert_save_fails(self, result):
        self.assertTrue(result.stdout.startswith(b"fail\t"), result.stdout)
        self.assertGreater(len(result.stdout), len(b"fail\t\n"))
        self.assertEqual(result.stderr, b"")

    def examples(self):
        result = subprocess.run(
            ["/usr/bin/perl", "-e", READ_EXAMPLES, str(MODULE)],
            capture_output=True,
            env=self.env,
            timeout=15,
        )
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))
        self.assertEqual(result.stderr, b"")
        return json.loads(result.stdout)

    def write_rows(self, rows):
        self.file.parent.mkdir(parents=True, mode=0o700)
        self.file.write_bytes(b"".join(json.dumps(row).encode("utf-8") + b"\n" for row in rows))

    def test_sensitive_safe_pair_is_clear(self):
        result = self.sensitive("list files", "ls -la")

        self.assert_sensitive_result(result, b"clear\n")

    def test_sensitive_recognized_credential_in_each_field(self):
        credential = "sk-ant-" + "a1B2" * 6
        pairs = {
            "request": (f"call claude with {credential}", "ls -la"),
            "command": ("list files", f"echo '{credential}'"),
        }
        for field, (request, command) in pairs.items():
            with self.subTest(field=field):
                self.assert_sensitive_result(self.sensitive(request, command), b"sensitive\n")

    def test_sensitive_placeholder_value_in_each_field(self):
        password = "Winter2026!"
        pairs = {
            "request": (f"extract it with password {password}", "ls -la"),
            "command": ("list files", f"echo '{password}'"),
        }
        for field, (request, command) in pairs.items():
            with self.subTest(field=field):
                self.assert_sensitive_result(self.sensitive(request, command), b"sensitive\n")

    def test_sensitive_invalid_input_fails_closed(self):
        invalid_inputs = {
            "empty input": b"",
            "missing command": b"request",
            "empty command": b"request\0",
            "empty request": b"\0command",
            "both empty": b"\0",
            "extra field": b"request\0command\0extra",
            "extra empty field": b"request\0command\0",
            "invalid UTF-8": b"request\0\xff",
        }
        for name, value in invalid_inputs.items():
            with self.subTest(kind=name):
                self.assert_sensitive_result(self.sensitive_raw(value), b"sensitive\n")

    def test_sensitive_missing_word_list_fails_closed(self):
        helper_dir = self.home / "helper-without-vocab"
        helper_dir.mkdir()
        module = helper_dir / "corrections.pl"
        module.write_bytes(MODULE.read_bytes())
        (helper_dir / "mask.pl").write_bytes((ROOT / "lib" / "mask.pl").read_bytes())
        request = "list files"
        command = "ls -la"

        result = self.sensitive(request, command, module)

        self.assert_sensitive_result(result, b"sensitive\n")
        for value in (request, command):
            self.assertNotIn(value.encode("utf-8"), result.stdout)
            self.assertNotIn(value.encode("utf-8"), result.stderr)

    def test_sensitive_check_does_not_touch_storage(self):
        row = {"request": "keep", "command": "keep this"}
        self.write_rows([row])
        before = self.file.read_bytes()

        self.assert_sensitive_result(self.sensitive("list files", "ls -la"), b"clear\n")

        self.assertEqual(self.file.read_bytes(), before)

    def test_sensitive_output_does_not_echo_values(self):
        credential = "sk-ant-" + "a1B2" * 6
        password = "Winter2026!"

        result = self.sensitive(f"call claude with {credential}", f"echo '{password}'")

        self.assert_sensitive_result(result, b"sensitive\n")
        for value in (credential, password):
            self.assertNotIn(value.encode("utf-8"), result.stdout)
            self.assertNotIn(value.encode("utf-8"), result.stderr)

    def test_round_trip_and_permissions(self):
        request = "show \"quotes\"\tand \\slashes\nwith café and ☃"
        command = "printf '%s\\n' \"a\tb\" && printf 'second line\\n' # ☃"

        self.assert_saved(request, command)

        self.assertEqual(
            self.examples(),
            {"examples": [{"request": request, "command": command}], "warning": ""},
        )
        self.assertEqual(stat.S_IMODE(self.file.parent.stat().st_mode), 0o700)
        self.assertEqual(stat.S_IMODE(self.file.stat().st_mode), 0o600)

    def test_duplicates_and_distinct_corrections(self):
        self.assert_saved("list files", "ls -la")
        self.assert_saved("list files", "ls -la")
        self.assert_saved("list files", "ls -lah")

        self.assertEqual(
            self.examples(),
            {
                "examples": [
                    {"request": "list files", "command": "ls -la"},
                    {"request": "list files", "command": "ls -lah"},
                ],
                "warning": "",
            },
        )

    def test_concurrent_saves(self):
        pairs = [(f"request {number}", f"command {number}") for number in range(20)]
        with concurrent.futures.ThreadPoolExecutor(max_workers=20) as pool:
            results = list(pool.map(lambda pair: self.save(*pair), pairs))

        for result in results:
            self.assertEqual(result.stdout, b"ok\n", result.stderr.decode("utf-8", "replace"))
            self.assertEqual(result.stderr, b"")
        rows = [json.loads(line) for line in self.file.read_bytes().splitlines()]
        self.assertEqual(len(rows), 20)
        self.assertEqual(
            {(row["request"], row["command"]) for row in rows},
            set(pairs),
        )

    def test_ensure_creates_empty_file_and_permissions(self):
        private_input = b"private request\0private command"

        result = self.ensure(private_input)

        self.assert_ensure_result(result, b"ok\n")
        self.assertEqual(self.file.read_bytes(), b"")
        self.assertEqual(stat.S_IMODE(self.file.parent.stat().st_mode), 0o700)
        self.assertEqual(stat.S_IMODE(self.file.stat().st_mode), 0o600)
        self.assertNotIn(private_input, result.stdout)

    def test_ensure_preserves_existing_and_malformed_bytes(self):
        contents = {
            "valid JSON": b'{"request":"keep","command":"keep this"}\n',
            "malformed text": b'not json\n{"request":\n',
            "unterminated final line": b'{"request":"last","command":"no newline"}',
        }
        self.file.parent.mkdir(parents=True)
        for name, expected in contents.items():
            with self.subTest(kind=name):
                self.file.write_bytes(expected)

                self.assert_ensure_result(self.ensure(), b"ok\n")

                self.assertEqual(self.file.read_bytes(), expected)

    def test_ensure_tightens_existing_permissions(self):
        expected = b'{"request":"keep","command":"keep this"}\n'
        self.file.parent.mkdir(parents=True, mode=0o777)
        self.file.parent.chmod(0o777)
        self.file.write_bytes(expected)
        self.file.chmod(0o666)

        self.assert_ensure_result(self.ensure(), b"ok\n")

        self.assertEqual(stat.S_IMODE(self.file.parent.stat().st_mode), 0o700)
        self.assertEqual(stat.S_IMODE(self.file.stat().st_mode), 0o600)
        self.assertEqual(self.file.read_bytes(), expected)

    def test_ensure_refuses_symlink_and_special_file(self):
        self.file.parent.mkdir(parents=True)
        target = self.home / "existing-target.jsonl"
        target_bytes = b'{"request":"private","command":"keep this"}\n'
        target.write_bytes(target_bytes)
        self.file.symlink_to(target)

        with self.subTest(kind="symbolic link"):
            result = self.ensure()
            self.assert_ensure_result(result, b"fail\tunsupported personal file\n")
            self.assertTrue(self.file.is_symlink())
            self.assertEqual(target.read_bytes(), target_bytes)
            self.assertNotIn(target_bytes, result.stdout)

        self.file.unlink()
        self.file.mkdir()
        with self.subTest(kind="directory"):
            self.assert_ensure_result(self.ensure(), b"fail\tunsupported personal file\n")
            self.assertTrue(self.file.is_dir())

        self.file.rmdir()
        os.mkfifo(self.file)
        with self.subTest(kind="FIFO"):
            self.assert_ensure_result(self.ensure(), b"fail\tunsupported personal file\n")
            self.assertTrue(stat.S_ISFIFO(self.file.lstat().st_mode))

    def test_ensure_requires_home_and_reports_fixed_errors(self):
        for name, home in (("unset", None), ("empty", "")):
            with self.subTest(kind=name):
                env = self.env.copy()
                if home is None:
                    env.pop("HOME")
                else:
                    env["HOME"] = home

                result = self.ensure(env=env)

                self.assert_ensure_result(result, b"fail\thome unavailable\n")

        private_bytes = b"private directory blocker 8f4c2d"
        self.file.parent.parent.mkdir(parents=True)
        self.file.parent.write_bytes(private_bytes)
        result = self.ensure()
        self.assert_ensure_result(result, b"fail\tcannot prepare personal directory\n")
        self.assertNotIn(private_bytes, result.stdout)
        self.assertNotIn(private_bytes, result.stderr)

    def test_ensure_and_concurrent_save_preserve_pair(self):
        pair = ("concurrent request", "concurrent command")
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            ensure_future = pool.submit(self.ensure)
            save_future = pool.submit(self.save, *pair)
            ensure_result = ensure_future.result(timeout=20)
            save_result = save_future.result(timeout=20)

        self.assert_ensure_result(ensure_result, b"ok\n")
        self.assertEqual(save_result.stdout, b"ok\n", save_result.stderr.decode("utf-8", "replace"))
        self.assertEqual(save_result.stderr, b"")
        self.assertEqual(
            self.examples(),
            {
                "examples": [{"request": pair[0], "command": pair[1]}],
                "warning": "",
            },
        )
        self.assertEqual(stat.S_IMODE(self.file.parent.stat().st_mode), 0o700)
        self.assertEqual(stat.S_IMODE(self.file.stat().st_mode), 0o600)

    def test_symlink_and_malformed_file_fail_closed(self):
        self.file.parent.mkdir(parents=True)
        target = self.home / "existing-target.jsonl"
        target_bytes = b'{"request":"keep","command":"keep this"}\n'
        target.write_bytes(target_bytes)
        self.file.symlink_to(target)

        with self.subTest(kind="symbolic link"):
            self.assert_save_fails(self.save("new request", "new command"))
            self.assertTrue(self.file.is_symlink())
            self.assertEqual(target.read_bytes(), target_bytes)

        self.file.unlink()
        malformed_bytes = b'{"request":"keep","command":"keep this"}\nnot json\n'
        self.file.write_bytes(malformed_bytes)
        with self.subTest(kind="malformed file"):
            self.assert_save_fails(self.save("another request", "another command"))
            self.assertEqual(self.file.read_bytes(), malformed_bytes)

    def test_final_bare_zero_is_malformed(self):
        self.file.parent.mkdir(parents=True)
        self.file.write_bytes(b"0")

        found = self.examples()
        result = self.save("new request", "new command")

        self.assertEqual(found["examples"], [])
        self.assertNotEqual(found["warning"], "")
        self.assert_save_fails(result)
        self.assertEqual(self.file.read_bytes(), b"0")

    def test_reader_skips_malformed_rows(self):
        first = {"request": "first", "command": "one"}
        second = {"request": "second", "command": "two"}
        self.write_rows(
            [
                first,
                {"request": 42, "command": "not a string pair"},
                second,
            ]
        )
        with self.file.open("ab") as stream:
            stream.write(b"not json\n")

        found = self.examples()
        self.assertEqual(found["examples"], [first, second])
        self.assertNotEqual(found["warning"], "")

    def test_missing_file_reads_empty(self):
        self.assertEqual(self.examples(), {"examples": [], "warning": ""})

    def test_invalid_save_input_fails(self):
        invalid_inputs = {
            "empty input": b"",
            "missing command": b"request",
            "empty command": b"request\0",
            "empty request": b"\0command",
            "both empty": b"\0",
            "extra field": b"request\0command\0extra",
            "extra empty field": b"request\0command\0",
            "invalid UTF-8": b"request\0\xff",
        }
        for name, value in invalid_inputs.items():
            with self.subTest(kind=name):
                self.assert_save_fails(self.save_raw(value))
                self.assertFalse(self.file.exists())

    def test_errors_do_not_echo_personal_values(self):
        self.file.parent.parent.mkdir(parents=True)
        self.file.parent.write_bytes(b"this file blocks the personal directory")
        request = "private request 8f4c2d"
        command = "private command 19b7e3"

        result = self.save(request, command)

        self.assert_save_fails(result)
        for value in (request, command):
            self.assertNotIn(value.encode("utf-8"), result.stdout)
            self.assertNotIn(value.encode("utf-8"), result.stderr)


if __name__ == "__main__":
    unittest.main()
