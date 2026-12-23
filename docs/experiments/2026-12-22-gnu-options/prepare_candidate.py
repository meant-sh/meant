#!/usr/bin/env python3
"""Build an evaluation-only candidate with GNU and short-option checks."""

import argparse
import pathlib
import shutil


INSERT_BEFORE_LONG_CHECK = r'''
# Short options are checked only for tools whose stock manuals this experiment
# tests. Other tools retain the baseline behavior rather than guessing.
my %SHORT_CHECKED = map { $_ => 1 } qw(
    sed stat cut grep ls sort du head tail tr wc xargs date readlink realpath
);

# Correct only GNU forms with one unambiguous macOS spelling.
sub correct_gnu_forms {
    my ($command) = @_;
    $command =~ s/(\bstat\s+)-c(\s+)(['"])%s\3/${1}-f${2}${3}%z${3}/g;
    $command =~ s/(\bstat\s+)-c(\s+)%s(?=\s|$)/${1}-f${2}%z/g;
    $command =~ s/\bcut\s+-d\s*(['"])\\t\1/"cut -d \$'\\t'"/eg;
    $command =~ s/\bsed\s+-i''/sed -i ''/g;
    $command =~ s/(\bsed\s+-i)(\s+)(?!(?:''|""))(?=(?:-e\b|['"]|s[\/#|]))/$1 . " ''" . $2/eg;
    return $command;
}

# The short-option words in a command, as [tool, letter]. This deliberately
# mirrors long_options without inferring option arguments or checking find
# predicates and other tools outside the allowlist.
sub short_options {
    my ($command) = @_;
    $command =~ s/'[^']*'|"(?:[^"\\]|\\.)*"/ _ /g;
    my @found;
    for my $part (split /\|\||&&|[|;&()]|\$\(/, $command) {
        my @words = split ' ', $part;
        shift @words while @words && ($words[0] =~ /\A\w+=/ || $WRAPPER{$words[0]} || $SHELL_WORD{$words[0]});
        my $tool = shift @words // next;
        $tool =~ s{.*/}{};
        if ($HAS_SUBCOMMANDS{$tool}) {
            shift @words while @words && $words[0] =~ /\A-/;
            $tool .= '-' . (shift @words // next);
        }
        next unless $SHORT_CHECKED{$tool} && $tool =~ /\A[\w.-]+\z/a;
        for my $word (@words) {
            last if $word eq '--';
            next if $word =~ /\A--/;
            if ($word =~ /\A-([A-Za-z]+)\z/a) {
                push @found, map { [$tool, $_] } split //, $1;
            }
        }
    }
    return @found;
}

my %short_manual;

# Exact single-letter options printed in a stock manual. Combined command
# options are accepted when every letter is documented separately.
sub known_short_options {
    my ($tool) = @_;
    return $short_manual{$tool} if exists $short_manual{$tool};
    my $text = `PATH=/usr/bin:/bin MANPATH=/usr/share/man:/Library/Developer/CommandLineTools/usr/share/man:/Applications/Xcode.app/Contents/Developer/usr/share/man MANPAGER=cat /usr/bin/man $tool 2>/dev/null | /usr/bin/col -bx`;
    return $short_manual{$tool} = undef unless length $text > 300;
    my %options;
    while ($text =~ /(?<![\w-])-([A-Za-z])(?![A-Za-z0-9_-])/ga) {
        $options{$1} = 1;
    }
    return $short_manual{$tool} = \%options;
}

sub check_short_options {
    my ($command) = @_;
    my (@problems, %seen);
    for my $pair (short_options($command)) {
        my ($tool, $letter) = @$pair;
        my $known = known_short_options($tool) or next;
        next if $known->{$letter} || $seen{"$tool:$letter"}++;
        push @problems, "$tool has no option -$letter";
    }
    return @problems;
}

'''

NEW_CHECK = r'''
# Apply unambiguous corrections before checking both long and short options.
# Remaining problems use the existing one-retry path.
sub check_options {
    my ($command) = @_;
    $command = correct_gnu_forms($command);
    ($command, my @long_problems) = check_long_options($command);
    my @short_problems = check_short_options($command);
    return ($command, @long_problems, @short_problems);
}

'''


def replace_once(source, old, new):
    count = source.count(old)
    if count != 1:
        raise ValueError(f"baseline mismatch: expected one occurrence, found {count}")
    return source.replace(old, new, 1)


def transform_suggest(source):
    source = replace_once(
        source,
        "# Compare a command's long options with the manual. Returns the command, with",
        INSERT_BEFORE_LONG_CHECK
        + "# Compare a command's long options with the manual. Returns the command, with",
    )
    source = replace_once(source, "sub check_options {", "sub check_long_options {")
    source = replace_once(source, "# ---- Checking names", NEW_CHECK + "# ---- Checking names")
    return source


def build_candidate(baseline_lib, candidate_lib):
    baseline_lib = pathlib.Path(baseline_lib).resolve()
    candidate_lib = pathlib.Path(candidate_lib).resolve()
    if candidate_lib.exists():
        raise FileExistsError(f"candidate already exists: {candidate_lib}")
    shutil.copytree(baseline_lib, candidate_lib)
    suggest = candidate_lib / "suggest.pl"
    suggest.write_text(transform_suggest(suggest.read_text(encoding="utf-8")), encoding="utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline-lib", required=True, type=pathlib.Path)
    parser.add_argument("--candidate-lib", required=True, type=pathlib.Path)
    args = parser.parse_args(argv)
    build_candidate(args.baseline_lib, args.candidate_lib)
    print(f"Built candidate at {args.candidate_lib}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
