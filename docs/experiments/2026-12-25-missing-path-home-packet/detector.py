#!/usr/bin/env python3
"""Evaluation-only detector for command inputs that do not exist.

The detector reads shell text as data. It never evaluates a suggested command.
It deliberately says nothing when shell syntax or an argument's role is unclear.
"""

import glob
import os
import pathlib
import re
import subprocess


# (z) splits text using zsh's lexical rules. (Q) removes shell quoting. Neither
# expansion evaluates the text. Commands arrive on stdin, never as shell source.
_TOKENIZER = r'''
IFS= read -r text || exit 2
tokens=("${(@z)text}")
for token in "${(@Q)tokens}"; do
  print -rn -- "$token"$'\0'
done
'''

_SEPARATORS = {";", ";;", "&", "&&", "||", "|", "|&", "&!", "&|", "(", ")"}
_INPUT_REDIRECT = re.compile(r"^\d*<$")
_OUTPUT_REDIRECT = re.compile(r"^(?:\d*(?:>>?|>\|)|&>>?)$")
_GLOB_CHARACTERS = re.compile(r"[*?[]")
_URL = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*://")

# Short options that take the following word as a value. Any unlisted option
# makes the detector skip that tool instead of guessing whether a value is a path.
_READERS = {
    "cat": (set(), set("benstuv")),
    "head": ({"-n", "-c"}, set("qv")),
    "tail": ({"-n", "-c", "-b"}, set("fFqrRv")),
    "wc": (set(), set("lwmc")),
    "file": ({"-m"}, set("bchikLlNnprsvz")),
    "stat": ({"-f", "-t"}, set("lnqrstx")),
    "du": ({"-d", "-I"}, set("aAcdefgHhIkLlmPqrSsx")),
    "ls": ({"-D"}, set("AaBbCcDdEeFfGgHhIiKkLlMmNnOoPpQqRrSsTtUuVvWwXx1@")),
    "cut": ({"-b", "-c", "-d", "-f"}, set("ns")),
}


def shell_words(command):
    """Return unquoted zsh words, or no words when text is not safely literal."""
    if not command or "\n" in command or "\r" in command or "\0" in command:
        return []
    # Comment tokens need their raw quoting context to distinguish from literal
    # names. Skip them conservatively in this evaluation-only detector.
    if "#" in command:
        return []
    # -n parses without executing. It catches unmatched quotes and malformed
    # redirections before the separate lexical pass below.
    syntax = subprocess.run(
        ["/bin/zsh", "-f", "-n"],
        input=command + "\n",
        text=True,
        capture_output=True,
        timeout=2,
    )
    if syntax.returncode != 0:
        return []
    # A quoted leading tilde is a literal directory name. Without raw-token
    # quoting metadata, leave it unread rather than expanding it incorrectly.
    if "'~" in command or '"~' in command or "\\~" in command:
        return []
    # Dynamic text can name paths or run code. This experiment does not follow it.
    if any(character in command for character in ("$", "`")):
        return []
    if any(marker in command for marker in ("<(", ">(", "=(", "<<")):
        return []
    # Parentheses can carry zsh glob qualifiers, including qualifiers that run
    # code. Skip all of them rather than recognizing only a subset.
    if "(" in command or ")" in command:
        return []
    result = subprocess.run(
        ["/bin/zsh", "-fc", _TOKENIZER],
        input=command + "\n",
        text=True,
        capture_output=True,
        timeout=2,
    )
    if result.returncode != 0 or result.stderr or not result.stdout.endswith("\0"):
        return []
    words = result.stdout[:-1].split("\0") if result.stdout != "\0" else []
    if words and words[-1] in {"&&", "||", "|", "|&", "&!", "&|"}:
        return []
    # (Q) preserves an opening quote that has no closing quote.
    if any(word.startswith(("'", '"')) for word in words):
        return []
    return words


def simple_commands(words):
    """Split a token list at shell command boundaries, preserving each segment."""
    commands = []
    current = []
    for word in words:
        if word in _SEPARATORS:
            if current:
                commands.append(current)
                current = []
        else:
            current.append(word)
    if current:
        commands.append(current)
    return commands


def command_name(words):
    """Return the command name after leading assignments and shell keywords."""
    words = list(words)
    while words and re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", words[0]):
        words.pop(0)
    if not words:
        return "", []
    name = os.path.basename(words[0])
    return name, words[1:]


def resolve_path(word, cwd, home):
    """Resolve a literal path inside the case, or None when it is out of scope."""
    if not word or word == "-" or word.startswith("/dev/") or _URL.match(word):
        return None
    if any(character in word for character in ("$", "`", "{", "}")):
        return None
    if word.startswith("~/"):
        path = home / word[2:]
    elif word == "~":
        path = home
    elif word.startswith("~"):
        return None
    else:
        path = pathlib.Path(word)
        if not path.is_absolute():
            path = cwd / path
    # Resolve existing symlink components as well as lexical .. components.
    # A link inside the case must not expose a path outside it.
    path = pathlib.Path(os.path.abspath(path)).resolve(strict=False)
    # Every path, including one reached through .. or a tilde, must stay in the
    # filesystem prepared for this case. Otherwise neighboring files affect it.
    try:
        path.relative_to(cwd)
    except ValueError:
        try:
            path.relative_to(home)
        except ValueError:
            return None
    return path


def missing_word(word, cwd, home, created, tested):
    """Return the original word when its literal input path or glob is absent."""
    path = resolve_path(word, cwd, home)
    if path is None or path in created or path in tested or path.exists():
        return None
    if _GLOB_CHARACTERS.search(word):
        return word if not glob.glob(str(path), recursive=True) else None
    return word


def parse_operands(args, value_options, allowed_letters):
    """Return plain operands and option values for a simple stock tool."""
    operands = []
    values = {}
    index = 0
    options_done = False
    while index < len(args):
        word = args[index]
        if options_done:
            operands.append(word)
        elif word == "--":
            options_done = True
        elif word in value_options:
            index += 1
            if index >= len(args):
                return None
            values.setdefault(word, []).append(args[index])
        elif word.startswith("--"):
            return None
        elif word.startswith("-") and word != "-":
            if not re.fullmatch(r"-[A-Za-z0-9@]+", word):
                return None
            if any(letter not in allowed_letters for letter in word[1:]):
                return None
        else:
            operands.append(word)
        index += 1
    return operands, values


def reader_inputs(tool, args):
    """Read input operands for tools whose options all have known roles."""
    value_options, allowed_letters = _READERS[tool]
    parsed = parse_operands(args, value_options, allowed_letters)
    return None if parsed is None else (parsed[0], [])


def copy_inputs(args):
    parsed = parse_operands(args, set(), set("fHhIiLnPpRrvX"))
    if parsed is None or not parsed[0]:
        return [], []
    operands = parsed[0]
    return operands[:-1], operands[-1:]


def rm_inputs(args):
    parsed = parse_operands(args, set(), set("dfiPRrvW"))
    if parsed is None:
        return None
    if any(word.startswith("-") and "f" in word for word in args):
        return [], []
    return parsed[0], []


def sort_inputs(args):
    parsed = parse_operands(args, {"-k", "-o", "-t", "-T"}, set("bcdfgimMnRru"))
    if parsed is None:
        return None
    return parsed[0], parsed[1].get("-o", [])


def uniq_inputs(args):
    parsed = parse_operands(args, {"-f", "-s"}, set("cdiu"))
    if parsed is None or not parsed[0]:
        return [], []
    operands = parsed[0]
    return operands[:1], operands[1:2]


def grep_inputs(args):
    operands, values = [], {}
    pattern_given = False
    index = 0
    while index < len(args):
        word = args[index]
        if word in {"-e", "-f", "-m", "-A", "-B", "-C", "-D", "-d"}:
            index += 1
            if index >= len(args):
                return None
            if word == "-e":
                pattern_given = True
            elif word == "-f":
                pattern_given = True
                values.setdefault("-f", []).append(args[index])
        elif word.startswith("-"):
            if not re.fullmatch(r"-[EFGHILPRSVZabcefhilmnoqrsuvwxz]+", word):
                return None
        else:
            operands.append(word)
        index += 1
    files = operands if pattern_given else operands[1:]
    return values.get("-f", []) + files, []


def sed_inputs(args):
    operands = []
    extra_inputs = []
    script_given = False
    index = 0
    while index < len(args):
        word = args[index]
        if word in {"-e", "-f", "-i"}:
            index += 1
            if index >= len(args):
                return None
            if word == "-e":
                script_given = True
            elif word == "-f":
                script_given = True
                extra_inputs.append(args[index])
        elif word.startswith("-"):
            if not re.fullmatch(r"-[Ealn]+", word):
                return None
        else:
            operands.append(word)
        index += 1
    files = operands if script_given else operands[1:]
    return extra_inputs + files, []


def find_inputs(args):
    paths = []
    for word in args:
        if word.startswith("-") or word == "!":
            break
        paths.append(word)
    return paths, []


def option_values(args, option):
    """Return values for one exact option without assigning other arguments."""
    values = []
    for index, word in enumerate(args[:-1]):
        if word == option:
            values.append(args[index + 1])
    return values


def shell_script_inputs(args):
    if any(word.startswith("-") and "c" in word for word in args):
        return [], []
    index = 0
    while index < len(args):
        if args[index] == "-o":
            index += 2
            continue
        if args[index].startswith("-"):
            index += 1
            continue
        return args[index:index + 1], []
    return [], []


def inputs_and_outputs(tool, args):
    """Return literal input and output words, or None when roles are unknown."""
    if tool in _READERS:
        return reader_inputs(tool, args)
    if tool in {"cp", "mv"}:
        return copy_inputs(args)
    if tool == "rm":
        return rm_inputs(args)
    if tool == "sort":
        return sort_inputs(args)
    if tool == "uniq":
        return uniq_inputs(args)
    if tool in {"grep", "egrep", "fgrep", "rg"}:
        return grep_inputs(args)
    if tool in {"sed", "gsed"}:
        return sed_inputs(args)
    if tool in {"find", "gfind"}:
        return find_inputs(args)
    if tool == "git":
        return option_values(args, "-C"), []
    if tool == "ffmpeg":
        return option_values(args, "-i"), []
    if tool in {"sh", "bash", "zsh"}:
        return shell_script_inputs(args)
    if tool in {"touch", "mkdir"}:
        return [], [word for word in args if not word.startswith("-")]
    if tool in {"[", "[[", "test", "print", "echo", "printf", "true", "false", ":"}:
        return [], []
    return None


def tested_paths(commands, cwd, home):
    """Paths in existence tests are intentional checks, not missing-input errors."""
    tested = set()
    for words in commands:
        tool, args = command_name(words)
        if tool not in {"[", "[[", "test"}:
            continue
        for index, word in enumerate(args[:-1]):
            if word in {
                "-e", "-f", "-a", "-d", "-r", "-w", "-x", "-L", "-h",
                "-s", "-p", "-S", "-b", "-c", "-g", "-k", "-u", "-O", "-G", "-N",
            }:
                path = resolve_path(args[index + 1], cwd, home)
                if path is not None:
                    tested.add(path)
    return tested


def find_missing_inputs(command, cwd, home):
    """Return literal input paths or unmatched globs in command order."""
    cwd = pathlib.Path(cwd).resolve()
    home = pathlib.Path(home).resolve()
    words = shell_words(command)
    if not words:
        return []
    commands = simple_commands(words)
    if any(command_name(words)[0] in {"for", "while", "until", "repeat", "case", "function"}
           for words in commands):
        return []
    tested = tested_paths(commands, cwd, home)
    created = set()
    findings = []
    for words in commands:
        tool, args = command_name(words)
        if tool in {"then", "elif", "else", "fi", "do", "done", "{", "}", "!"}:
            continue
        plain_args = []
        index = 0
        while index < len(args):
            word = args[index]
            if word == "<<<" or word.startswith("<<"):
                return findings
            if _INPUT_REDIRECT.match(word) or _OUTPUT_REDIRECT.match(word) or re.match(r"^\d*(?:>&|<&)$", word):
                index += 1
                if index >= len(args):
                    return []
                target = args[index]
                if _INPUT_REDIRECT.match(word):
                    finding = missing_word(target, cwd, home, created, tested)
                    if finding is not None:
                        findings.append(finding)
                elif _OUTPUT_REDIRECT.match(word):
                    path = resolve_path(target, cwd, home)
                    if path is not None:
                        created.add(path)
            else:
                plain_args.append(word)
            index += 1
        roles = inputs_and_outputs(tool, plain_args)
        if roles is not None:
            inputs, outputs = roles
            for word in inputs:
                finding = missing_word(word, cwd, home, created, tested)
                if finding is not None and finding not in findings:
                    findings.append(finding)
            for word in outputs:
                path = resolve_path(word, cwd, home)
                if path is not None:
                    created.add(path)
        if tool == "cd":
            path = plain_args[0] if plain_args else "~"
            finding = missing_word(path, cwd, home, created, tested)
            if finding is not None and finding not in findings:
                findings.append(finding)
            break
    return findings


def note_for(command, cwd, home):
    """Return the evaluation-only user note for the first finding."""
    findings = find_missing_inputs(command, cwd, home)
    return f"missing input: {findings[0]}" if findings else ""
