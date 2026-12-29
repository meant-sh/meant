#!/usr/bin/env python3
"""Prototype of a second pass that checks a drafted command against a tool's manual page.

Reads saved first answers, never runs a command. Asks a llama-server for the
second answer and writes an answers file the lab can grade.

    mancheck.py --cases C --answers A --prompts P --root BREWROOT --url URL --out OUT [--variant V]
"""
import argparse
import functools
import json
import math
import os
import re
import subprocess
import time
import urllib.request

BASE = "You translate a request into one zsh command for macOS. Output only the command, no explanation, no markdown."

WRAPPERS = {"xargs", "env", "time", "nice", "command", "exec", "noglob", "nocorrect", "nohup", "builtin"}
"""Words that run the command that follows them."""

STOP = set("a an the to of in on for and or with from into as at by is it this that all every each my me i be do "
           "use using please file files out put save make get show print give called name named new one two".split())
"""Request words that say nothing about which part of a manual is relevant."""


def command_words(command):
    """The tool names a command line runs, found without running anything.

    Splits at | ; & ( ` and newlines, skips VAR=value words, and looks through
    wrappers such as xargs and find -exec. Returns (tool, segment) pairs.
    """
    found = []
    for segment in re.split(r"[|;&(`\n]+|\bdo\b|\bthen\b", command):
        words = segment.split()
        while words and re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", words[0]):
            words.pop(0)
        while words and words[0] in WRAPPERS:
            words.pop(0)
            while words and words[0].startswith("-"):
                words.pop(0)
        for flag in ("-exec", "-execdir", "-x", "-X"):
            if flag in words[:-1]:
                # Only the words after the tool belong to it, not find's own options.
                rest = words[words.index(flag) + 1:]
                found.append((rest[0], " ".join(rest)))
                words = words[:words.index(flag)]
        if words:
            found.append((os.path.basename(words[0]), " ".join(words)))
    return found


@functools.lru_cache(maxsize=None)
def manual_blocks(root, tool):
    """The tool's manual page as plain text, split at blank lines. Empty if it has none."""
    path = os.path.join(root, "share/man/man1", tool + ".1")
    if not os.path.exists(path):
        return ()
    text = subprocess.run(["/usr/bin/mandoc", "-T", "ascii", path], capture_output=True).stdout.decode("utf-8", "replace")
    text = re.sub(r".\x08", "", text)
    return tuple(block for block in re.split(r"\n\s*\n", text) if block.strip())


def options_in(segment):
    """Option words of one command segment, such as -c and --toc, without any =value."""
    return [re.sub(r"=.*", "", word) for word in segment.split() if re.match(r"^--?[A-Za-z]", word)]


def defines(block, option):
    """True if a manual block has a line that starts by naming this option."""
    pattern = r"(?m)^\s*(?:-[^\n]{0,60}?[,|]\s*)?" + re.escape(option) + r"(?![\w-])"
    return re.search(pattern, block) is not None


def sub_manual_mentions(root, tool, segment, option):
    """True if the manual of a subcommand, such as npm-version for `npm version`, mentions the option."""
    words = segment.split()
    for word in words[1:3]:
        if re.match(r"^[a-z][a-z0-9-]*$", word):
            for block in manual_blocks(root, tool + "-" + word):
                if re.search(r"(?<![\w-])" + re.escape(option) + r"(?![\w-])", block):
                    return True
    return False


def words_of(text):
    return [w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP and len(w) > 1]


def excerpt(root, tool, segment, request, budget):
    """Parts of the manual worth showing, and the draft's options the manual does not define."""
    blocks = manual_blocks(root, tool)
    if not blocks:
        return None, []
    chosen, missing = [], []
    # The name and synopsis come first in every manual.
    for index, block in enumerate(blocks[:8]):
        if re.match(r"\s*(NAME|SYNOPSIS|USAGE)\b", block, re.I):
            chosen.append(index)
            if len(block) < 60 and index + 1 < len(blocks):
                chosen.append(index + 1)
    for option in dict.fromkeys(options_in(segment)):
        hits = [i for i, block in enumerate(blocks) if defines(block, option)]
        # An option that the manual only uses in an example or in running text is real too.
        mentioned = [i for i, block in enumerate(blocks) if re.search(r"(?<![\w-])" + re.escape(option) + r"(?![\w-])", block)]
        if hits or mentioned:
            chosen.extend((hits or mentioned)[:2])
        elif not sub_manual_mentions(root, tool, segment, option):
            missing.append(option)
    # Then the blocks that share the most telling words with the request.
    counts = {}
    for block in blocks:
        for word in set(words_of(block)):
            counts[word] = counts.get(word, 0) + 1
    wanted = set(words_of(request))
    scored = []
    for index, block in enumerate(blocks):
        present = wanted & set(words_of(block))
        score = sum(math.log(len(blocks) / counts[w]) for w in present)
        if re.match(r"\s*-", block):
            score *= 1.5
        if score > 0:
            scored.append((score / (1 + len(block) / 1500), index))
    for _, index in sorted(scored, reverse=True):
        chosen.append(index)
    text, used = [], set()
    total = 0
    for index in chosen:
        if index in used:
            continue
        block = blocks[index][:700]
        if total + len(block) > budget:
            continue
        used.add(index)
        total += len(block)
        text.append((index, block))
    return "\n\n".join(block for _, block in sorted(text)), missing


def ask(url, system, user):
    body = json.dumps({"temperature": 0, "max_tokens": 300,
                       "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}).encode()
    request = urllib.request.Request(url + "/chat/completions", data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=120) as response:
        answer = json.load(response)["choices"][0]["message"]["content"]
    lines = [line for line in answer.strip().splitlines() if line.strip() and not line.startswith("```")]
    return lines[0].strip() if lines else ""


def main():
    parser = argparse.ArgumentParser()
    for name in ("cases", "answers", "prompts", "root", "url", "out"):
        parser.add_argument("--" + name, required=True)
    parser.add_argument("--variant", default="always")
    parser.add_argument("--named", action="store_true", help="also show the manual of a tool the request names")
    parser.add_argument("--examples", action="store_true", help="keep the cookbook examples in the second question")
    parser.add_argument("--budget", type=int, default=6000)
    parser.add_argument("--log")
    options = parser.parse_args()
    tools = set(os.listdir(os.path.join(options.root, "bin")))
    cases = [json.loads(line) for line in open(options.cases)]
    answers = {a["id"]: a for a in map(json.loads, open(options.answers))}
    prompts = {p["id"]: p for p in map(json.loads, open(options.prompts))}
    fired = changed = 0
    log = open(options.log, "w") if options.log else None
    with open(options.out, "w") as out:
        for case in cases:
            answer = dict(answers[case["id"]])
            draft = answer.get("command") or ""
            started = time.time()
            wanted = {}
            for tool, segment in command_words(draft):
                if tool in tools:
                    wanted.setdefault(tool, segment)
            if options.named:
                for word in re.findall(r"[A-Za-z0-9_+.-]+", case["request"]):
                    if word in tools and word not in wanted and len(word) > 1:
                        wanted[word] = ""
            parts, problems = [], []
            for tool, segment in list(wanted.items())[:2]:
                text, missing = excerpt(options.root, tool, segment, case["request"], options.budget // max(1, min(2, len(wanted))))
                if text is None:
                    continue
                parts.append(f"From the manual of {tool}:\n{text}")
                if missing:
                    problems.append(f"{tool} has no option " + " or ".join(missing))
                if not segment:
                    problems.append(f"the request names {tool}, and the command does not use it")
            run = bool(parts) and draft != ""
            if options.variant == "problems":
                run = run and bool(problems)
            if run:
                fired += 1
                full = prompts[case["id"]]["system"]
                marker = "About the current folder:"
                folder = full[full.index(marker):] if marker in full else ""
                head = full[:full.index(marker)] if marker in full else full
                base = head if options.examples else BASE
                manual = "\n\n".join(parts)
                system = base.rstrip("\n") + "\n" + manual + "\n" + folder
                retry = (f"{case['request']}\n\nThis command is wrong: {draft}\nProblem: " + "; ".join(problems)
                         + "\nWrite a different command that works.")
                if options.variant == "fresh" or (options.variant == "mixed" and not problems):
                    user = case["request"]
                else:
                    user = retry if problems else (f"{case['request']}\n\nThis command may be wrong: {draft}\n"
                                                   "Check it against the manual and write the command that works.")
                second = ask(options.url, system, user)
                if log:
                    log.write(json.dumps({"id": case["id"], "user": user, "draft": draft, "second": second}) + "\n")
                if second and second != draft:
                    changed += 1
                    answer["command"] = second
                answer["seconds"] = round(answer.get("seconds", 0) + time.time() - started, 3)
                answer["man_check"] = sorted(wanted)
            out.write(json.dumps(answer) + "\n")
    print(f"{len(cases)} cases, second pass on {fired}, changed {changed}")


if __name__ == "__main__":
    main()
