"""Score lib/mask.pl on the blind masking set, and list every miss."""
import json, pathlib, re, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent
MASK = HERE.parents[1] / "lib" / "mask.pl"
PLACEHOLDER = re.compile(r"VALUE_\d+")


def run_mask(lines):
    """Run the masker on many lines and return its results in the same order."""
    batch = "".join(json.dumps({"text": line}) + "\n" for line in lines)
    out = subprocess.run([str(MASK), "--batch"], input=batch, capture_output=True, text=True, check=True).stdout
    results = [json.loads(row) for row in out.splitlines()]
    assert len(results) == len(lines), "the masker returned the wrong number of results"
    return results


def is_visible(value, text):
    """True if at least half of the secret can still be read, in runs of 4 or more characters."""
    seen = i = 0
    while i < len(value):
        j = i
        while j < len(value) and value[i : j + 1] in text:
            j += 1
        if j - i >= min(4, len(value)):
            seen += j - i
        i = max(j, i + 1)
    return seen / len(value) >= 0.5


def main():
    subprocess.run([sys.executable, str(HERE / "generate_masking.py")], check=True, stdout=subprocess.DEVNULL)
    cases = [json.loads(line) for line in open(HERE / "masking-cases.jsonl")]
    private, totals, leaked, hidden, blocked = {}, {}, [], [], []
    for number, (case, result) in enumerate(zip(cases, run_mask([c["text"] for c in cases])), 1):
        text, values = result["text"], result["values"]
        if text is not None:
            assert PLACEHOLDER.sub(lambda m: values[m[0]], text) == case["text"], f"line {number} was not restored exactly"
        missing = [] if text is None else [n for n in case["needed"] if n not in text]
        if case["secret"]:
            kind = case["category"]
            totals[kind] = totals.get(kind, 0) + 1
            shown = text is not None and any(is_visible(v, PLACEHOLDER.sub("\0", text)) for v in case["values"])
            private[kind] = private.get(kind, 0) + (not shown)
            if shown:
                leaked.append((number, text))
        elif text is None:
            blocked.append((number, case["text"]))
        elif missing:
            hidden.append((number, text, missing))
    for kind, total in totals.items():
        print(f"{kind:14} kept private {private[kind]}/{total}")
    print(f"{'all secrets':14} kept private {sum(private.values())}/{sum(totals.values())}")
    print(f"harmless lines: {len(blocked)} blocked, {len(hidden)} missing a needed word, of {len(cases) - sum(totals.values())}")
    for title, rows in (("Leaked", leaked), ("Blocked but harmless", blocked), ("Harmless, hid a needed word", hidden)):
        print(f"\n{title}")
        for row in rows:
            print("  ", *row)


if __name__ == "__main__":
    main()
