#!/usr/bin/env python3
"""Build the evaluation-only candidate that filters destructive examples.

The shipped app is never modified. Cookbook commands are passed to the existing
checker as NUL-delimited text and are never executed.
"""

import argparse
import os
import pathlib
import shlex
import shutil
import subprocess


CACHE_NAME = "fm-cookbook-destructive.txt"


def classify_rows(commands, checker, home):
    """Classify command strings in one zsh process inside an empty home."""
    if not commands:
        return []
    home = pathlib.Path(home)
    working = home / "working"
    empty_home = home / "home"
    working.mkdir(exist_ok=True)
    empty_home.mkdir(exist_ok=True)
    source = shlex.quote(str(pathlib.Path(checker).resolve()))
    # read -d '' reads through each NUL, so command text remains data rather
    # than shell program text. Only the trusted checker path is interpolated.
    program = (
        f"source {source}; "
        "while IFS= read -r -d '' line; do "
        "_meant_check_command \"$line\"; print -rN -- \"$_meant_level\"; done"
    )
    env = os.environ.copy()
    env["HOME"] = str(empty_home)
    result = subprocess.run(
        ["/bin/zsh", "-fc", program],
        input="".join(command + "\0" for command in commands),
        text=True,
        capture_output=True,
        cwd=working,
        env=env,
        timeout=300,
    )
    if result.returncode != 0 or result.stderr:
        raise RuntimeError(
            "destructive checker failed: "
            f"status {result.returncode}, stdout {result.stdout!r}, "
            f"stderr {result.stderr!r}"
        )
    levels = result.stdout.split("\0")
    if levels[-1] != "" or len(levels) != len(commands) + 1:
        raise RuntimeError("destructive checker returned the wrong number of levels")
    levels = levels[:-1]
    if any(level not in {"readonly", "unsure", "destructive"} for level in levels):
        raise RuntimeError(f"destructive checker returned malformed levels: {levels!r}")
    return levels


def destructive_rows(commands, checker, home):
    """Return one-based positions of commands classified as destructive."""
    levels = classify_rows(commands, checker, home)
    return [number for number, level in enumerate(levels, 1) if level == "destructive"]


def _replace_once(source, old, new):
    count = source.count(old)
    if count != 1:
        raise ValueError(f"baseline mismatch: expected one occurrence, found {count}: {old[:80]!r}")
    return source.replace(old, new, 1)


def transform_suggest(source):
    """Transform only the experimental copy of the frozen suggestion helper."""
    source = _replace_once(
        source,
        "sub rank_examples {\n    my ($line, $entries) = @_;",
        "sub rank_examples {\n    my ($line, $entries, $hide_destructive) = @_;",
    )
    source = _replace_once(
        source,
        "    for my $entry (@prepared) {\n        my $score = 0;",
        "    for my $entry (@prepared) {\n"
        "        next if $hide_destructive && $entry->[2] eq 'built-in-destructive';\n"
        "        my $score = 0;",
    )
    source = _replace_once(
        source,
        "sub examples {\n"
        "    my ($request, $search, $include_personal, $warning_ref) = @_;\n"
        "    open my $fh, '<:encoding(UTF-8)', \"$LIB/fm-cookbook.tsv\" or die \"cannot read the cookbook: $!\\n\";",
        "sub examples {\n"
        "    my ($request, $search, $include_personal, $hide_destructive, $warning_ref) = @_;\n"
        "    open my $destructive_fh, '<', \"$LIB/fm-cookbook-destructive.txt\"\n"
        "        or die \"cannot read destructive cookbook rows: $!\\n\";\n"
        "    my %destructive_rows;\n"
        "    while (my $row = <$destructive_fh>) {\n"
        "        chomp $row;\n"
        "        $destructive_rows{$row} = 1 if $row =~ /\\A[1-9]\\d*\\z/;\n"
        "    }\n"
        "    close $destructive_fh;\n"
        "    my $cookbook_row = 0;\n"
        "    open my $fh, '<:encoding(UTF-8)', \"$LIB/fm-cookbook.tsv\" or die \"cannot read the cookbook: $!\\n\";",
    )
    source = _replace_once(
        source,
        "    while (my $row = <$fh>) {\n        chomp $row;\n        my ($builtin_request, $builtin_command)",
        "    while (my $row = <$fh>) {\n"
        "        ++$cookbook_row;\n"
        "        chomp $row;\n"
        "        my ($builtin_request, $builtin_command)",
    )
    source = _replace_once(
        source,
        "        push @builtin_entries, [$builtin_request, $builtin_command, 'built-in'];",
        "        my $source = $destructive_rows{$cookbook_row} ? 'built-in-destructive' : 'built-in';\n"
        "        push @builtin_entries, [$builtin_request, $builtin_command, $source];",
    )
    source = _replace_once(
        source,
        'rank_examples("$request $search", [@builtin_entries, @personal_entries])',
        'rank_examples("$request $search", [@builtin_entries, @personal_entries], $hide_destructive)',
    )
    source = _replace_once(
        source,
        'rank_examples("$request $search", \\@builtin_entries)',
        'rank_examples("$request $search", \\@builtin_entries, $hide_destructive)',
    )
    source = _replace_once(
        source,
        "    my $personal_warning = '';\n"
        "    my @examples = examples($line, $search, !$remote && !$skip_personal, \\$personal_warning);",
        "    # Example selection depends on intent, so this experiment waits for it.\n"
        "    my @intent = -x $FM ? start_fm($text, $INTENT_QUESTION) : ();\n"
        "    my $intent = read_intent(@intent);\n"
        "    my $hide_destructive = $intent eq 'keeps';\n\n"
        "    my $personal_warning = '';\n"
        "    my @examples = examples($line, $search, !$remote && !$skip_personal, $hide_destructive, \\$personal_warning);",
    )
    source = _replace_once(
        source,
        "    # Ask what the line wants at the same time, so it adds little waiting.\n"
        "    my @intent = -x $FM ? start_fm($text, $INTENT_QUESTION) : ();\n"
        "    my ($command, $reason) = ask_for_command($request, $instructions);\n"
        "    my $intent = read_intent(@intent);",
        "    my ($command, $reason) = ask_for_command($request, $instructions);",
    )
    return source


def build_candidate(baseline_lib, candidate_lib):
    """Copy a frozen lib directory and add the experimental filtering behavior."""
    baseline_lib = pathlib.Path(baseline_lib).resolve()
    candidate_lib = pathlib.Path(candidate_lib).resolve()
    if candidate_lib.exists():
        raise FileExistsError(f"candidate already exists: {candidate_lib}")
    shutil.copytree(baseline_lib, candidate_lib)

    cookbook_rows = (baseline_lib / "fm-cookbook.tsv").read_text(
        encoding="utf-8"
    ).splitlines()
    commands = []
    command_rows = []
    for number, row in enumerate(cookbook_rows, 1):
        fields = row.split("\t", 1)
        if len(fields) == 2:
            command_rows.append(number)
            commands.append(fields[1])

    import tempfile

    with tempfile.TemporaryDirectory(prefix="meant-cookbook-classification-") as folder:
        levels = classify_rows(commands, baseline_lib / "destructive.zsh", folder)
    rows = [
        row
        for row, level in zip(command_rows, levels)
        if level == "destructive"
    ]
    (candidate_lib / CACHE_NAME).write_text(
        "".join(f"{row}\n" for row in rows), encoding="utf-8"
    )

    suggest_path = candidate_lib / "suggest.pl"
    original = suggest_path.read_text(encoding="utf-8")
    suggest_path.write_text(transform_suggest(original), encoding="utf-8")
    return len(rows)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline-lib", required=True, type=pathlib.Path)
    parser.add_argument("--candidate-lib", required=True, type=pathlib.Path)
    args = parser.parse_args(argv)
    count = build_candidate(args.baseline_lib, args.candidate_lib)
    print(f"Classified {count} built-in cookbook rows as destructive")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
