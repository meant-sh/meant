#!/usr/bin/perl
# Add one record to the outcome log: what happened to one suggestion from the
# model. The log is off unless the user turns it on in `meant settings`.
#
# meant.plugin.zsh runs this in the background. It reads names and values on
# standard input, each followed by one NUL, so that no text of the user's shows
# in the process list:
#
#   outcome NUL ran NUL request NUL what day is it tomorrow? NUL ...
#
# The names are outcome, retry, provider, version, request, suggestion, ran,
# exit_status, failed, reason and errors. An empty value is the same as a
# missing one. One JSON object is added to ~/.local/share/meant/outcomes.jsonl.
# Nothing is printed. If the record can't be written it is dropped, because a
# log must never get in the way of the prompt.

use strict;
use warnings;
use Encode qw(decode);
use Fcntl qw(:DEFAULT :flock :mode);
use File::Basename qw(dirname);
use JSON::PP ();
use POSIX qw(strftime);

# For prepare_correction_directory(), which makes the shared folder that only
# the user can read. It loads lib/mask.pl too.
require(dirname(__FILE__) . '/corrections.pl');

# What can happen to a suggestion:
#   ran        the user ran it as it was offered
#   edited     the user changed it and ran that
#   cancelled  the user left it without running anything
#   blocked    meant.sh refused to offer it, because it was detected as destructive
#   no_answer  no usable command came back
my %OUTCOMES = map { $_ => 1 } qw(ran edited cancelled blocked no_answer);

# The fields that hold text of the user's, or text a command printed.
my @TEXT_FIELDS = qw(request suggestion ran errors);

# The most characters to keep of one text field. lib/error_tail.pl already keeps
# no more error output than this.
my $LONGEST = 4000;

sub outcome_file {
    return ($ENV{HOME} // '') . '/.local/share/meant/outcomes.jsonl';
}

# Return text with passwords replaced by HIDDEN, or undef if it holds a
# credential in a recognized format, such as an API key.
#
# Only two of the rules in lib/mask.pl are used: words after a label such as
# "password is", and places where a command takes a password, such as
# `curl -u name:X`. Its other rules hide every unusual word and all quoted
# text. They are right for a model on someone else's computer, but here they
# would turn `date -v+1d` into `date VALUE_1`, and the log is kept to find out
# which commands were wrong.
sub hide_secrets {
    my ($text) = @_;
    return undef if holds_credential($text);
    my @spans = grep { $_->[1] > $_->[0] } labeled_spans($text), positional_spans($text);
    # Replace from the end, so the positions of earlier spans stay right. Skip a
    # span that overlaps one already replaced.
    my $replaced_from = length $text;
    for my $span (sort { $b->[1] <=> $a->[1] } @spans) {
        my ($from, $to) = @$span;
        next if $to > $replaced_from;
        substr($text, $from, $to - $from) = 'HIDDEN';
        $replaced_from = $from;
    }
    return $text;
}

# Turn the names and values from standard input into the record to write.
# Returns nothing if they don't describe an outcome.
sub outcome_record {
    my (%given) = @_;
    return unless $OUTCOMES{ $given{outcome} // '' };

    my %record = (
        time    => strftime('%Y-%m-%dT%H:%M:%SZ', gmtime),
        outcome => $given{outcome},
        retry   => $given{retry} ? JSON::PP::true : JSON::PP::false,
    );
    for my $name (qw(provider version reason)) {
        $record{$name} = $given{$name} if length($given{$name} // '');
    }
    if (($given{exit_status} // '') =~ /\A\d{1,3}\z/) {
        $record{exit_status} = $given{exit_status} + 0;
        $record{failed} = $given{failed} ? JSON::PP::true : JSON::PP::false;
    }

    # The command that ran only says something new if it is not the suggestion.
    delete $given{ran} if ($given{ran} // '') eq ($given{suggestion} // '');

    my %text;
    for my $name (@TEXT_FIELDS) {
        next unless length($given{$name} // '');
        my $hidden = hide_secrets(substr $given{$name}, 0, $LONGEST);
        # One credential anywhere keeps all of the text out of the file. The
        # outcome is still worth counting.
        if (!defined $hidden) {
            $record{text_withheld} = JSON::PP::true;
            return \%record;
        }
        $text{$name} = $hidden;
    }
    return { %record, %text };
}

# Add one line to the file. Returns true if it was written.
sub append_outcome {
    my ($line) = @_;
    return 0 unless ($ENV{HOME} // '') ne '';
    my $file = outcome_file();
    return 0 unless prepare_correction_directory(dirname($file));

    # O_NOFOLLOW refuses a symbolic link, and O_NONBLOCK keeps a named pipe at
    # this path from blocking the open. Neither changes how a regular file opens.
    return 0 unless sysopen(my $fh, $file, O_WRONLY | O_APPEND | O_CREAT | O_NOFOLLOW | O_NONBLOCK, 0600);
    return 0 unless S_ISREG((stat $fh)[2]);
    return 0 unless chmod 0600, $fh;
    # Two terminals can finish a command at the same moment.
    return 0 unless flock($fh, LOCK_EX);
    my $written = syswrite $fh, $line;
    return close($fh) && defined $written && $written == length $line;
}

sub run_outcomes {
    binmode STDIN;
    my $input = do { local $/; <STDIN> } // '';
    # Error output can be any bytes. A byte that is not UTF-8 becomes the
    # replacement character, so the record is still valid JSON.
    my @parts = map { decode('UTF-8', $_) } split /\0/, $input, -1;
    pop @parts if @parts % 2;    # the empty piece after the last NUL
    my $record = outcome_record(@parts) or return;
    append_outcome(JSON::PP->new->utf8->canonical->encode($record) . "\n");
    return;
}

# Never let a failure here print into the user's terminal.
eval { run_outcomes() } unless caller;

1;
