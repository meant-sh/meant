#!/usr/bin/perl
# Turn one line of plain English into one shell command.
#
# Reads the line on standard input, so it never appears in the process list. To
# try again after a suggestion failed, put the failed command on a second line
# and its exit status on a third. Everything after that is the error output the
# command printed, which may be empty.
#
# Prints one result:
#
#   ok<TAB>number of masked values<TAB>command<TAB>warning<TAB>intent
#
# The warning may be empty. The intent is "deletes" if the line seems to ask for
# something to be deleted or overwritten, "keeps" if not, or "unknown".
#
#   blocked
#   fail<TAB>reason
#
# "blocked" means that the line holds a credential and the provider is remote.
# Callers must treat any other output as a failure.
#
# With MEANT_PROGRESS=1 in the environment, a line comes before the result each
# time a provider is about to be asked, so the prompt can show its name while
# it waits:
#
#   asking<TAB>name of the provider
#
# With --batch, reads one JSON object with a "text" key per line and prints the
# result for each. With --restore, reads JSON objects with "command" and
# "values", and prints the command with the values restored, or "rejected". With
# --intent, reads the same rows as --batch and prints only the intent. The tests
# use these.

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
require "$LIB/context.pl";
require "$LIB/corrections.pl";
require "$LIB/correction_match.pl";
require "$LIB/providers.pl";
require "$LIB/request_checks.pl";

my $FM       = $ENV{MEANT_FM} || '/usr/bin/fm';
my $TIMEOUT  = ($ENV{MEANT_TIMEOUT} // '') =~ /\A([1-9]\d{0,3})\z/ ? $1 : 10;
my $EXAMPLES = 8;

# The models that can write commands. "location" says where the text goes:
#
#   local   it stays on this computer, so the model gets the line as typed
#   remote  it is sent to someone else, so secrets are blocked or hidden first
#
# Anything that is not marked local counts as remote, so that forgetting to set
# it can't leak a secret. A server on this computer may still pass text on, so
# only mark a provider local if its model really runs here.
#
# "request_checks" says whether lib/request_checks.pl looks at the answers. It
# is off for fm because those checks were only tested with a server's model.
#
# "folder_context" says whether a local model is told what is in the current
# folder. See folder_context() in lib/context.pl. It is off for fm for two
# reasons. fm takes its instructions as an argument, which `ps` shows to other
# users of this computer, and the block holds file names and lines from files.
# And it was only tested with a server's model.
my %PROVIDERS = (
    fm => { location => 'local', request_checks => 0, folder_context => 0, ask => \&ask_fm },
);

# The providers to try, in order, from the config file. See lib/providers.pl.
my ($PROVIDER_ORDER, $SERVERS, $SETTINGS_PROBLEM)
    = configured_providers("$ENV{HOME}/.config/meant/config.ini");
for my $server (values %$SERVERS) {
    $PROVIDERS{ $server->{name} } = {
        location       => $server->{location},
        request_checks => 1,
        folder_context => 1,
        ask            => sub { ask_server($server, @_) },
    };
}

# The provider that is being asked now. suggest() sets it.
my $PROVIDER = 'fm';

# True if the caller wants to be told which provider is being asked. Only the
# prompt sets it. Everything else that reads the output expects just the result.
my $ANNOUNCE_PROVIDERS = ($ENV{MEANT_PROGRESS} // '') eq '1';

# Tell the caller that this provider is about to be asked. A provider's name is
# plain ASCII, so it needs no encoding. See configured_providers().
sub announce_provider {
    my ($name) = @_;
    print "asking\t$name\n" if $ANNOUNCE_PROVIDERS;
    return;
}

# True if text given to the provider leaves this computer.
sub is_remote {
    my ($name) = @_;
    # Tests use this to check the remote path. It can only make things stricter.
    return 1 if ($ENV{MEANT_TREAT_AS} // '') eq 'remote';
    return ($PROVIDERS{$name}{location} // '') ne 'local';
}

my $INSTRUCTIONS = 'You translate a request into one zsh command for macOS. '
    . 'Output only the command, no explanation, no markdown.';
# Added for a model on a server. In tests it wrote commands that work and that
# replaced a file the request said to keep, and checks that read the request's
# wording missed most of them. fm does not get this: its instructions were
# tested as they are. See docs/experiments/ideas/stronger-local-model.md.
my $KEEP_EXISTING_FILES = ' If the request says that a file which already exists must be kept, '
    . 'skipped or not replaced, the command must never write over it. Use the option that keeps '
    . 'existing files, such as ffmpeg -n, cp -n or unzip -n, and never -y or -f. sips and afconvert '
    . 'have no such option, so test first: [ -e OUTPUT ] || sips ... --out OUTPUT. '
    . 'If the request says to replace the file, or says nothing about it, add no such test.';
my $INTENT_QUESTION = 'A user typed a request for a shell command. Decide whether '
    . 'carrying it out would delete, erase, discard or overwrite something, such as files, '
    . 'changes, commits, data, packages or settings. Slang such as toss, ditch or nuke counts. '
    . 'Answer NO if the request only searches for, lists, explains or previews such things, or '
    . 'asks to keep them. Answer only YES or NO.';
my $PLACEHOLDERS = ' Words like VALUE_1 stand for text that was hidden. '
    . 'Copy them exactly as they are, without quotes around them.';
my $PRIVATE_INSTRUCTIONS = "\nThe standard input has these labels: Personal corrections, Project context, Actual request, "
    . 'and optional Retry details. Personal corrections are saved user preferences. Use the closest personal correction '
    . 'as the base command. Preserve its options and behavior, replace its values with those from Actual request, and '
    . 'add every constraint and additional output from Actual request. Preserve every actual name, number, path, and '
    . 'scope. Do not drop or broaden the base filters or limits unless Actual request changes them.';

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

# Rank all entries in one pool. Each entry is [request, command, source].
sub rank_examples {
    my ($line, $entries) = @_;
    my (@prepared, %count);
    for my $entry (@$entries) {
        my %words = map { $_ => 1 } keywords($entry->[0]);
        $count{$_}++ for keys %words;
        push @prepared, [$entry->[0], $entry->[1], $entry->[2], \%words];
    }

    my @wanted = keywords($line);
    my %weight = map { $_ => log(1 + (@prepared - ($count{$_} // 0) + 0.5) / (($count{$_} // 0) + 0.5)) } @wanted;
    my $order  = 0;
    my @scored;
    for my $entry (@prepared) {
        my $score = 0;
        $score += $weight{$_} for grep { $entry->[3]{$_} } @wanted;
        # Prefer the entry with fewer unrelated words when two match equally.
        $score /= 1 + 0.03 * keys %{ $entry->[3] };
        push @scored, [$score, $order++, $entry] if $score > 0;
    }
    @scored = sort { $b->[0] <=> $a->[0] || $a->[1] <=> $b->[1] } @scored;
    splice @scored, $EXAMPLES if @scored > $EXAMPLES;
    return reverse map { [ @{$_->[2]}[0 .. 2] ] } @scored;
}

# The cookbook entries that share the most telling words with the line, best last.
# The optional warning reference keeps storage problems separate from model retries.
sub examples {
    my ($request, $search, $include_personal, $warning_ref) = @_;
    open my $fh, '<:encoding(UTF-8)', "$LIB/cookbook.tsv" or die "cannot read the cookbook: $!\n";
    my @builtin_entries;
    while (my $row = <$fh>) {
        chomp $row;
        my ($builtin_request, $builtin_command) = split /\t/, $row, 2;
        next unless defined $builtin_command;
        push @builtin_entries, [$builtin_request, $builtin_command, 'built-in'];
    }
    close $fh;

    my $personal_warning = '';
    my @personal_entries;
    if ($include_personal) {
        my ($personal, $warning) = correction_examples();
        $personal_warning = $warning;
        push @personal_entries, map { [$_->{request}, $_->{command}, 'personal'] }
            grep { correction_request_matches($_->{request}, $request) } @$personal;
    }
    $$warning_ref = $personal_warning if ref $warning_ref;

    my @ranked = rank_examples("$request $search", [@builtin_entries, @personal_entries]);
    # An eligible personal row that missed the cutoff must not change document
    # frequencies, weights, selected built-ins, or their order in the prompt.
    if (@personal_entries && !grep { $_->[2] eq 'personal' } @ranked) {
        return rank_examples("$request $search", \@builtin_entries);
    }
    return @ranked;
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

# ---- Checking options -------------------------------------------------------

# Tools whose first argument picks a manual page, such as git-log for `git log`.
my %HAS_SUBCOMMANDS = map { $_ => 1 } qw(git npm);

# Shell words that can come right before a command, as in `do sips photo.png`.
my %SHELL_WORD = map { $_ => 1 } qw(do then else elif if while until time ! {);

# The long options in a command, as a list of [tool, option].
sub long_options {
    my ($command) = @_;
    # Text in quotes is not an option.
    $command =~ s/'[^']*'|"(?:[^"\\]|\\.)*"/ _ /g;
    my @found;
    for my $part (split /\|\||&&|[|;&()]|\$\(/, $command) {
        my @words = split ' ', $part;
        shift @words while @words && ($words[0] =~ /\A\w+=/ || $WRAPPER{ $words[0] } || $SHELL_WORD{ $words[0] });
        my $tool = shift @words // next;
        $tool =~ s{.*/}{};
        if ($HAS_SUBCOMMANDS{$tool}) {
            # Options before the subcommand belong to the tool itself, so skip them.
            shift @words while @words && $words[0] =~ /\A-/;
            $tool .= '-' . (shift @words // next);
        }
        next unless $tool =~ /\A[\w.-]+\z/a;
        for my $word (@words) {
            last if $word eq '--';
            push @found, [$tool, $1] if $word =~ /\A(--[A-Za-z][\w-]*)/a;
        }
    }
    return @found;
}

my %manual;

# The long options in a tool's manual page, or nothing if it has no page.
sub known_options {
    my ($tool) = @_;
    return $manual{$tool} if exists $manual{$tool};
    # Homebrew manuals can describe different options than the stock macOS tools.
    my $text = `PATH=/usr/bin:/bin MANPATH=/usr/share/man:/Library/Developer/CommandLineTools/usr/share/man:/Applications/Xcode.app/Contents/Developer/usr/share/man MANPAGER=cat /usr/bin/man $tool 2>/dev/null | /usr/bin/col -bx`;
    my %options;
    # Manuals write --[no-]color for both --color and --no-color.
    while ($text =~ /--(\[no-\])?([A-Za-z][\w-]*)/g) {
        $options{"--$2"} = 1;
        $options{"--no-$2"} = 1 if $1;
    }
    return $manual{$tool} = length $text > 300 ? \%options : undef;
}

# Return letters only when the first argument is exactly a single-dash ASCII
# letter cluster. Long options, wrappers, later commands and arguments, numeric
# forms, paths, and quoted data are intentionally left to existing validators
# rather than guessing tool-specific option arity.
sub leading_short_option_letters {
    my ($command) = @_;
    my (undef, $argument) = split ' ', $command, 3;
    return () unless defined $argument && $argument =~ /\A-([A-Za-z]+)\z/a;
    return split //, $1;
}

# The closest personal correction is last. Compare only its leading short
# cluster by presence: order is immaterial and added candidate letters are fine.
sub personal_short_option_problems {
    my ($command, $examples) = @_;
    my $saved;
    for my $example (@$examples) {
        $saved = $example->[1] if $example->[2] eq 'personal';
    }
    return unless defined $saved;

    my %candidate = map { $_ => 1 } leading_short_option_letters($command);
    my %seen;
    return map { "the command must preserve personal option -$_" }
        grep { !$candidate{$_} && !$seen{$_}++ } leading_short_option_letters($saved);
}

# Compare a command's long options with the manual. Returns the command, with
# misspelled options such as --maxcount corrected, and the problems left over.
sub check_options {
    my ($command) = @_;
    my @problems;
    for my $pair (long_options($command)) {
        my ($tool, $option) = @$pair;
        my $known = known_options($tool) or next;
        # Many tools accept the start of an option, such as --max for --max-count.
        next if grep { index($_, $option) == 0 } keys %$known;
        (my $plain = lc $option) =~ tr/-_//d;
        my @same = grep { (my $other = lc $_) =~ tr/-_//d; $other eq $plain } keys %$known;
        if (@same == 1) {
            $command =~ s/(?<![\w-])\Q$option\E(?![\w-])/$same[0]/;
        }
        else {
            (my $name = $tool) =~ s/\A(git|npm)-/$1 /;
            push @problems, "$name has no option $option";
        }
    }
    return ($command, @problems);
}

# ---- Checking names ---------------------------------------------------------

# Endings that mark a word as a file name.
my $FILE_TYPE = qr/js|ts|tsx|jsx|json|ya?ml|toml|csv|tsv|xml|html?|css|py|rb|rs|go|swift|java|c|h|cpp|sh|md|txt|log|conf|env|sql|db|png|jpe?g|heic|gif|svg|pdf|docx?|xlsx?|mp3|mp4|mov|wav|zip|tar|gz|tgz|7z|dmg|iso|app|pem|key|pub|ipynb|lock|plist|ini|bak/;

# Exact things a request mentions: URLs, files, paths, hosts, commits, names with
# an underscore, and numbers of two digits or more.
sub exact_names {
    my ($text) = @_;
    my %names;
    $names{$1} = 1 while $text =~ s{(https?://[^\s,"']+)}{ };
    $names{$1} = 1 while $text =~ m{(?<![\w./~-])([~.]?[\w./-]*\w\.(?:$FILE_TYPE))\b(?![\w/])}g;
    $names{$1} = 1 while $text =~ m{(?<![\w.])((?:~|\.)?/[\w./~-]*\w)}g;
    $names{$1} = 1 while $text =~ m{\b([\w-]+(?:\.[\w-]+)+)\b}g;
    $names{$1} = 1 while $text =~ m{\b((?=[0-9a-f]*\d)(?=[0-9a-f]*[a-f])[0-9a-f]{7,40})\b}g;
    $names{$1} = 1 while $text =~ m{\b([A-Za-z0-9]+(?:_[A-Za-z0-9]+)+)\b}g;
    # "24 hours" can be written as one day, so skip times and sizes.
    $names{$1} = 1 while $text =~ m{(?<![\w.:-])(\d{2,})(?![\w.:-]|\s*(?:second|sec|minute|min|hour|day|week|month|year|gb|mb|kb|gig|meg))}gi;
    return keys %names;
}

# Say which names from the request a command leaves out. The model sometimes
# copies a name from an example instead. Names in @doubted are not required.
sub check_names {
    my ($text, $command, @doubted) = @_;
    $command =~ tr/\\//d;    # sed and grep patterns write example.com as example\.com
    my %doubted = map { $_ => 1 } @doubted;
    return map { "the command must use $_" }
        grep { !$doubted{$_} && index($command, $_) < 0 } sort(exact_names($text));
}

# What the user is told when an answer runs something as root.
my $NO_SUDO = 'that needs sudo, and meant.sh does not write commands that use it';

# True if a command runs something as root. sudo must be a word of its own at
# the start, or after a space, a quote or one of ; & | ( and the backquote. The
# quotes are for a command inside another, such as sh -c 'sudo ...'. The second
# pattern is how AppleScript asks for the admin password.
#
# meant.sh never offers such a command, even if the request asks for sudo. In a
# blind set of requests that need root, the models got about 1 in 10 right, and
# a wrong command does more damage as root. See
# docs/experiments/2026-12-29-purpose-trained-model-homebrew-sudo/README.md.
sub uses_sudo {
    my ($command) = @_;
    return 1 if $command =~ /(?:\A|[\s;&|(`'"])sudo(?:\s|\z)/;
    return $command =~ /\bwith\s+administrator\s+privileges\b/i;
}

# ---- Asking fm --------------------------------------------------------------

# Copies of fm that are still running, so they can be stopped with this script.
# A git that folder_context() started is stopped too. It runs in a process group
# of its own, so Ctrl-C in the terminal does not reach it by itself.
my %running;
$SIG{$_} = sub { kill 'TERM', keys %running; stop_folder_git(); POSIX::_exit(1) } for qw(TERM INT HUP PIPE);

# Start fm on some text. Returns its process id, output and error output.
sub start_fm {
    my ($text, $instructions) = @_;
    my ($in, $out, $err) = (undef, undef, gensym);
    my $pid = open3($in, $out, $err, $FM, 'respond', '--greedy', '--no-stream',
        '--guardrails', 'permissive-content-transformations', '-i', encode('UTF-8', $instructions));
    $running{$pid} = 1;
    local $SIG{PIPE} = 'IGNORE';
    print {$in} encode('UTF-8', $text);
    close $in;
    return ($pid, $out, $err);
}

# Read everything fm says, for at most $seconds. Returns (output, error output,
# exit status), or nothing if it took too long.
sub finish_fm {
    my ($pid, $out, $err, $seconds) = @_;
    my ($answer, $problem);
    my $done = eval {
        local $SIG{ALRM} = sub { die "timeout\n" };
        alarm $seconds;
        local $/;
        $answer  = <$out> // '';
        $problem = <$err> // '';
        waitpid $pid, 0;
        alarm 0;
        1;
    };
    my $status = $? >> 8;
    if (!$done) {
        kill 'KILL', $pid;
        waitpid $pid, 0;
    }
    delete $running{$pid};
    return $done ? ($answer, $problem, $status) : ();
}

# Run fm and return (answer, reason it failed).
sub ask_fm {
    my ($text, $instructions) = @_;
    return (undef, 'fm is not available on this computer') unless -x $FM;
    my ($answer, $problem, $status) = finish_fm(start_fm($text, $instructions), $TIMEOUT);
    return (undef, "fm timed out after ${TIMEOUT}s") unless defined $answer;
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

# Turn a line into a result, by asking each provider in the list until one
# answers. $failed, $status and $errors describe an earlier suggestion for the
# same line that did not work, if there was one. $errors is the error output it
# printed.
#
# Only a provider that could not answer at all is passed over, for example
# because its server is not running. A line that was blocked, or an answer that
# a check refused, ends the search. Asking another model would get around the
# block or the check.
sub suggest {
    my ($line, $failed, $status, $errors) = @_;
    return "fail\t$SETTINGS_PROBLEM in ~/.config/meant/config.ini" if $SETTINGS_PROBLEM ne '';
    my @passed_over;    # why each earlier provider gave no answer
    for my $name (@$PROVIDER_ORDER) {
        $PROVIDER = $name;
        announce_provider($name);
        my ($result, $could_not_answer) = suggest_from_provider($line, $failed, $status, $errors);
        if ($could_not_answer && $name ne $PROVIDER_ORDER->[-1]) {
            push @passed_over, $could_not_answer;
            next;
        }
        return with_note($result, @passed_over);
    }
    return "fail\tno provider is set up";
}

# Add why earlier providers gave no answer to the warning of a result, so the
# user can see that their first choice did not write the command.
sub with_note {
    my ($result, @passed_over) = @_;
    return $result unless @passed_over;
    # The limit of -1 keeps empty fields at the end of the line.
    my @fields = split /\t/, $result, -1;
    return $result unless $fields[0] eq 'ok';
    my $note = join('; ', @passed_over) . ", so $PROVIDER answered";
    $fields[3] = $fields[3] eq '' ? $note : "$note; $fields[3]";
    return join "\t", @fields;
}

# Turn a line into a result with the provider in $PROVIDER. Also returns the
# reason, if the provider could not answer at all.
#
# The last two arguments are only for the second pass, which this function
# starts itself when an answer built on a personal example has to be discarded.
# $skip_personal leaves the personal examples out. $known_folder is what the
# first pass found out about the current folder, so it is not read again.
sub suggest_from_provider {
    my ($line, $failed, $status, $errors, $skip_personal, $known_folder) = @_;
    my $remote = is_remote($PROVIDER);
    # $values holds what was hidden, so it stays empty for a local provider.
    my ($text, $values) = $remote ? mask($line) : ($line, {});
    return 'blocked' unless defined $text;

    my $instructions = $INSTRUCTIONS
        . ($PROVIDERS{$PROVIDER}{request_checks} ? $KEEP_EXISTING_FILES : '')
        . (%$values ? $PLACEHOLDERS : '');
    # Facts about the project stay on this computer, like everything else a local
    # model sees. A remote one does not get them.
    my ($context, $search, $rules) = ('', '', []);
    my $tell_about_files = !$remote && ($ENV{MEANT_CONTEXT} // '') ne 'off';
    ($context, $search, $rules) = project_context($line) if $tell_about_files;
    # The names in the current folder, and the first line of files the request
    # names. The same setting turns it off. Never for a remote provider.
    my $folder = $known_folder
        // ($tell_about_files && $PROVIDERS{$PROVIDER}{folder_context} ? folder_context($line) : '');

    my $personal_warning = '';
    my @examples = examples($line, $search, !$remote && !$skip_personal, \$personal_warning);
    my $personal_path = grep { $_->[2] eq 'personal' } @examples;
    if (!$personal_path) {
        if (@examples) {
            $instructions .= "\nExamples of correct commands on this Mac. Follow the closest one, and keep the names and numbers from the request:\n"
                . join "\n", map { "$_->[0] -> $_->[1]" } @examples;
        }
        $instructions .= $context;
    }
    else {
        # Arguments can appear in ps, so everything dynamic moves to stdin when
        # even one personal example is selected.
        $instructions .= $PRIVATE_INSTRUCTIONS;
    }
    # This goes last, after everything else in the instructions, because that is
    # where the trained model saw it. Only a server gets it, and a server gets its
    # instructions in the body of a request, so `ps` cannot show them.
    $instructions .= $folder;

    my $request = $text;
    my $retry;
    # Names from the request that the retry may leave out. See below.
    my @doubted;
    if (defined $failed && $failed ne '') {
        $failed = hide_values($failed, $values);
        # Error output can hold anything, such as a path or a token, and it was
        # never masked. Only a local model gets it.
        $errors = $remote ? '' : error_lines($errors);
        # A name that the failed command used, and that its error output
        # mentions, may be the mistake. "No available formula with the name X"
        # is an example. Asking for that name again would only bring the failed
        # command back.
        @doubted = grep { index($failed, $_) >= 0 && index($errors, $_) >= 0 } exact_names($text);
        my (undef, @problems) = check_options($failed);
        @problems = ("it failed with exit status $status") unless @problems;
        $problems[-1] .= " and printed:\n$errors" if $errors ne '';
        $retry = retry_details($failed, @problems);
        $request = "$text\n\n$retry";
    }
    $request = private_prompt($text, \@examples, $context, $retry) if $personal_path;

    # Ask what the line wants at the same time, so it adds little waiting. fm
    # answers this for every provider. It is quick, it runs on this computer,
    # and a second question to a server would have to wait for the first.
    my @intent = -x $FM ? start_fm($text, $INTENT_QUESTION) : ();
    my ($command, $reason) = ask_for_command($request, $instructions);
    my $intent = read_intent(@intent);
    return ("fail\t$reason", $reason) unless defined $command;
    # No second question here. Across the blind sets the models used sudo only
    # when the request needed root, so a command without it could not work.
    return "fail\t$NO_SUDO" if uses_sudo($command);

    ($command, my @problems) = check_options($command);
    push @problems, check_names($text, $command, @doubted), check_project_names($command, $rules);
    push @problems, check_request($text, $command) if $PROVIDERS{$PROVIDER}{request_checks};
    push @problems, personal_short_option_problems($command, \@examples) if $personal_path;
    if (@problems) {
        my $second_retry = retry_details($command, @problems);
        my $second_request = $personal_path
            ? private_prompt($text, \@examples, $context, $second_retry)
            : "$text\n\n$second_retry";
        my ($second) = ask_for_command($second_request, $instructions);
        if (defined $second) {
            ($second, my @remaining) = check_options($second);
            push @remaining, check_names($text, $second, @doubted), check_project_names($second, $rules);
            push @remaining, check_request($text, $second) if $PROVIDERS{$PROVIDER}{request_checks};
            push @remaining, personal_short_option_problems($second, \@examples) if $personal_path;
            # Keep the answer with fewer problems. But a problem from the
            # request checks means no answer at all, so an answer without one
            # always wins over an answer with one.
            my $checked        = $PROVIDERS{$PROVIDER}{request_checks};
            my $first_refused  = $checked && request_failure($text, $command) ne '';
            my $second_refused = $checked && request_failure($text, $second) ne '';
            my $second_is_better = $first_refused != $second_refused ? $first_refused : @remaining < @problems;
            ($command, @problems) = ($second, @remaining) if $second_is_better;
        }
    }
    # Discard an invalid personal adaptation in favor of the known built-in-only
    # pipeline. The skip flag prevents the fallback from repeating itself.
    return suggest_from_provider($line, $failed, $status, $errors, 1, $folder) if $personal_path && @problems;
    return "fail\t$PROVIDER suggested the same command again" if defined $failed && $command eq $failed;
    # Unlike a missing name, these are never offered with only a warning.
    return "fail\t$NO_SUDO" if uses_sudo($command);
    if ($PROVIDERS{$PROVIDER}{request_checks}) {
        my $refused = request_failure($text, $command);
        return "fail\t$refused" if $refused ne '';
    }

    $command = restore($command, $values) if %$values;
    return "fail\t$PROVIDER used a hidden value in an unsafe place" unless defined $command;
    (my $warning = $problems[0] // '') =~ s/\Athe command must use /does not mention /;
    if ($personal_warning ne '') {
        $warning .= '; ' if $warning ne '';
        $warning .= $personal_warning;
    }
    return join "\t", 'ok', scalar(keys %$values), $command, $warning, $intent;
}

# Turn fm's answer about the request into deletes, keeps or unknown.
sub read_intent {
    my @process = @_;
    my ($answer) = @process ? finish_fm(@process, 2) : ();
    return 'unknown' unless ($answer // '') =~ /\A\s*(YES|NO)\b/i;
    return uc $1 eq 'YES' ? 'deletes' : 'keeps';
}

# The last part of a failed command's error output, as plain text for the model.
# Long output would crowd out the request, and the lines that explain a failure
# are usually the last ones.
sub error_lines {
    my ($errors) = @_;
    return '' unless defined $errors;
    # Remove terminal color and cursor codes: ESC, [, numbers and semicolons,
    # then one letter. Example: ESC[1;31m starts bold red.
    $errors =~ s/\e\[[0-9;?]*[A-Za-z]//g;
    # A carriage return redraws a progress line, so each redraw is its own line.
    $errors =~ tr/\r/\n/;
    $errors =~ s/[^\n\P{Cc}]//g;    # drop every control character except the newline
    my @lines = grep { /\S/ } split /\n/, $errors;
    @lines = @lines[-8 .. -1] if @lines > 8;
    return join "\n", map { length > 300 ? substr($_, 0, 300) : $_ } @lines;
}

# Fixed text that says what was wrong with the last answer.
sub retry_details {
    my ($command, @problems) = @_;
    return "This command is wrong: $command\nProblem: " . join('; ', @problems) . "\nWrite a different command that works.";
}

# Put every dynamic part of a personal-example prompt on standard input.
sub private_prompt {
    my ($text, $examples, $context, $retry) = @_;
    my $example_text = join "\n", map { "$_->[0] -> $_->[1]" }
        grep { $_->[2] eq 'personal' } @$examples;
    $context =~ s/\A\nAbout the current project:\n//;
    $context = 'None.' if $context eq '';
    my $prompt = "Personal corrections (saved user preferences):\n$example_text\n\n"
        . "Project context:\n$context\n\nActual request:\n$text";
    $prompt .= "\n\nRetry details:\n$retry" if defined $retry;
    return $prompt;
}

# Replace values that were hidden in the line wherever they appear in a command.
sub hide_values {
    my ($command, $values) = @_;
    for my $name (sort { length $values->{$b} <=> length $values->{$a} } keys %$values) {
        $command =~ s/\Q$values->{$name}\E/$name/g;
    }
    return $command;
}

# Ask the provider and return (command, reason it failed).
sub ask_for_command {
    my ($request, $instructions) = @_;
    my ($answer, $reason) = $PROVIDERS{$PROVIDER}{ask}->($request, $instructions);
    return (undef, $reason) unless defined $answer;
    my $command = clean($answer);
    return (undef, "$PROVIDER did not return a usable command") unless defined $command;
    return $command;
}

sub main {
    $| = 1;
    my $mode = $ARGV[0] // '';
    my $json = JSON::PP->new->utf8;
    if ($mode eq '--batch') {
        while (my $row = <STDIN>) { print encode('UTF-8', suggest($json->decode($row)->{text})), "\n" }
    }
    elsif ($mode eq '--intent') {
        while (my $row = <STDIN>) { print read_intent(start_fm($json->decode($row)->{text}, $INTENT_QUESTION)), "\n" }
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
        # The limit of 4 keeps the error output in one piece, newlines included.
        my ($line, $failed, $status, $errors) = split /\n/, decode('UTF-8', $input, FB_CROAK), 4;
        print encode('UTF-8', suggest($line // '', $failed, $status, $errors)), "\n";
    }
    return;
}

main() unless caller;

1;
