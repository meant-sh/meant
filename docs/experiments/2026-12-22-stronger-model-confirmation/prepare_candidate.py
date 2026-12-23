#!/usr/bin/env python3
"""Build an evaluation-only candidate without modifying the baseline lib."""

import argparse
import pathlib
import shutil

HERE = pathlib.Path(__file__).resolve().parent


def replace_once(source, old, new):
    count = source.count(old)
    if count != 1:
        raise ValueError(
            f"baseline mismatch: expected one occurrence, found {count}: {old[:100]!r}"
        )
    return source.replace(old, new, 1)


def transform_suggest(source):
    source = replace_once(
        source,
        'require "$LIB/correction_match.pl";\n',
        'require "$LIB/correction_match.pl";\nrequire "$LIB/provider_checks.pl";\n',
    )
    source = replace_once(
        source,
        "    push @problems, check_names($text, $command, @doubted), check_project_names($command, $rules);\n",
        "    push @problems, check_names($text, $command, @doubted), check_project_names($command, $rules);\n"
        "    push @problems, check_provider_constraints($text, $command);\n",
    )
    source = replace_once(
        source,
        "            push @remaining, check_names($text, $second, @doubted), check_project_names($second, $rules);\n",
        "            push @remaining, check_names($text, $second, @doubted), check_project_names($second, $rules);\n"
        "            push @remaining, check_provider_constraints($text, $second);\n",
    )
    source = replace_once(
        source,
        '    return "fail\\tfm added sudo, which the request did not ask for" if check_added_sudo($text, $failed, $command);\n',
        '    return "fail\\tfm added sudo, which the request did not ask for" if check_added_sudo($text, $failed, $command);\n'
        '    my $provider_failure = provider_constraint_failure($text, $command);\n'
        '    return "fail\\t$provider_failure" if $provider_failure ne \'\';\n',
    )
    return source


def build_candidate(baseline_lib, candidate_lib):
    baseline_lib = pathlib.Path(baseline_lib).resolve()
    candidate_lib = pathlib.Path(candidate_lib).resolve()
    if candidate_lib.exists():
        raise FileExistsError(f"candidate already exists: {candidate_lib}")
    shutil.copytree(baseline_lib, candidate_lib)
    shutil.copy2(HERE / "provider_checks.pl", candidate_lib / "provider_checks.pl")
    suggest = candidate_lib / "suggest.pl"
    suggest.write_text(
        transform_suggest(suggest.read_text(encoding="utf-8")), encoding="utf-8"
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline-lib", required=True, type=pathlib.Path)
    parser.add_argument("--candidate-lib", required=True, type=pathlib.Path)
    args = parser.parse_args(argv)
    build_candidate(args.baseline_lib, args.candidate_lib)
    print(f"Built candidate in {args.candidate_lib}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
