#!/usr/bin/perl
# Decide whether a saved personal request can guide an actual request.
# This module is pure: it performs no I/O and returns only a boolean.

use strict;
use warnings;

my %FILLER = map { $_ => 1 } qw(
    a an the me my i you your am is are was were be been being
    this that these those there here please can could would will of
);
my %VIEW = map { $_ => 1 } qw(show list display print);
my %COMPOUND = map { $_ => 1 } qw(and then also);
my @EXTRA_ACTIONS = qw(
    view add archive build check clean close compress convert copy create delete
    destroy download drop edit eject erase execute extract fetch find flush install
    kill make merge mount move open pull push rebase relocate remove rename reset
    restart restore run search set start stop switch tag truncate unlink unmount
    update write zip
);

# Match the cookbook's deliberately simple ending removal. It is not a full
# English stemmer; unfamiliar forms simply fail to match.
sub _stem_word {
    my ($word) = @_;
    for my $end (qw(ing es ed s)) {
        next unless length($word) - length($end) >= 3 && $word =~ s/$end\z//;
        # Mark only actual ES removal so ambiguous stems can recover their
        # singular without treating terminal e as optional in ordinary words.
        $word .= "\x1eES" if $end eq 'es';
        last;
    }
    return $word;
}

sub _same_token {
    my ($left, $right) = @_;
    return 1 if $left eq $right;

    my $left_has_es = $left =~ s/\x1eES\z//;
    my $right_has_es = $right =~ s/\x1eES\z//;
    return 0 if $left_has_es == $right_has_es;
    my ($stem, $other) = $left_has_es ? ($left, $right) : ($right, $left);

    # An ES plural may add es, replace final y with ies, or add only s to a
    # word ending in e. Compare only marked stems to avoid one/on and ski/sky.
    return 1 if $stem eq $other;
    # Existing terminal-s stemming turns singular process into proces; account
    # for that representation without changing any non-es stemming behavior.
    return 1 if length($other) >= 3 && $stem eq ($other . 's');
    return 1 if ($stem . 'e') eq $other;
    return 1 if $stem =~ s/i\z/y/ && $stem eq $other;
    return 0;
}

sub _signatures_equal {
    my ($left, $right) = @_;
    return 0 unless @$left == @$right;
    for my $index (0 .. $#$left) {
        return 0 unless _same_token($left->[$index], $right->[$index]);
    }
    return 1;
}

sub _canonicalize_view {
    my ($word) = @_;
    return 'view' if $VIEW{$word};
    return 'view' if $VIEW{_stem_word($word)};
    return $word;
}

sub _has_uri_scheme {
    my ($word) = @_;
    return $word =~ m{\A[a-z][a-z0-9+.-]*://};
}

sub _is_path_atom {
    my ($word) = @_;
    # Only explicit filesystem syntax becomes a typed PATH atom. Other names,
    # including Git refs, remotes, hosts, and bare or implicit relative paths,
    # must remain literal so changed identities cannot compare equal.
    return 0 if _has_uri_scheme($word);
    return $word =~ m{\A(?:/|~/|\./|\.\./)};
}

sub _is_literal_atom {
    my ($word) = @_;
    # After URI and explicit-path handling, preserve punctuation and non-ASCII
    # identity text as one atom. Pure alphabetic words still reach normal wording
    # normalization; standalone integers were already typed as NUMBER.
    return $word =~ /[^a-z0-9]/;
}

# Conservatively treat action-like suffixes as commands, even when they could be
# names. Root-prefix checks catch ordinary inflections left by _stem_word, such
# as delet/deleting and updat/update.
sub _is_extra_action {
    my ($word) = @_;
    for my $action (@EXTRA_ACTIONS) {
        my @roots = ($action);
        push @roots, substr($action, 0, -1) if $action =~ /e\z/;
        push @roots, substr($action, 0, -1) . 'i' if $action =~ /y\z/;
        for my $root (@roots) {
            return 1 if length($root) >= 3 && index($word, $root) == 0;
        }
    }
    return 0;
}

# Keep adjacent command and compound markers visible as boundaries. Without
# this check, a chunk such as files.delete would become an opaque PATH atom.
sub _conceals_command_marker {
    my ($word) = @_;
    for my $marker ($word =~ /[.!?]([a-z0-9]+)/g) {
        $marker = _canonicalize_view($marker);
        return 1 if $COMPOUND{$marker} || _is_extra_action($marker);
    }
    return 0;
}

sub _signature {
    my ($text) = @_;
    my $value = lc($text // '');
    $value =~ s/\A\s+|\s+\z//g;
    return [] if $value eq '';

    # Keep internal clause boundaries so a second command cannot compare equal.
    # Terminal sentence punctuation is only surface punctuation.
    $value =~ s/[\r\n;]+/ BOUNDARY /g;
    $value =~ s/[.!?](?=\s+\S)/ BOUNDARY /g;
    $value =~ s/[.!?]+\z//;

    my (@tokens, $seen_meaningful);
    for my $chunk (split /\s+/, $value) {
        next if $chunk eq '';
        if ($chunk eq 'BOUNDARY') {
            push @tokens, $chunk;
            $seen_meaningful = 1;
            next;
        }

        # Quotes, brackets, commas and colons do not distinguish task wording.
        $chunk =~ s/\A["'(\[{]+//;
        $chunk =~ s/["')\]},:]+\z//;
        next if $chunk eq '';
        if (_has_uri_scheme($chunk)) {
            # Preserve the complete lowercased URL as one internal literal so
            # NUMBER, FILLER and stemming rules cannot hide URL differences.
            # Suspicious suffixes add a boundary instead of using generic extraction:
            # equal URLs still match, while an appended command cannot compare equal.
            push @tokens, "\x1eURL" . $chunk;
            push @tokens, 'BOUNDARY' if _conceals_command_marker($chunk);
            $seen_meaningful = 1;
            next;
        }
        if ($chunk =~ /\A\d+\z/) {
            push @tokens, 'NUMBER';
            $seen_meaningful = 1;
            next;
        }
        if (_is_path_atom($chunk) && !_conceals_command_marker($chunk)) {
            push @tokens, 'PATH';
            $seen_meaningful = 1;
            next;
        }
        if (_is_literal_atom($chunk)) {
            # Keep internal punctuation and non-ASCII text intact instead of letting
            # generic extraction erase identity differences such as report-1/report_1.
            push @tokens, "\x1eLITERAL" . $chunk;
            push @tokens, 'BOUNDARY' if _conceals_command_marker($chunk);
            $seen_meaningful = 1;
            next;
        }

        # Only ASCII alphanumeric chunks reach ordinary wording normalization.
        # Standalone integers were typed above; attached letter/digit forms remain
        # single tokens and cannot gain NUMBER wildcards.
        for my $word ($chunk =~ /[a-z0-9]+/g) {
            next if $FILLER{$word};
            $word = 'view' if !$seen_meaningful && ($word eq 'what' || $word eq 'which');
            $word = _canonicalize_view($word);
            if (!$COMPOUND{$word}) {
                $word = _stem_word($word);
            }
            push @tokens, $word;
            $seen_meaningful = 1;
        }
    }
    return \@tokens;
}

sub correction_request_matches {
    my ($saved, $actual) = @_;
    return 1 if defined $saved && defined $actual && $saved eq $actual;
    return 0 unless defined $saved && defined $actual;

    my $left = _signature($saved);
    my $right = _signature($actual);
    return 0 unless @$left && @$right;
    return _signatures_equal($left, $right);
}

1;
