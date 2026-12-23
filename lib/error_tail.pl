#!/usr/bin/perl
# Pass error output through unchanged, and keep a copy of its last part.
#
#   error_tail.pl FILE
#
# meant.plugin.zsh points a suggested command's standard error at this script.
# Everything read from standard input is written to standard output at once, so
# the user sees it as usual. FILE always holds the last part of it. If the
# command fails, the plugin reads FILE so that the next try can say what went
# wrong.

use strict;
use warnings;

# How much of the error output to keep, in bytes. Errors that explain a failure
# are usually the last thing a command prints.
my $KEEP = 4000;

# Ctrl-C, Ctrl-\ and Ctrl-Z are meant for the command. If they stopped this
# script first, a command that carries on after them would lose its error
# output, or be killed when it next wrote some.
$SIG{$_} = 'IGNORE' for qw(INT QUIT TSTP);

# The plugin creates FILE so that only the user can read it. Keep it open, so
# that nothing is written to a new file after the plugin has deleted this one.
my ($path) = @ARGV;
my $file;
open $file, '+<', $path or undef $file;

my $tail = '';
# sysread and syswrite skip Perl's buffers, so text appears as soon as the
# command writes it.
while (sysread STDIN, my $chunk, 65536) {
    show($chunk);
    next unless $file;
    $tail .= $chunk;
    $tail = substr $tail, -$KEEP if length $tail > $KEEP;
    save($tail);
}

# Write all of a chunk to standard output. One syswrite may take only part of it.
sub show {
    my ($chunk) = @_;
    my $written = 0;
    while ($written < length $chunk) {
        my $count = syswrite STDOUT, $chunk, length($chunk) - $written, $written;
        last unless defined $count;
        $written += $count;
    }
    return;
}

# Replace what FILE holds with the newest tail.
sub save {
    my ($text) = @_;
    sysseek $file, 0, 0;
    truncate $file, 0;
    syswrite $file, $text;
    return;
}
