#!/usr/bin/perl
# Turn one line of plain English into one shell command.
#
# Reads the line on standard input, so it never appears in the process list.
# Prints one result:
#
#   ok<TAB>number of masked values<TAB>command
#   blocked
#   fail<TAB>reason
#
# fm is the only provider so far. Callers must treat any other output as a
# failure.
#
# With --batch, reads one JSON object with a "text" key per line and prints the
# result for each. With --restore, reads JSON objects with "command" and
# "values", and prints the command with the values restored, or "rejected". The
# tests use both.

use strict;
use warnings;
use Encode qw(decode encode FB_CROAK);
use File::Basename qw(dirname);
use File::Spec;
use IPC::Open3 qw(open3);
use JSON::PP ();
use POSIX ();
use Symbol qw(gensym);

my $LIB = File::Spec->rel2abs(dirname(__FILE__));
require "$LIB/mask.pl";

my $FM       = $ENV{MEANT_FM} || '/usr/bin/fm';
my $TIMEOUT  = ($ENV{MEANT_TIMEOUT} // '') =~ /\A([1-9]\d{0,3})\z/ ? $1 : 10;
my $EXAMPLES = 8;

my $INSTRUCTIONS = 'You translate a request into one zsh command for macOS. '
    . 'Output only the command, no explanation, no markdown.';
my $PLACEHOLDERS = ' Words like VALUE_1 stand for text that was hidden. '
    . 'Copy them exactly as they are, without quotes around them.';

# ---- Cookbook ---------------------------------------------------------------

my %IGNORED = map { $_ => 1 } qw(
    a an the of to in on my is me this that for and or i all from with by it its
    be as at are has have what show print here how much there up into using use
    specific given specified file files path
);

# The words of a request that say what it is about, without common endings.
sub keywords {
    my ($text) = @_;
    my %seen;
    for my $word (lc($text) =~ /[a-z0-9]+/g) {
        next if $IGNORED{$word};
        for my $end (qw(ing es ed s)) {
            last if length($word) - length($end) >= 3 && $word =~ s/$end\z//;
        }
        $seen{$word} = 1;
    }
    return keys %seen;
}

# The cookbook entries that share the most telling words with the line, best last.
sub examples {
    my ($line) = @_;
    open my $fh, '<:encoding(UTF-8)', "$LIB/fm-cookbook.tsv" or die "cannot read the cookbook: $!\n";
    my (@entries, %count);
    while (my $row = <$fh>) {
        chomp $row;
        my ($request, $command) = split /\t/, $row, 2;
        next unless defined $command;
        my %words = map { $_ => 1 } keywords($request);
        $count{$_}++ for keys %words;
        push @entries, [$request, $command, \%words];
    }
    close $fh;

    my @wanted = keywords($line);
    my %weight = map { $_ => log(1 + (@entries - ($count{$_} // 0) + 0.5) / (($count{$_} // 0) + 0.5)) } @wanted;
    my $order  = 0;
    my @scored;
    for my $entry (@entries) {
        my $score = 0;
        $score += $weight{$_} for grep { $entry->[2]{$_} } @wanted;
        # Prefer the entry with fewer unrelated words when two match equally.
        $score /= 1 + 0.03 * keys %{ $entry->[2] };
        push @scored, [$score, $order++, $entry] if $score > 0;
    }
    @scored = sort { $b->[0] <=> $a->[0] || $a->[1] <=> $b->[1] } @scored;
    splice @scored, $EXAMPLES if @scored > $EXAMPLES;
    return reverse map { $_->[2] } @scored;
}

# ---- Restoring hidden values ------------------------------------------------

# Commands that run their arguments, or part of them, as code.
my %RUNS_CODE = map { $_ => 1 } qw(
    sh bash zsh dash ksh fish eval source ssh sed gsed awk gawk mawk perl python
    python3 ruby node osascript php lua parallel watch su expect
);

# Commands that run the command that follows them.
my %WRAPPER = map { $_ => 1 } qw(
    sudo doas env xargs nohup nice time command builtin exec noglob nocorrect
    caffeinate timeout gtimeout stdbuf
);

sub quote {
    my ($value) = @_;
    return $value if $value =~ m{\A[A-Za-z0-9_./][A-Za-z0-9_./:\@+,-]*\z};
    $value =~ s/'/'\\''/g;
    return "'$value'";
}

# Put the real values back into a command. Returns undef if any placeholder is
# somewhere the value could run as code or change what the command does. See
# "Restoring hidden values" in docs/TRD.md.
sub restore {
    my ($command, $values) = @_;
    # A placeholder alone in quotes means the same without them.
    my $expected = () = $command =~ /VALUE_\d+/g;
    my $restored = 0;
    my $out   = '';
    my @stack = ('plain');    # plain, single, double, tick, brace
    my ($word, $name, $seen_name) = ('', '', 0);    # current word, command name
    my @saved;
    my $end_word = sub {
        if ($word ne '' && !$seen_name && $word !~ /\A[A-Za-z_]\w*=/ && $word !~ /\A-/) {
            (my $base = $word) =~ s{.*/}{}s;
            $base =~ tr/'"\\//d;
            if (!$WRAPPER{$base}) { $name = $base; $seen_name = 1 }
        }
        $word = '';
    };
    my $new_command = sub { $end_word->(); ($name, $seen_name) = ('', 0) };

    pos($command) = 0;
    while (pos($command) < length $command) {
        my $state = $stack[-1];
        if ($command =~ /\G(['"]?)VALUE_(\d+)(?!\d)/gc) {
            my ($open, $key) = ($1, "VALUE_$2");
            return undef unless exists $values->{$key};
            my $value = $values->{$key};
            return undef if $value =~ /[\x00-\x1f\x7f]/;
            if ($open ne '') {
                my $alone = $state eq 'plain' && $command =~ /\G\Q$open\E/gc;
                if (!$alone) {    # an ordinary quote, so go back and read it as one
                    pos($command) = pos($command) - length("$open$key");
                    $command =~ /\G./gcs;
                    if    ($state eq 'plain') { push @stack, $open eq '"' ? 'double' : 'single' }
                    elsif ($state eq 'double' && $open eq '"') { pop @stack }
                    elsif ($state eq 'single' && $open eq "'") { pop @stack }
                    $out  .= $open;
                    $word .= $open;
                    next;
                }
            }
            return undef if !$seen_name && $word !~ /=/;    # it would be the command name
            if ($value !~ /\A\w+\z/a) {
                return undef if $stack[-1] ne 'plain' || grep { $_ eq 'tick' || $_ eq 'brace' } @stack;
                return undef if $RUNS_CODE{$name} || grep { $RUNS_CODE{ $_->[1] } } @saved;
                return undef if $value =~ /\A-/ && $word eq '';
                $out .= quote($value);
            }
            else {
                return undef if grep { $_ eq 'brace' } @stack;
                $out .= $value;
            }
            $word .= 'x';
            $restored++;
            next;
        }

        $command =~ /\G(\\.|\$\(|\$\{|\$'|[<>=]\(|.)/gcs or return undef;
        my $token = $1;
        $out .= $token;
        if ($state eq 'single') {
            if ($token =~ /'\z/) { pop @stack }    # a backslash means nothing here
            $word .= 'x';
            next;
        }
        return undef if $token eq "\$'" && $state ne 'double' && $command =~ /VALUE_\d/;
        if ($token eq '$(' || ($token =~ /\A[<>=]\(\z/ && $state eq 'plain')) {
            push @saved, [$word, $name, $seen_name];
            push @stack, 'plain';
            ($word, $name, $seen_name) = ('', '', 0);
        }
        elsif ($token eq '${') { push @stack, 'brace' }
        elsif ($token eq '}' && $state eq 'brace') { pop @stack }
        elsif ($token eq '`') {
            if ($state eq 'tick') { pop @stack }
            else                  { push @stack, 'tick' }
            $word .= 'x';
        }
        elsif ($token eq '"') {
            if ($state eq 'double') { pop @stack }
            else                    { push @stack, 'double' }
            $word .= $token;
        }
        elsif ($token eq "'" && $state ne 'double') { push @stack, 'single'; $word .= $token }
        elsif ($state eq 'plain') {
            if ($token eq '(') {
                push @saved, [$word, $name, $seen_name];
                push @stack, 'plain';
                ($word, $name, $seen_name) = ('', '', 0);
            }
            elsif ($token eq ')') {
                return undef unless @saved;
                pop @stack;
                my $old = pop @saved;
                ($word, $name, $seen_name) = ($old->[0] . 'x', $old->[1], $old->[2]);
            }
            elsif ($token =~ /[|;&\n]/) { $new_command->() }
            elsif ($token =~ /\s/)      { $end_word->() }
            else                        { $word .= $token }
        }
        else { $word .= $token }
    }
    return undef if $expected && (@stack != 1 || $restored != $expected);
    return $out;
}

# ---- Asking fm --------------------------------------------------------------

my $child;
$SIG{$_} = sub { kill 'TERM', $child if $child; POSIX::_exit(1) } for qw(TERM INT HUP PIPE);

# Run fm and return (answer, reason it failed).
sub ask_fm {
    my ($text, $instructions) = @_;
    return (undef, 'fm is not available on this computer') unless -x $FM;
    my ($in, $out, $err) = (undef, undef, gensym);
    $child = open3($in, $out, $err, $FM, 'respond', '--greedy', '--no-stream',
        '--guardrails', 'permissive-content-transformations', '-i', encode('UTF-8', $instructions));
    my ($answer, $problem) = ('', '');
    my $done = eval {
        local $SIG{ALRM} = sub { die "timeout\n" };
        alarm $TIMEOUT;
        local $SIG{PIPE} = 'IGNORE';
        print {$in} encode('UTF-8', $text);
        close $in;
        local $/;
        $answer  = <$out> // '';
        $problem = <$err> // '';
        waitpid $child, 0;
        alarm 0;
        1;
    };
    my $status = $? >> 8;
    if (!$done) {
        kill 'KILL', $child;
        waitpid $child, 0;
        undef $child;
        return (undef, "fm timed out after ${TIMEOUT}s");
    }
    undef $child;
    return (undef, "run 'sudo fm license' to accept Apple's terms for fm") if $status == 69;
    return (undef, 'fm declined this request') if $problem =~ /guardrail|refus/i;
    return (undef, 'fm returned an error') if $status != 0;
    return (decode('UTF-8', $answer), undef);
}

# Keep only an answer that is one line with no control characters.
sub clean {
    my ($answer) = @_;
    $answer =~ s/\A\s+|\s+\z//g;
    $answer = $1 if $answer =~ /\A```\w*\n(.+?)\n```\z/s || $answer =~ /\A`([^`]+)`\z/;
    return undef if $answer eq '' || $answer =~ /[\x00-\x1f\x7f]/ || length $answer > 2000;
    return $answer;
}

sub suggest {
    my ($line) = @_;
    my ($text, $values) = mask($line);
    return 'blocked' unless defined $text;

    my $instructions = $INSTRUCTIONS . (%$values ? $PLACEHOLDERS : '');
    if (my @examples = examples($line)) {
        $instructions .= "\nExamples of correct commands on this Mac. Follow the closest one, and keep the names and numbers from the request:\n"
            . join "\n", map { "$_->[0] -> $_->[1]" } @examples;
    }
    my ($answer, $reason) = ask_fm($text, $instructions);
    return "fail\t$reason" unless defined $answer;
    my $command = clean($answer);
    return "fail\tfm did not return a usable command" unless defined $command;
    $command = restore($command, $values);
    return "fail\tfm used a hidden value in an unsafe place" unless defined $command;
    return join "\t", 'ok', scalar(keys %$values), $command;
}

$| = 1;
my $mode = $ARGV[0] // '';
my $json = JSON::PP->new->utf8;
if ($mode eq '--batch') {
    while (my $row = <STDIN>) { print encode('UTF-8', suggest($json->decode($row)->{text})), "\n" }
}
elsif ($mode eq '--restore') {
    while (my $row = <STDIN>) {
        my $case = $json->decode($row);
        my $command = restore($case->{command}, $case->{values});
        print encode('UTF-8', defined $command ? "ok\t$command" : 'rejected'), "\n";
    }
}
else {
    my $input = do { local $/; <STDIN> } // '';
    my $line = decode('UTF-8', $input, FB_CROAK);
    chomp $line;
    print encode('UTF-8', suggest($line)), "\n";
}
