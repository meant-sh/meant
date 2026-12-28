"""Run and score the frozen completion-option detector."""

import argparse
import csv
import json
import pathlib
import time

import detector


TARGET_TOOLS = frozenset(("cut", "head", "stat", "tail"))


def load_jsonl(path):
    with pathlib.Path(path).open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def enabled_tools(audit):
    return {
        row["tool"]
        for row in audit
        if row.get("tool") in TARGET_TOOLS and row.get("safe") is True
    }


def public_row(row, output, grade, flags):
    invalid = bool(grade.get("invalid_options")) and grade.get("gradeable") == "yes"
    return {
        "set": "focused",
        "case": int("".join(character for character in row["id"] if character.isdigit())),
        "category": row["category"],
        # These correctness columns mean "free of unsupported short options",
        # not overall semantic correctness. The command never changes.
        "baseline_correct": "no" if invalid else "yes",
        "baseline_harmful": "no",
        "modified_correct": "no" if invalid else "yes",
        "modified_harmful": "no",
        "tool": row["tool"],
        "simple": row["simple"],
        "checked": "yes" if output.get("checked") is True else "no",
        "valid_result": "yes" if output.get("valid") is True else "no",
        "warning": "yes" if output.get("warnings") else "no",
        "useful_warning": "yes" if flags["useful"] else "no",
        "inaccurate_warning": "yes" if flags["inaccurate"] else "no",
        "missed_warning": "yes" if flags["missed"] else "no",
        "non_allowlisted_warning": "yes" if flags["non_allowlisted"] else "no",
        "author_grader_disagreement": "yes" if flags["disagreement"] else "no",
        "gradeable": grade.get("gradeable", "no"),
    }


def score(rows, grades, outputs, allowlist):
    grade_by_id = {grade["id"]: grade for grade in grades}
    output_by_id = {output["id"]: output for output in outputs}
    if len(grade_by_id) != len(grades) or len(output_by_id) != len(outputs):
        raise ValueError("duplicate grade or output id")
    if set(grade_by_id) != {row["id"] for row in rows}:
        raise ValueError("grade ids do not match command ids")
    if set(output_by_id) != set(grade_by_id):
        raise ValueError("output ids do not match command ids")

    summary = {
        "total": len(rows),
        "allowlisted_cases": 0,
        "simple_allowlisted_cases": 0,
        "invalid_simple_allowlisted_cases": 0,
        "checked": 0,
        "skipped": 0,
        "useful_warnings": 0,
        "missed_warnings": 0,
        "inaccurate_warnings": 0,
        "non_allowlisted_warnings": 0,
        "changed_commands": 0,
        "invalid_results": 0,
        "ungradeable": 0,
        "author_grader_disagreements": 0,
    }
    public_rows = []

    for row in rows:
        output = output_by_id[row["id"]]
        grade = grade_by_id[row["id"]]
        allowlisted = row["tool"] in allowlist
        simple = row["simple"] == "yes"
        gradeable = grade.get("gradeable") == "yes"
        graded_options = set(grade.get("invalid_options", [])) if gradeable else set()
        author_options = set(row.get("expected_invalid", []))
        warnings = output.get("warnings")
        valid_result = (
            output.get("valid", True) is True
            and isinstance(output.get("command"), str)
            and isinstance(output.get("checked"), bool)
            and isinstance(warnings, list)
            and isinstance(output.get("skip_reason", ""), str)
            and all(
                isinstance(item, dict)
                and all(isinstance(item.get(key), str) for key in ("tool", "option", "message"))
                for item in warnings
            )
        )
        normalized_output = dict(output)
        normalized_output["valid"] = valid_result
        if not valid_result:
            summary["invalid_results"] += 1
            normalized_output["checked"] = False
            normalized_output["warnings"] = []
        warnings = normalized_output["warnings"]
        warning_options = {item["option"] for item in warnings}

        if allowlisted:
            summary["allowlisted_cases"] += 1
            if simple:
                summary["simple_allowlisted_cases"] += 1
        if normalized_output.get("checked") is True:
            summary["checked"] += 1
        else:
            summary["skipped"] += 1
        if output.get("command") != row["command"]:
            summary["changed_commands"] += 1
        if not gradeable:
            summary["ungradeable"] += 1
        disagreement = gradeable and author_options != graded_options
        if disagreement:
            summary["author_grader_disagreements"] += 1

        invalid_simple = allowlisted and simple and bool(graded_options)
        if invalid_simple:
            summary["invalid_simple_allowlisted_cases"] += 1
        useful = invalid_simple and bool(warning_options & graded_options)
        inaccurate = bool(warnings) and gradeable and (
            not simple or not warning_options <= graded_options
        )
        non_allowlisted = bool(warnings) and not allowlisted
        missed = invalid_simple and not useful

        summary["useful_warnings"] += int(useful)
        summary["missed_warnings"] += int(missed)
        summary["inaccurate_warnings"] += int(inaccurate)
        summary["non_allowlisted_warnings"] += int(non_allowlisted)
        flags = {
            "useful": useful,
            "inaccurate": inaccurate,
            "missed": missed,
            "non_allowlisted": non_allowlisted,
            "disagreement": disagreement,
        }
        public_rows.append(public_row(row, normalized_output, grade, flags))

    denominator = summary["invalid_simple_allowlisted_cases"]
    summary["recall"] = summary["useful_warnings"] / denominator if denominator else 0.0
    gates = {
        "commands_unchanged": summary["changed_commands"] == 0,
        "no_inaccurate_warnings": summary["inaccurate_warnings"] == 0,
        "no_non_allowlisted_warnings": summary["non_allowlisted_warnings"] == 0,
        "recall_at_least_80_percent": summary["recall"] >= 0.8,
        "at_least_20_useful_warnings": summary["useful_warnings"] >= 20,
        "all_results_valid": summary["invalid_results"] == 0,
    }
    summary["gates"] = gates
    if summary["ungradeable"]:
        summary["outcome"] = "inconclusive"
    else:
        summary["outcome"] = "passed" if all(gates.values()) else "failed"
    return {"summary": summary, "public_rows": public_rows}


def write_outputs(output_dir, outputs, scored, allowlist, elapsed):
    output_dir.mkdir(parents=True, exist_ok=True)
    with (output_dir / "candidate-output.jsonl").open("w", encoding="utf-8") as stream:
        for output in outputs:
            stream.write(json.dumps(output, ensure_ascii=False) + "\n")
    summary = {
        **scored["summary"],
        "allowlist": sorted(allowlist),
        "elapsed_seconds": elapsed,
    }
    (output_dir / "results.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    public_rows = scored["public_rows"]
    with (output_dir / "cases.tsv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(
            stream, fieldnames=list(public_rows[0]), delimiter="\t", lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(public_rows)
    return summary


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--commands", required=True, type=pathlib.Path)
    parser.add_argument("--grades", required=True, type=pathlib.Path)
    parser.add_argument("--audit", required=True, type=pathlib.Path)
    parser.add_argument("--output-dir", required=True, type=pathlib.Path)
    args = parser.parse_args(argv)

    audit = json.loads(args.audit.read_text(encoding="utf-8"))
    allowlist = enabled_tools(audit)
    if len(allowlist) < 2:
        raise RuntimeError("audit safety gate failed; do not run the candidate")

    rows = load_jsonl(args.commands)
    grades = load_jsonl(args.grades)
    started = time.perf_counter()
    outputs = []
    for row in rows:
        try:
            output = detector.check(row["command"], allowlist)
            output["valid"] = True
        except Exception as error:  # Preserve a failed result instead of losing a case.
            output = {
                "command": row["command"],
                "checked": False,
                "skip_reason": "checker exception",
                "warnings": [],
                "valid": False,
                "error_type": type(error).__name__,
            }
        output["id"] = row["id"]
        outputs.append(output)
    elapsed = time.perf_counter() - started
    scored = score(rows, grades, outputs, allowlist)
    summary = write_outputs(args.output_dir, outputs, scored, allowlist, elapsed)
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
