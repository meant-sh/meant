"""Evaluation-only short-option detector backed by Darwin zsh completions."""

import shlex


# Transcribed from the Darwin branches of _cut, _head, _stat, and _tail in
# /usr/share/zsh/5.9/functions. The audit decides which entries may be enabled.
SPECS = {
    "cut": {
        "no_argument": frozenset("ns"),
        "requires_argument": frozenset("bcdf"),
    },
    "head": {
        "no_argument": frozenset(),
        "requires_argument": frozenset("cn"),
    },
    "stat": {
        "no_argument": frozenset("FLlnqrsx"),
        "requires_argument": frozenset("ft"),
    },
    "tail": {
        "no_argument": frozenset("fFqr"),
        "requires_argument": frozenset("bcn"),
    },
}

# These characters can introduce another command, a redirection, or text that
# the static tokenizer cannot know. Reject them even inside quotes: skipping a
# literal use is safe, while parsing it as shell syntax could cause a bad note.
UNSUPPORTED_CHARACTERS = frozenset("$`|;&<>()\n\r")


def is_ascii_letter(character):
    return "a" <= character <= "z" or "A" <= character <= "Z"


def result(command, checked, reason="", warnings=None):
    return {
        "command": command,
        "checked": checked,
        "skip_reason": reason,
        "warnings": warnings or [],
    }


def warning(tool, letter):
    option = f"-{letter}"
    return {
        "tool": tool,
        "option": option,
        "message": f"{tool} has no option {option}",
    }


def check(command, enabled_tools=None):
    """Return warnings without changing or executing the command text."""
    if not command.strip():
        return result(command, False, "empty")
    if any(character in UNSUPPORTED_CHARACTERS for character in command):
        return result(command, False, "outer shell syntax")
    try:
        words = shlex.split(command, comments=False, posix=True)
    except ValueError:
        return result(command, False, "unclosed quote")
    if not words:
        return result(command, False, "empty")

    tool = words[0]
    specs = SPECS.get(tool)
    if specs is None:
        return result(command, False, "tool has no completion spec")
    if enabled_tools is not None and tool not in enabled_tools:
        return result(command, False, "tool excluded by the audit")

    known = specs["no_argument"] | specs["requires_argument"]
    index = 1
    while index < len(words):
        word = words[index]
        if word == "--":
            return result(command, True)
        if word.startswith("--"):
            return result(command, False, "long-option arity is out of scope")
        if word == "-" or not word.startswith("-"):
            # BSD utilities differ in whether later options are accepted. Stop
            # rather than guessing, as the preregistered scope requires.
            return result(command, True)
        letters = word[1:]
        if not letters or not is_ascii_letter(letters[0]):
            return result(command, False, "non-letter short form")

        position = 0
        while position < len(letters):
            letter = letters[position]
            if not is_ascii_letter(letter):
                return result(command, False, "non-letter short form")
            if letter not in known:
                # Stop at the first bad letter. Later letters may never reach
                # the tool's option parser, so naming them could be inaccurate.
                return result(command, True, warnings=[warning(tool, letter)])
            if letter in specs["requires_argument"]:
                attached = letters[position + 1 :]
                if attached:
                    # In -fVALUE or a cluster ending in -fVALUE, VALUE belongs
                    # to f and its leading dash or letters are not options.
                    break
                index += 1
                # A separate argument is consumed even when it starts with a
                # dash. A missing argument is malformed but outside this run.
                break
            position += 1
        index += 1

    return result(command, True)
