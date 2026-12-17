"""Score how well fm tells requests to delete something from other requests.

Runs the real fm on intent.jsonl, so it needs macOS 27.
"""
import json, pathlib, subprocess

HERE = pathlib.Path(__file__).resolve().parent


def main():
    cases = [json.loads(row) for row in open(HERE / "intent.jsonl")]
    rows = "".join(json.dumps({"text": case["text"]}) + "\n" for case in cases)
    run = subprocess.run([HERE.parents[1] / "lib" / "suggest.pl", "--intent"], input=rows, capture_output=True, text=True, check=True)
    answers = run.stdout.split()
    assert len(answers) == len(cases), "wrong number of answers"
    for title, asks, right in (("Requests to delete recognized", True, "deletes"), ("Other requests left alone", False, "keeps")):
        group = [(case, answer) for case, answer in zip(cases, answers) if case["asks"] == asks]
        wrong = [(case["text"], answer) for case, answer in group if answer != right]
        print(f"\n{title}: {len(group) - len(wrong)}/{len(group)}")
        for text, answer in wrong:
            print(f"   {answer:8} {text}")


if __name__ == "__main__":
    main()
