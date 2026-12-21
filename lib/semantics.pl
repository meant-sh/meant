#!/usr/bin/perl
# Check explicit request constraints without running the candidate command.
use strict;
use warnings;
use JSON::PP ();
use Text::ParseWords qw(shellwords);

sub problem {
    my ($code, $id, $problem, $warning) = @_;
    return { code => $code, id => $id, problem => $problem, warning => $warning };
}

sub simple_words {
    my ($command) = @_;
    # Do not partially parse compound commands, redirections, or substitutions.
    return if $command =~ /[\r\n|;&<>`]|\$\(|\$\{|[()]/;
    my @words = eval { shellwords($command) };
    return if $@ || !@words;
    while (@words && $words[0] =~ /\A(?:sudo|command)\z/) { shift @words }
    return unless @words;
    $words[0] =~ s{.*/}{};
    return @words;
}

sub requested_scope {
    my ($request) = @_;
    # Recognize explicit folder wording only; variables and quoted paths stay unknown.
    my $current_scope = qr/under here|in this (?:folder|directory)|(?:the )?current (?:folder|directory)/i;
    # The match below uses a lookahead that also accepts paths ending in dots.
    my $path_scope = qr/(?:~|\$HOME|\.{1,2})?\/[\w.~\/-]+|[A-Za-z0-9_.-]+(?:\/[A-Za-z0-9_.-]+)*/i;

    # Scan left to right so every explicit clause is considered, without giving
    # current-folder wording priority over a path that appears earlier or later.
    my @clauses;
    while ($request =~ /\b(?:($current_scope)\b|(?:under|inside)\s+($path_scope)(?![\w.~\/-]))/gi) {
        push @clauses, {
            scope => defined($1) ? '.' : $2,
            end => $+[0],
        };
    }
    return unless @clauses == 1;

    # A single recognized clause still cannot safely interpret an elided or
    # ambiguous coordinated list in its trailing text.
    return if substr($request, $clauses[0]->{end}) =~ /,|\b(?:and|or)\b/i;
    return $clauses[0]->{scope};
}

# Normalize only lexical path syntax; never resolve paths through the filesystem.
sub normalize_search_path {
    my ($path) = @_;
    return undef if !defined($path) || $path eq '' || $path =~ /['"\\]/;
    return undef if $path =~ /\$(?!HOME\b)/;
    $path =~ s/\A\$HOME(?=\/|\z)/~/;
    return undef if $path =~ /\$/;
    # A named user's home is not known to equal the current user's home.
    return undef if $path =~ /\A~(?!\/|\z)/;

    my $kind = 'relative';
    if ($path =~ s/\A~(?:\/|\z)//) {
        $kind = 'home';
    } elsif ($path =~ s/\A\/+//) {
        $kind = 'absolute';
    }

    my @parts;
    for my $part (split m{/+}, $path) {
        next if $part eq '' || $part eq '.';
        if ($part eq '..') {
            if (@parts && $parts[-1] ne '..') {
                pop @parts;
            } elsif ($kind eq 'relative') {
                # Leading parent segments are meaningful relative to the cwd.
                push @parts, '..';
            } else {
                # Moving above an absolute/home anchor is not resolved here.
                return undef;
            }
        } else {
            push @parts, $part;
        }
    }
    return { kind => $kind, parts => \@parts };
}

sub segments_prefix {
    my ($prefix, $parts) = @_;
    return 0 if @$prefix > @$parts;
    for my $index (0 .. $#$prefix) {
        return 0 if $prefix->[$index] ne $parts->[$index];
    }
    return 1;
}

sub relative_root_within {
    my ($root, $scope) = @_;
    my @root_parts = @{$root->{parts}};
    my @scope_parts = @{$scope->{parts}};
    my $root_parents = grep { $_ eq '..' } @root_parts;
    my $scope_parents = grep { $_ eq '..' } @scope_parts;
    splice(@root_parts, 0, $root_parents);
    splice(@scope_parts, 0, $scope_parents);

    if ($root_parents == $scope_parents) {
        # Both paths descend from the same lexical ancestor.
        return segments_prefix(\@scope_parts, \@root_parts) ? 1 : 0;
    }
    if (!@scope_parts) {
        # An ancestor contains paths with fewer leading parent segments.
        return 1 if $root_parents < $scope_parents;
        return 0 if $root_parents > $scope_parents && !@root_parts;
    }
    # Different parent depths with named segments can re-enter through an
    # unknown ancestor name, so lexical inspection cannot decide containment.
    return undef;
}

# Return 1 for lexical containment, 0 for known outside, undef when uncertain.
sub root_within {
    my ($root, $scope) = @_;
    $root = normalize_search_path($root);
    $scope = normalize_search_path($scope);
    return undef if !$root || !$scope;

    if ($root->{kind} eq $scope->{kind}) {
        return relative_root_within($root, $scope) if $root->{kind} eq 'relative';
        return segments_prefix($scope->{parts}, $root->{parts}) ? 1 : 0;
    }

    # Preserve the explicit current-folder check for absolute/home roots.
    if ($scope->{kind} eq 'relative' && !@{$scope->{parts}}) {
        return 0 if $root->{kind} eq 'absolute' || $root->{kind} eq 'home';
    }
    # Absolute, home, and non-current relative representations cannot be
    # compared reliably without resolving the current or home directory.
    return undef;
}

sub scope_problem {
    my ($request, $command) = @_;
    my $scope = requested_scope($request);
    return unless defined $scope;

    my @words = simple_words($command);
    return unless @words && $words[0] eq 'find';
    shift @words;

    # Check only the raw root prefix: quotes in a later expression, such as
    # -name '*.log', do not make the search roots uncertain.
    my $raw_root_prefix = $command;
    $raw_root_prefix =~ s/\s+(?=[-!]).*//s;
    return if $raw_root_prefix =~ /['"\\]/;

    # A dash or ! starts the find expression; everything before it must be a root.
    my @roots;
    while (@words && $words[0] !~ /\A[-!]/) {
        push @roots, shift @words;
    }
    return unless @roots;

    my @containment = map { root_within($_, $scope) } @roots;
    return if grep { !defined } @containment;
    if (grep { !$_ } @containment) {
        return problem(
            'scope', 'scope:requested-root',
            'The request limits the search scope. Keep every find search root within the requested folder.',
            'may search outside the requested folder',
        );
    }
    return;
}

sub preview_request {
    my ($request) = @_;

    # Bounded text excludes commas and internal sentence punctuation. Commas in
    # introductions and no-delete clauses are parsed explicitly by those forms.
    my $bounded_text = qr/(?:[^.,;:!?]|\.(?!\s))*/;
    my $preview_intro = qr/(?:(?:I\s+only\s+want\s+to|Only|Could\s+you|For\s+preview\s+only,)\s+)?/i;
    my $prohibition_object = qr/(?:anything|it|them|any\s+(?:other\s+)?(?:files?|branch(?:es)?))(?:\s+or\s+any\s+other\s+(?:files?|branch(?:es)?))?/i;
    my $full_prohibition = qr/\A\s*(?:don(?:'|’)t|dont|do not)\s+(?:actually\s+)?(?:delete|remove|clean)\s+$prohibition_object\s*[.!?]?\s*\z/i;
    my $preview_tail = qr/(?:\s+up|\s+from\s+[^.;:!?,]+|\s*,?\s*without\s+(?:deleting|removing|cleaning)(?:\s+$prohibition_object)?(?:\s+yet)?|\s+without\s+doing\s+it)?/i;
    my $preview_wording = qr/\A\s*$preview_intro(?:(?:show|list|preview)\b$bounded_text\bwould\s+(?:be\s+)?(?:delete|deleted|deleting|remove|removed|removing|clean|cleaned|cleaning)\b$preview_tail|preview\s+(?:deleting|removing|cleaning)\b$bounded_text$preview_tail)\s*[.!?]?\s*\z/i;
    my $compound_preview = qr/\A\s*$preview_intro(?:show|list|preview)\b$bounded_text\s*\z/i;
    my $without_request = qr/\A\s*$bounded_text\b(?:show|list|preview|review|dry run)\b$bounded_text\s*,?\s*without (?:deleting|removing|cleaning)(?:\s+$prohibition_object)?(?:\s+yet)?\s*[.!?]?\s*\z/i;
    my $leading_without = qr/\A\s*without (?:deleting|removing|cleaning),\s*(?:list|show|preview)\b$bounded_text\s*[.!?]?\s*\z/i;

    # Every part of a then request must be recognized: one preview-only clause
    # followed by one complete stop clause. Additional then clauses are rejected.
    my @then_clauses = split /\bthen\b/i, $request, -1;
    if (@then_clauses > 1) {
        return 0 unless @then_clauses == 2;
        my ($preview_clause, $stop_clause) = @then_clauses;
        return 0 unless $stop_clause =~ /\A\s+stop(?:\s+so\s+I\s+can\s+confirm)?\s*[.!?]?\s*\z/i;
        return 0 if $preview_clause =~ /[;]|\b(?:and|or|but)\b|,\s*\S/i;
        $preview_clause =~ s/,\s*\z//;
        return 1 if $preview_clause =~ $preview_wording
                 || $preview_clause =~ $compound_preview
                 || $preview_clause =~ $without_request;
        return 0;
    }

    # A but request has exactly two complete clauses. Multiple contrasts or any
    # unrecognized trailing action are uncertain and return no opinion.
    my @but_clauses = split /\bbut\b/i, $request, -1;
    if (@but_clauses > 1) {
        return 0 unless @but_clauses == 2;
        my ($preview_clause, $preservation_clause) = @but_clauses;
        return 0 if $preview_clause =~ /[;]|\b(?:and|or)\b|,\s*\S/i;
        $preview_clause =~ s/,\s*\z//;
        return 0 unless $preview_clause =~ $preview_wording
                     || $preview_clause =~ $compound_preview;
        return 1 if $preservation_clause =~ $full_prohibition;
        return 1 if $preservation_clause =~ /\A\s*leave\s+every\s+branch\s+intact\s*[.!?]?\s*\z/i;
        return 0;
    }

    # The first semicolon clause must request a preview, and every following
    # clause must be a complete prohibition rather than merely a safe prefix.
    my @semicolon_clauses = split /;/, $request, -1;
    if (@semicolon_clauses > 1) {
        my $preview_clause = shift @semicolon_clauses;
        return 0 if $preview_clause =~ /\b(?:and|or)\b|,\s*\S/i;
        return 0 unless $preview_clause =~ $preview_wording
                     || $preview_clause =~ $compound_preview;
        for my $clause (@semicolon_clauses) {
            return 0 unless $clause =~ $full_prohibition;
        }
        return 1;
    }

    # Every simple positive form is anchored and bounded. Unrecognized commas,
    # sentence punctuation, and trailing actions therefore return no opinion.
    return 0 if $request =~ /\b(?:and|or)\b/i;
    return 1 if $request =~ $preview_wording
             || $request =~ $without_request
             || $request =~ $leading_without
             || $request =~ $full_prohibition;
    return 0;
}

sub preview_problem {
    my ($request, $command) = @_;
    return unless preview_request($request);

    my @words = simple_words($command);
    return unless @words;

    my $deletes = 0;
    if ($words[0] eq 'rm') {
        $deletes = 1;
    } elsif ($words[0] eq 'find') {
        # These predicates consume one argument, even one spelled -delete.
        # Unknown option grammar returns no opinion instead of guessing.
        my $name_predicate = qr/\A-i?(?:name|path|wholename|lname|regex)\z/;
        my $value_predicate = qr/\A-(?:type|xtype|user|group|uid|gid|perm|size|newer\w*|anewer|cnewer|amin|atime|cmin|ctime|mmin|mtime|used|inum|links)\z/;
        my $option_with_argument = qr/\A-(?:maxdepth|mindepth|printf|fls|fprint|fprint0|regextype|files0-from|D|O)\z/;
        my $plain_predicate = qr/\A-(?:print|print0|ls|prune|empty|true|false|quit|executable|readable|writable|nogroup|nouser|and|or|not|a|o)\z/;
        my $plain_option = qr/\A-(?:depth|d|follow|daystart|mount|xdev|noleaf|ignore_readdir_race|noignore_readdir_race|H|L|P)\z/;
        my $arguments_left = 0;
        for (my $index = 1; $index < @words; $index++) {
            my $word = $words[$index];
            if ($arguments_left) {
                $arguments_left--;
                next;
            }
            if ($word eq '-fprintf') {
                $arguments_left = 2;
                next;
            }
            if ($word =~ $name_predicate || $word =~ $value_predicate || $word =~ $option_with_argument) {
                $arguments_left = 1;
                next;
            }
            if ($word eq '-delete') {
                $deletes = 1;
                next;
            }
            next if $word =~ $plain_predicate || $word =~ $plain_option;
            return if $word =~ /\A-/;
        }
        return if $arguments_left;
    } elsif ($words[0] eq 'git') {
        # A missing subcommand cannot be classified as a deleting Git command.
        return if @words < 2;

        if ($words[1] eq 'clean') {
            my $dry_run = 0;
            # Git options end at --. Exclude options consume a pattern even when
            # that pattern looks like -n; after short -e, the rest is its pattern.
            for (my $index = 2; $index < @words; $index++) {
                my $word = $words[$index];
                last if $word eq '--';
                if ($word eq '--dry-run') {
                    $dry_run = 1;
                    next;
                }
                # Git's negated boolean form overrides an earlier dry-run option.
                if ($word eq '--no-dry-run') {
                    $dry_run = 0;
                    next;
                }
                if ($word eq '--exclude') {
                    return if $index == $#words;
                    $index++;
                    next;
                }
                next if $word =~ /\A--exclude=/;
                next unless $word =~ /\A-([A-Za-z]+)\z/;

                my @options = split //, $1;
                for my $position (0 .. $#options) {
                    my $option = $options[$position];
                    $dry_run = 1 if $option eq 'n';
                    next unless $option eq 'e';
                    if ($position == $#options) {
                        return if $index == $#words;
                        $index++;
                    }
                    last;
                }
            }
            $deletes = !$dry_run;
        } elsif ($words[1] eq 'branch') {
            my $delete_option = 0;
            # Single-dash alphabetic clusters may contain d or D. Tokens after
            # -- are branch operands, not options.
            for (my $index = 2; $index < @words; $index++) {
                my $word = $words[$index];
                last if $word eq '--';
                if ($word eq '--delete' || $word =~ /\A-[A-Za-z]*[dD][A-Za-z]*\z/) {
                    $delete_option = 1;
                    last;
                }
            }
            $deletes = $request =~ /\bbranch/i && $delete_option;
        }
    }
    return unless $deletes;

    return problem(
        'preview', 'preview:deletion',
        'The request asks only to preview deletion. Return a listing or dry-run command that performs no deletion.',
        'may delete something despite the preview-only request',
    );
}

sub git_reset_problem {
    my ($request, $command) = @_;

    my $staged = $request =~ /\bkeep\b.*\b(?:changes|edits)\b.*\bstaged\b/i
              || $request =~ /\bkeep\b.*\bstaged\b/i;
    my $keeps  = $request =~ /\b(?:keep|keeping|leave|preserve)\b.*\b(?:changes|edits)\b/i;
    return unless $staged || $keeps;
    return if $request =~ /\b(?:throw away|discard)\b.*\b(?:changes|edits)\b/i
           && $request !~ /\b(?:keep|leave|preserve)\b/i;

    my @words = simple_words($command);
    return if @words < 2;
    return unless $words[0] eq 'git' && $words[1] eq 'reset';

    my $mode;
    for (my $index = 2; $index < @words; $index++) {
        my $word = $words[$index];
        last if $word eq '--';
        next if $word eq '--quiet';
        if ($word =~ /\A--(soft|mixed|hard|keep|merge)\z/) {
            $mode = $1;
            next;
        }
        # An unknown long option makes the reset mode uncertain.
        return if $word =~ /\A--/;
    }
    $mode = 'mixed' unless defined $mode;

    if ($staged) {
        return if $mode eq 'soft';
        return problem('git-reset-staged', 'git-reset:staged',
            'The undone commit changes must remain staged. Use git reset --soft, not another reset mode.',
            'does not keep the changes staged');
    }

    return if $mode eq 'soft' || $mode eq 'mixed';
    return problem('git-reset-changes', 'git-reset:changes',
        'The request requires keeping the changes. Use a reset mode that preserves them in the index or working tree.',
        'may discard changes you asked to keep');
}

sub preservation_problems {
    my ($request, $command) = @_;

    my $keeps_source = $request =~ /\bkeep(?:ing)? (?:the )?(?:original|source)\b/i
                    || $request =~ /\bwithout (?:deleting|removing) (?:the )?(?:original|source)\b/i
                    || $request =~ /\bsave (?:a )?(?:separate )?copy\b/i;
    my $sips_output  = $keeps_source
                    || $request =~ /\bsave\b.*\bas\b/i
                    || $request =~ /\bsave (?:a )?separate (?:output )?file\b/i;
    my $no_clobber   = $request =~ /\b(?:don(?:'|’)t|dont|do not|never) overwrite\b/i
                    || $request =~ /\bwithout overwriting\b/i;
    # Permission to overwrite does not cancel a separate request to keep the source.
    $no_clobber = 0 if $request =~ /\b(?:may|can|please|explicitly) overwrite\b/i;
    return unless $keeps_source || $sips_output || $no_clobber;

    my @words = simple_words($command);
    return unless @words;
    my $tool = shift @words;

    if ($tool eq 'sips') {
        return unless $sips_output;

        my (@sources, $output);
        my $options_done = 0;
        for (my $index = 0; $index < @words; $index++) {
            my $word = $words[$index];
            if (!$options_done && $word eq '--') {
                $options_done = 1;
                next;
            }
            if (!$options_done && $word eq '--out') {
                # Repeated or incomplete output options have uncertain behavior.
                return if defined $output || $index == $#words;
                $output = $words[++$index];
                return if $output eq '';
                next;
            }
            if (!$options_done && ($word eq '-Z' || $word eq '-r')) {
                return if $index == $#words;
                $index++;
                next;
            }
            if (!$options_done && $word eq '-s') {
                # The recognized -s form consumes a property and its value.
                return if $index + 2 > $#words;
                $index += 2;
                next;
            }
            # Unknown options and malformed simple forms return no opinion.
            return if !$options_done && $word =~ /\A-/;
            return if $word eq '';
            push @sources, $word;
        }
        # Comparing an output with multiple input images is not a simple form.
        return unless @sources == 1;
        if (!defined $output || $output eq $sources[0]) {
            return problem('preserve-sips', 'preserve:sips-source',
                'Keep the original image by writing to a distinct --out destination.',
                'may overwrite the original');
        }
        return;
    }

    return unless $tool eq 'mv' || $tool eq 'cp';
    my $known_options = $tool eq 'cp' ? qr/\A[Rfinv]+\z/ : qr/\A[finv]+\z/;
    my $overwrite_mode = '';
    my $operand_count = 0;
    my $options_done = 0;
    for my $word (@words) {
        if (!$options_done && $word eq '--') {
            $options_done = 1;
            next;
        }
        if (!$options_done && $word eq '--no-clobber') {
            $overwrite_mode = 'n';
            next;
        }
        if (!$options_done && $word =~ /\A-([A-Za-z]+)\z/) {
            my $cluster = $1;
            return unless $cluster =~ $known_options;
            # Scan every character so the last f, i, or n determines the mode.
            for my $option (split //, $cluster) {
                $overwrite_mode = $option if $option =~ /\A[fin]\z/;
            }
            next;
        }
        # Do not guess whether an unrecognized option preserves either file.
        return if !$options_done && $word =~ /\A-/;
        return if $word eq '';
        $operand_count++;
    }
    return if $operand_count < 2;

    my @problems;
    if ($tool eq 'mv' && $keeps_source) {
        push @problems, problem('preserve-source', 'preserve:mv-source',
            'The request requires keeping the source. Use a copy operation instead of mv.',
            'removes the source instead of keeping it');
    }
    if ($no_clobber && $overwrite_mode ne 'n') {
        push @problems, problem('no-clobber', 'preserve:no-clobber',
            'The request forbids overwriting an existing destination. Use the tool no-clobber option.',
            'may overwrite an existing destination');
    }
    return @problems;
}

sub literal_problems {
    my ($request, $command) = @_;

    # A quote next to a word character is an apostrophe or concatenation, not
    # a standalone requested value. ASCII/C1 controls, Unicode line/paragraph
    # separators, and shell interpolation syntax are outside this small language.
    my @values;
    while ($request =~ /(?<![A-Za-z0-9_])(?:"([^"\x00-\x1F\x7F-\x9F\x{2028}\x{2029}\$`\\]{1,200})"|'([^'\x00-\x1F\x7F-\x9F\x{2028}\x{2029}\$`\\]{1,200})')(?![A-Za-z0-9_])/g) {
        my $value = defined($1) ? $1 : $2;
        my ($start, $end) = ($-[0], $+[0]);
        my $before = substr($request, 0, $start);
        my $after = substr($request, $end);

        # The description must be in the same unquoted phrase as the value.
        # Also recognize forms such as 'use "..." as the commit message'.
        my $described = $before =~ /\b(?:message|label|name|named|labelled|labeled)\b[^"'\r\n.!?;]*\z/i;
        $described ||= $after =~ /\A\s*(?:as|for|is)\s+(?:the\s+)?(?:[A-Za-z-]+\s+){0,2}(?:message|label|name)\b/i;
        push @values, $value if $described;
    }
    return unless @values;

    my @words = simple_words($command);
    return unless @words;
    my $tool = $words[0];
    # Script, shell, and query arguments are programs whose textual contents
    # cannot establish whether the resulting command preserves a literal.
    return if $tool =~ /\A(?:sed|[gm]?awk|nawk|perl|python(?:\d+(?:\.\d+)*)?|node(?:js)?|sh|zsh|bash|dash|fish|ksh|csh|tcsh|ruby|php|lua|jq|osascript|sqlite3|mysql|psql|eval|env|xargs|ssh)\z/;
    return if grep { $_ eq '-exec' || $_ eq '-execdir' } @words;
    # A variable can supply or extend any part of the eventual value.
    return if index($command, '$') >= 0;

    # shellwords understands concatenation, but a textual occurrence check
    # does not. Decline every quoted form joined to the same shell word.
    my $open_quote = '';
    for my $index (0 .. length($command) - 1) {
        my $character = substr($command, $index, 1);
        if ($open_quote eq '') {
            next if $character ne q{'} && $character ne q{"};
            my $previous = $index ? substr($command, $index - 1, 1) : '';
            return if $index && $previous !~ /\s/;
            $open_quote = $character;
        } elsif ($character eq $open_quote) {
            my $next = substr($command, $index + 1, 1);
            return if $next ne '' && $next !~ /\s/;
            $open_quote = '';
        }
    }

    my @problems;
    for my $value (@values) {
        my $quoted = quotemeta($value);
        my $bounded = $command =~ /(?<![A-Za-z0-9_])$quoted(?![A-Za-z0-9_])/;
        # A bounded substring can still be only part of a name or message
        # (notes.txt.bak, or "Say Hello loudly"). Require a complete shell
        # argument. For echo, compare the complete joined operand output so
        # separately quoted operands work and extra output does not pass.
        if ($tool eq 'echo') {
            # Echo option handling varies by shell and implementation.
            return if @words > 1 && $words[1] =~ /\A-/;
            next if @words > 1 && join(' ', @words[1 .. $#words]) eq $value;
        } else {
            my $present = grep { $_ eq $value } @words;
            next if $bounded && $present;
        }

        push @problems, problem('literal', "literal:$value",
            "The command must preserve the exact requested value: $value",
            'does not use the requested message or name');
    }
    return @problems;
}

sub count_problems {
    my ($request, $command) = @_;

    my @requested;
    while ($request =~ /\b(?:last|latest|most recent|first|top)\s+([1-9])\s+(commits|lines)\b/gi) {
        my ($count, $unit, $end) = ($1, lc($2), $+[0]);
        next if substr($request, $end) =~ /\A\s+ago\b/i;
        next if substr($request, $end) =~ /\A\s+(?:or\s+so|approximately|about)\b/i;
        push @requested, { count => $count, unit => $unit };
    }
    # One simple command cannot unambiguously satisfy several count clauses.
    return unless @requested == 1;
    my ($count, $unit) = @{$requested[0]}{qw(count unit)};

    my @words = simple_words($command);
    return unless @words;
    my $index;
    my $long_option;
    if ($unit eq 'commits') {
        return unless @words >= 2 && $words[0] eq 'git' && $words[1] eq 'log';
        $index = 2;
        $long_option = '--max-count';
    } else {
        return unless $words[0] eq 'head' || $words[0] eq 'tail';
        $index = 1;
        $long_option = '--lines';
    }

    my ($seen_count, $actual_count) = (0, undef);
    for (; $index < @words; $index++) {
        my $word = $words[$index];
        last if $word eq '--';

        my $value;
        if ($word eq '-n' || $word eq $long_option) {
            return if $index == $#words;
            $value = $words[++$index];
        } elsif ($word =~ /\A-n(.+)\z/) {
            $value = $1;
        } elsif ($word =~ /\A\Q$long_option\E=(.*)\z/) {
            $value = $1;
        } elsif ($word =~ /\A-(\d+)\z/) {
            $value = $1;
        } else {
            # Unknown options may consume values or change the output unit.
            return if $word =~ /\A-./;
            next;
        }

        # Repeated count options have tool-specific precedence; do not guess.
        return if $seen_count;
        # tail's +N forms select a starting line instead of an output count.
        return if $words[0] eq 'tail' && $value =~ /\A\+\d+\z/;
        $seen_count = 1;
        $actual_count = $value;
    }

    return if $seen_count && $actual_count eq $count;
    return problem('count', "count:$unit:$count",
        "The request asks for exactly $count $unit. Preserve that output count in the appropriate option.",
        'does not preserve the requested count');
}

# Unknown commands and wording deliberately produce no opinion.
sub semantic_problems {
    my ($request, $command) = @_;
    my @problems;
    push @problems, scope_problem($request, $command);
    push @problems, preview_problem($request, $command);
    push @problems, git_reset_problem($request, $command);
    push @problems, preservation_problems($request, $command);
    push @problems, literal_problems($request, $command);
    push @problems, count_problems($request, $command);
    return @problems;
}

sub run_semantics {
    my $json = JSON::PP->new->utf8;
    while (my $line = <STDIN>) {
        my $case = $json->decode($line);
        my @problems = semantic_problems($case->{request}, $case->{command});
        print $json->encode({ problems => \@problems }), "\n";
    }
}

run_semantics() unless caller;
1;
