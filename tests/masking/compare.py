"""Check that lib/mask.pl gives the same results as the Python prototype.

This only makes sense until the masking rules change. After that, delete this
file and prototype/.
"""
import json, pathlib, random, subprocess, sys

from score import HERE, run_mask

ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "prototype"))
import mask

ODD = ["caf\u00e9", "\u65e5\u672c\u8a9e", "Z\u00fcrich9", "'", '"', "$", "@", "%", "a:b", "x=y", "\u00a0", "\t"]


def mangle(lines, count):
    """Make new lines by inserting, removing, and corrupting words at random."""
    rng = random.Random(5)
    words = [word for line in lines for word in line.split()] + ODD
    for _ in range(count):
        line = rng.choice(lines).split(" ")
        for _ in range(rng.randint(1, 4)):
            kind, at = rng.random(), rng.randrange(len(line))
            if kind < 0.5:
                line.insert(at, rng.choice(words))
            elif kind < 0.75 and len(line) > 1:
                line.pop(at)
            else:
                cut = rng.randint(0, len(line[at]))
                line[at] = line[at][:cut] + rng.choice("'\"$@%:=/,.-_!\u00e97Q ") + line[at][cut:]
        yield " ".join(line)


def main():
    lines = []
    for name in ("masking", "detection"):
        subprocess.run([sys.executable, str(HERE / f"generate_{name}.py")], check=True, stdout=subprocess.DEVNULL)
        lines += [json.loads(row)["text"] for row in open(HERE / f"{name}-cases.jsonl")]
    lines += (ROOT / "tests/commands/requests-seen.txt").read_text().splitlines()
    failed = 0
    for title, group in (("test lines", lines), ("mangled lines", list(mangle(lines, 5000)))):
        pairs = [(line, mask.mask(line), (r["text"], r["values"])) for line, r in zip(group, run_mask(group))]
        wrong = [pair for pair in pairs if pair[1] != pair[2]]
        failed += len(wrong)
        print(f"{title}: {len(group) - len(wrong)}/{len(group)} the same")
        for line, python, perl in wrong[:5]:
            print("  ", repr(line), "\n      python", python, "\n      perl  ", perl)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
