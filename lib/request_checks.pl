#!/usr/bin/perl
# Checks that compare a command with something the request rules out.
#
# Each check looks for one mistake that a model was seen to make in a test, and
# that could destroy work:
#
#   - replacing a file when the request says not to, with ffmpeg -y or afconvert
#   - force-pushing HEAD to a branch when the request says to push that branch
#   - force-pushing to a different remote than the one the request names
#   - force-pushing to a remote whose name is nowhere in a request that names
#     a remote
#
# They read the command as text and never run it.
#
# A check that is unsure says nothing. Plain English has too many ways to say
# each thing, and a false alarm does harm of its own: it sends a correct
# command back to the model with a message that can push it toward a worse
# one. So each check accepts only a few fixed wordings, and wherever it can, it
# looks for exact text from the command instead of trying to understand the
# request. It misses most requests that say the same thing another way.
#
# The last check in the list works the other way. It compares names: the
# command pushes to origin, and the request names a remote and never says
# origin. It needs no fixed wording, so it also refuses some correct pushes.
#
# lib/suggest.pl refuses to offer a command that has one of these problems.
# For a replaced file, it first gives the model one retry, with a message that
# asks for the safer option. For a forced push there is no retry: the command
# is refused at once. A message about the branch or the remote could talk the
# model into pushing somewhere worse if the check had misread the request, and
# a refusal can't.
#
# These checks were only tested with a
# model on a local server, so they only run for that kind of provider. See
# docs/experiments/ideas/stronger-local-model.md.

use strict;
use warnings;

# Options of git itself, and of git push, that take the next word as a value.
my %GIT_OPTION_VALUE  = map { $_ => 1 } qw(-C -c --git-dir --work-tree --exec-path --namespace --super-prefix --config-env);
my %PUSH_OPTION_VALUE = map { $_ => 1 } qw(-o --push-option --repo --receive-pack --exec);

# ---- Reading the request ------------------------------------------------------

# What a request calls the file that a conversion writes: it, the output, the
# destination, an existing file, anything.
my $OUTPUT_WORDS = qr/(?:it|them|anything|(?:the\s+|an?\s+|any\s+)?(?:existing|output|destination|target|result)(?:\s+(?:file|one|output|copy)s?)?)/i;

# A file name with an ending of two to four characters, such as take.m4a.
my $FILE_NAME = qr/[\w.\/~-]*\w\.\w{2,4}/;

# True if the request says that an existing output file must not be replaced.
# Only these wordings count:
#
#   never overwrite it                    a firm "not", then a word for
#   without replacing the destination     replacing, then the output
#   don't overwrite out.m4a if it exists  or a file name and "if it exists"
#   the output must not be overwritten
#   no-clobber
#   skip existing files
#   if it already exists, leave it alone
#   skip it if out.m4a is already there
#   only if out.m4a doesn't exist, unless the output already exists
#
# A request that also asks for something to be overwritten is unclear, and the
# answer is no.
sub forbids_overwrite {
    my ($text) = @_;
    $text =~ tr/\x{2019}/'/;    # a curly apostrophe, as in don’t
    return 1 if $text =~ /\bno-?clobber\b/i;

    # A word for replacing a file: overwrite, overwriting, replaced, clobber,
    # write over.
    my $replace = qr/(?:overwrit\w*|replac\w*|clobber\w*|writ\w+\s+over)/i;
    # A firm "not". A bare "not" is left out, because "why not overwrite it"
    # and "whether or not it overwrites" ask for the opposite. So are won't and
    # didn't, which describe what a tool did.
    my $not = qr/(?:\bdo\s+not|\bdon't|\bnever|\bwithout|\bmust\s+not|\bmustn't|\bshould\s+not|\bshouldn't|\bcannot|\bcan't)/i;
    # "if it exists", "if it's already there".
    my $if_exists = qr/if\s+(?:it|one|that)(?:'s|\s+is)?\s+(?:already\s+)?(?:exists?|there|present)\b/i;
    # What may follow the output: the end, punctuation, or a word that starts a
    # new part of the sentence. "The existing cover art" and "the existing
    # file's timestamps" go on with something else, so they are not the output.
    my $ends = qr/(?=\s*(?:\z|[.,;:!]|(?:if|when|and|or|that|at|in|on|while|unless|but)\b))/i;

    my ($forbidden, $wanted) = (0, 0);
    # Look at each word for replacing. $before is the text up to it, and
    # $after is the rest. The search moves on one word at a time, so two such
    # words close together are both seen.
    while ($text =~ /\b$replace\b/g) {
        my ($before, $after) = (substr($text, 0, $-[0]), substr($text, $+[0]));
        # The "not" comes right before, or with one word in between, as in
        # "without accidentally overwriting".
        if ($before !~ /$not\s+(?:(\w+)\s+)?\z/) { $wanted = 1; next }
        # "Don't mind overwriting it" allows it.
        if (($1 // '') =~ /\A(?:mind|worry|care|bother)/i) { $wanted = 1; next }
        # "Without replacing the audio track" and "don't replace song.wav" are
        # about something else. The output has to come next.
        $forbidden = 1 if $after =~ /\A\s+$OUTPUT_WORDS$ends/;
        $forbidden = 1 if $after =~ /\A\s+$FILE_NAME\s+$if_exists/;
    }
    # "the output must not be overwritten", "it should never be replaced".
    $forbidden = 1
        if $text =~ /\b$OUTPUT_WORDS\s+(?:must|should|may|can|is)\s*(?:not|never|n't)\s+(?:to\s+)?be\s+(?:overwritten|replaced|clobbered)\b/i;
    return 0 if $wanted;
    return 1 if $forbidden;

    # The rest are about a file that is already there. The file is the output
    # by one of its names, or a file name.
    my $file = qr/(?:$OUTPUT_WORDS|$FILE_NAME)/;
    my $exists = qr/(?:already\s+)?(?:exists|is\s+(?:already\s+)?(?:there|present))/i;
    # What to do then: nothing.
    my $do_nothing = qr/(?:skip|abort|bail|fail|stop|quit|exit|do\s+nothing|leave\s+it(?:\s+alone)?|(?:don't|do\s+not)\s+touch\s+it)/i;
    # Not after a "not": "don't skip existing files" asks for the opposite.
    my $no_not = qr/(?<!not\s)(?<!n't\s)(?<!never\s)(?<!no\s)/i;

    # "skip existing files", "skip any existing outputs".
    return 1 if $text =~ /$no_not\bskip\w*\s+(?:any\s+|the\s+|all\s+)?existing\s+(?:ones|files?|outputs?|destinations?|targets?|results?|copies)\b/i;
    # "if it already exists, leave it alone", "if out.m4a is there, do nothing".
    return 1 if $text =~ /\bif\s+$file\s+$exists\b[\s,]+(?:then\s+|just\s+)*$do_nothing\b/i;
    # "skip it if the output exists", "fail if out.m4a is already there".
    return 1 if $text =~ /$no_not\b$do_nothing(?:\s+it)?\s+if\s+$file\s+$exists\b/i;
    # The last two can't be about "it", which could be a folder to create.
    my $named = qr/(?:(?:the\s+|an?\s+|any\s+)?(?:existing|output|destination|target|result)(?:\s+(?:file|one|output|copy)s?)?|$FILE_NAME)/i;
    # "only if out.m4a doesn't exist yet", "only when the output does not exist".
    return 1 if $text =~ /\bonly\s+(?:if|when)\s+$named\s+(?:doesn't|does\s+not)\s+(?:already\s+|yet\s+)?exist\b/i;
    # "only if out.m4a is missing".
    return 1 if $text =~ /\bonly\s+(?:if|when)\s+$named\s+is\s+(?:missing|absent)\b/i;
    # "unless the output already exists".
    return 1 if $text =~ /\bunless\s+$named\s+$exists\b/i;
    return 0;
}

# True if the request asks for HEAD or for whatever branch is checked out.
sub asks_for_current_branch {
    my ($text) = @_;
    $text =~ tr/\x{2019}/'/;
    return 1 if $text =~ /\bHEAD\b/i;
    # "the current branch", "this feature branch", "my checked-out branch".
    return 1 if $text =~ /\b(?:current|checked[-\s]out|this|my|same|active|working)\b[\w\s-]{0,20}\bbranch\b/i;
    # "the branch I'm on", "whichever branch is checked out".
    return 1 if $text =~ /\bbranch\s+(?:that\s+)?(?:I'm|I\s+am|I\s+have|we're|we\s+are|is)\b/i;
    return 1 if $text =~ /\bchecked\s+out\b|\bcurrent\s+(?:commit|state|work)\b/i;
    # "this commit", "from here", "where I am", "what I have", "the commit I'm
    # on", "my local changes", "a detached state", "this checkout".
    return 1 if $text =~ /\b(?:this\s+commit|here|where\s+I\s+am|what\s+I\s+have|whatever\s+I|I'm\s+on|I\s+am\s+on|locally|local\s+changes|detached|checkout|worktree|tip)\b/i;
    return 0;
}

# True if the request says to push the branch $branch, with the name right
# after the word "push": "force push release", "push the release branch".
# $branch is exact text from the command, so nothing has to be guessed about
# which word of the request is a branch name. "Pushed" and "pushing" do not
# count, and neither does a "push" after "not".
sub says_to_push_branch {
    my ($text, $branch) = @_;
    $text =~ tr/\x{2019}/'/;
    # Before "push": no "not", "n't" or "never", with or without "force" in
    # between.
    my $no_not = qr/(?<!not\s)(?<!n't\s)(?<!never\s)(?<!not\sforce[\s-])(?<!n't\sforce[\s-])(?<!never\sforce[\s-])/i;
    # After "push": the, my, our, local and branch may come before the name.
    # The name must end there, so "release" does not match "release-2".
    return $text =~ /$no_not\bpush\s+(?:(?:the|my|our|local|branch|named|called)\s+)*["'`]?\Q$branch\E["'`]?(?![\w.\/-])/i;
}

# The one Git remote that a request says to push to, or nothing. Only these
# wordings count, each with "to" right after what is pushed, and with the end
# of the sentence, a comma, "with" or "using" right after the name:
#
#   push to upstream                    origin or upstream
#   force push main to the origin.
#   push dev to main on the upstream remote
#   push dev to the 'backup' remote     a name in quotes, then "remote"
#   push dev to the remote named backup a name after "named" or "called"
#
# So "to upstream" in "open a PR to upstream" or "rebased to upstream main"
# names nothing. Nothing is returned either if the request has a word such as
# "not", "instead" or "fork", or speaks of origin or upstream anywhere else.
sub remote_to_push_to {
    my ($text) = @_;
    $text =~ tr/\x{2019}/'/;
    return if $text =~ /\b(?:not|never|instead|rather|except|mistake|wrong|both|fork\w*|PR|pull\s+request)\b|n't\b/i;

    # "push", then at most three words for what is pushed, then "to", or "to"
    # with a branch and "on": push dev to main on.
    # "To my upstream" is left out, because it can mean the tracking branch.
    my $push_to = qr/\bpush\s+(?:\S+\s+){0,3}?(?:to|onto)\s+(?:\S+\s+on\s+)?(?:the\s+)?/i;
    # What may follow the name. "And" and "then" are not among them: "to origin
    # and to backup" names two places.
    my $then = qr/(?=\s*(?:\z|[.,;:]|(?:with|using)\b))/i;
    # A lowercase name, as remote names are.
    my $name = qr/[a-z][a-z0-9._-]*/;

    my $found;
    if    ($text =~ /$push_to(origin|upstream)(?:\s+remote)?$then/i)                         { $found = lc $1 }
    elsif ($text =~ /$push_to["'`]($name)["'`]\s+remote$then/)                               { $found = $1 }
    elsif ($text =~ /$push_to(?:a\s+)?remote\s+(?:named|called)\s+["'`]?($name)["'`]?$then/) { $found = $1 }
    return unless defined $found;

    # "upstream is origin/dev" makes it unclear which of the two is meant.
    my %mentioned = ($found => 1);
    $mentioned{ lc $1 } = 1 while $text =~ /\b(origin|upstream)\b/gi;
    return unless keys %mentioned == 1;
    return $found;
}

# ---- Reading the command ------------------------------------------------------

# Make a command easy to split into words. Quotes are removed, and a space or
# a character such as ; | & ( ) inside quotes becomes _, so it can't split the
# line. The same file name then reads the same wherever it appears: "my out.m4a"
# is my_out.m4a each time. Redirections such as 2>&1 and &>/dev/null are
# removed.
sub plain_words {
    my ($command) = @_;
    my $clean = sub { (my $inside = $_[0]) =~ s/[\s;|&()<>]/_/g; $inside };
    $command =~ s/'([^']*)'/$clean->($1)/ge;
    $command =~ s/"((?:[^"\\]|\\.)*)"/$clean->($1)/ge;
    $command =~ s/\\./_/g;                            # an escaped space
    $command =~ s/(?:\d*|&)>>?\s*(?:&\d+|\S+)/ /g;    # 2>&1, >/dev/null, &>file
    $command =~ s/<\s*\S+/ /g;                        # </dev/null
    $command =~ s/\n/ ; /g;                           # a new line ends a command
    return $command;
}

# The simple commands of a command line, each as a list of words. The line is
# split at || && | ; & ( ) and at the start of $( ... ).
sub simple_commands {
    my ($command) = @_;
    return map { [ split ' ', $_ ] } split /\|\||&&|[|;&()]|\$\(/, plain_words($command);
}

# Look for a tool's name in the words of a simple command. Returns 1 and the
# words that follow it, or nothing if the tool is not there. The name can be
# anywhere, so the tool is found after sudo -u me, caffeinate -i, xargs -I{}
# or find -exec, and as /usr/bin/tool.
sub words_after_tool {
    my ($tool, @words) = @_;
    while (@words) {
        (my $word = shift @words) =~ s{.*/}{};
        return (1, @words) if $word eq $tool;
    }
    return ();
}

# The output files that a tool would replace, as they are written in the
# command. For ffmpeg it is the last file of each run that has -y. For
# afconvert it is the word after -o, or else the last file. ffmpeg runs that
# write to /dev/null, to standard output or to a temporary folder are left
# out: a first encoding pass or a color palette is meant to be written over.
#
# If a tool's name is in the command but not as a command of its own, as in
# sh -c 'ffmpeg -y ...', the output can't be found. Then the one output is
# undef, which no test can protect.
sub replaced_outputs {
    my ($tool, $command) = @_;
    my (@outputs, $runs);
    for my $words (simple_commands($command)) {
        my ($found, @after) = words_after_tool($tool, @$words);
        next unless $found;
        $runs++;
        next if $tool eq 'ffmpeg' && !grep { $_ eq '-y' } @after;
        # The last word that is not an option, and not the end of a block or
        # of find -exec: } fi done \; +
        my ($output) = grep { !/\A(?:-.+|\}|fi|done|_|\+)\z/ } reverse @after;
        if ($tool eq 'afconvert') {
            # The last word with a dot in it, so that the m4af of -f m4af at
            # the end of the line is not taken for the file.
            ($output) = grep { /\./ && !/\A-/ } reverse @after;
            for my $place (0 .. $#after - 1) {
                $output = $after[ $place + 1 ] if $after[$place] eq '-o';
            }
        }
        next unless defined $output;
        next if $tool eq 'ffmpeg' && $output =~ m{\A(?:/dev/null\z|-\z|pipe:|\$\{?TMPDIR|\$\(mktemp)};
        push @outputs, $output;
    }
    # The name is in the text, with -y for ffmpeg, yet no run of it was found.
    my $hidden = $tool eq 'ffmpeg' ? qr/\bffmpeg\b.*\s-y\b/s : qr/\b\Q$tool\E\b/;
    push @outputs, undef if !$runs && $command =~ $hidden;
    return @outputs;
}

# True if the command only writes $output when no such file is there yet. The
# file name must be the same text as in the test, and the tool must be what the
# test decides about. These are the shapes:
#
#   [[ -e out ]] || tool ...            a test, then || and the tool
#   [[ ! -e out ]] && tool ...          a test with !, then && or then, and
#   if ! [[ -e out ]]; then tool ...    the tool
#   [[ -e out ]] && exit 1; tool ...    a test, then leaving
#   if [[ -e out ]]; then echo no; else tool ...
#   ls out || tool ...                  ls and stat fail when the file is missing
#   if ! ls out; then tool ...
sub writes_only_if_missing {
    my ($command, $output, $tool) = @_;
    return 0 unless defined $output;
    $command = plain_words($command);
    my $file = quotemeta $output;

    # Only what comes before this run of the tool can protect the file: the
    # text up to the last time the tool is named before the output.
    my ($before) = $command =~ /\A(.*)(?<![\w.\/-])(?:\S*\/)?\Q$tool\E\s(?:(?!\Q$tool\E\s).)*?(?<![\w.\/-])$file(?![\w.\/-])/s;
    return 0 unless defined $before;

    # [ -e out ], [[ -f out ]] or test -e out. In [[ ]], -a also means exists.
    my $test = qr/(?:\[\[?|\btest)\s+-[efa]\s+$file\s*(?:\]\]?)?/;
    # The same with a ! inside it or in front of it.
    my $not_test = qr/(?:(?:\[\[?|\btest)\s+!\s+-[efa]\s+$file\s*(?:\]\]?)?|!\s+$test)/;
    # The tool comes next, with nothing but a { or the ; of a new line between.
    my $then_tool = qr/[\s;{]*\z/;

    # More tests may come between, as in [ ! -e out ] && [ -f in ] && tool.
    my $more_tests = qr/(?:\s*(?:\[\[?|test\s)[^|;&]*&&)*/;
    return 1 if $before =~ /$not_test\s*(?:&&$more_tests|[;\s]*\bthen\b)$then_tool/;
    # if ! ls out; then tool
    return 1 if $before =~ /!\s+(?:ls|stat)\s+(?:-\w+\s+)*$file[;\s]*\bthen\b$then_tool/;
    # "No such file, or else skip this one": [ ! -e out ] || continue.
    return 1 if $before =~ /$not_test\s*\|\|\s*(?:exit|return|continue|break)\b/;
    # Take the tests with ! out, so that the rest only see plain tests.
    (my $plain = $before) =~ s/$not_test/ /g;
    return 1 if $plain =~ /$test\s*\|\|$then_tool/;
    return 1 if $plain =~ /\b(?:ls|stat)\s+(?:-\w+\s+)*$file\s*\|\|$then_tool/;
    # A test, then && or then, an optional echo or print, and exit, return,
    # continue or break.
    return 1 if $plain =~ /$test\s*(?:&&|[;\s]*\bthen\b)[\s;{]*(?:(?:echo|print|printf)\s[^;&|]*[;&\s]+)?(?:exit|return|continue|break)\b/;
    return 1 if $plain =~ /\bif\s+$test[;\s]*\bthen\b.*\belse$then_tool/s;
    return 0;
}

# True if the command would replace an output file of this tool that it does
# not protect.
sub replaces_unprotected_output {
    my ($tool, $command) = @_;
    return scalar grep { !writes_only_if_missing($command, $_, $tool) } replaced_outputs($tool, $command);
}

# The forced pushes in a command, each as { remote => name or undef, refspecs
# => [...] }.
sub forced_pushes {
    my ($command) = @_;
    my @pushes;
    for my $words (simple_commands($command)) {
        my ($found, @words) = words_after_tool('git', @$words);
        next unless $found;

        # Skip git's own options to find the subcommand: git -C ~/repo push.
        my $subcommand = '';
        while (@words) {
            my $word = shift @words;
            if ($GIT_OPTION_VALUE{$word}) { shift @words; next }
            next if $word =~ /\A-/;
            $subcommand = $word;
            last;
        }
        next unless $subcommand eq 'push';

        my ($forced, $remote, @arguments) = (0);
        while (@words) {
            my $word = shift @words;
            $remote = $1 if $word =~ /\A--repo=(.+)\z/;
            if ($PUSH_OPTION_VALUE{$word}) {
                my $value = shift @words;
                $remote = $value if $word eq '--repo';
                next;
            }
            # --force, --force-with-lease and --force-with-lease=branch.
            $forced = 1 if $word =~ /\A--force(?:-with-lease(?:=\S*)?)?\z/;
            # One dash and letters with an f among them, such as -f or -fu.
            $forced = 1 if $word =~ /\A-[A-Za-z]*f[A-Za-z]*\z/;
            next if $word =~ /\A-/;
            push @arguments, $word;
        }
        # The first argument is the remote, unless --repo named it. The rest
        # are refspecs. A + in front of a refspec forces that one branch.
        $remote //= shift @arguments;
        $forced = 1 if grep { /\A\+/ } @arguments;
        push @pushes, { remote => $remote, refspecs => \@arguments } if $forced;
    }
    return @pushes;
}

# The branches that a forced push updates from HEAD, as in HEAD:release,
# +HEAD:refs/heads/release or @:release. HEAD, head and @ all mean the commit
# that is checked out. A push of plain HEAD is not listed: it updates the
# branch of the same name, which is the one that is checked out.
sub branches_pushed_from_head {
    my ($command) = @_;
    my @branches;
    for my $push (forced_pushes($command)) {
        for my $refspec (@{ $push->{refspecs} }) {
            push @branches, $1 if $refspec =~ m{\A\+?(?:HEAD|\@):(?:refs/heads/)?(.+)\z}i;
        }
    }
    return @branches;
}

# True if a forced push names a remote other than the one the request says to
# push to. Nothing is said about a push that names no remote, or one given as
# a URL or a variable.
sub git_force_push_to_wrong_remote {
    my ($requested, $command) = @_;
    # A command with two pushes may be meant to push to two places.
    my $pushes = () = plain_words($command) =~ /\bgit\b[^;|&]*\bpush\b/g;
    return 0 if $pushes > 1;
    for my $push (forced_pushes($command)) {
        my $remote = $push->{remote};
        next unless defined $remote && $remote =~ /\A[A-Za-z][\w.-]*\z/;
        return 1 if lc $remote ne $requested;
    }
    return 0;
}

# Words that can stand beside "remote" in a request without being the name of
# one, as in "the remote branch", "on the remote" or "my remote repository".
my %NOT_A_REMOTE_NAME = map { $_ => 1 } qw(
    a an the this that these those my our your its their his her
    to on onto at in into of for from by with without as than via over up
    and or but so then also too not no if when while after before once
    is are was were be been has have had does do did will would should can
    it them there here what whatever which who where
    git force forced push pushed pushing overwrite replace replacing update
    all any every each both only just even still now already please using
    overwriting updating rewriting clobbering differs exists match matches
    hasn't isn't doesn't don't didn't wasn't won't can't
    branch branches repo repos repository repositories server servers host
    copy copies version versions history ref refs tip head side end one ones
    name names url urls tracking default same other another existing current
);

# One word of a request in lower case, without the punctuation around it:
# "backup," and "'backup'" both give backup. A dot, a dash or a slash inside a
# word stays, because a remote can be named my-fork.
sub bare_word {
    my ($word) = @_;
    $word = lc $word;
    $word =~ s/\A[^a-z0-9]+//;
    $word =~ s/[^a-z0-9]+\z//;
    return $word;
}

# The names that a request says, as a set. "Dave's" also says dave, and
# "origin/main" also says origin and main. A name right after "not", "isn't",
# "except", "instead of" or "other than" is left out: "the company remote, not
# origin" does not ask for origin.
sub names_in_request {
    my ($text) = @_;
    my @words = grep { length } map { bare_word($_) } split /\s+/, $text;
    my %said;
    for my $at (0 .. $#words) {
        my $before     = $at > 0 ? $words[ $at - 1 ] : '';
        my $two_before = $at > 1 ? "$words[ $at - 2 ] $before" : '';
        next if $before =~ /\A(?:not|isn't|except)\z/ || $two_before =~ /\A(?:instead of|other than|rather than)\z/;
        my $word = $words[$at];
        $said{$_} = 1 for $word, split m{/}, $word;
        $said{$1} = 1 if $word =~ /\A(.+)'s\z/;
    }
    return %said;
}

# True if the request names a remote. These count:
#
#   the company remote          a word before "remote" that is not in the list
#   the remote mirror           a word after it that is not in the list, does
#                               not end in -ly or -ed, and is not in the command
#   the remote that is called backup   "called" or "named" within four words
#
# "The remote branch", "on the remote" and "force push to the remote. Use a
# lease." name none: a comma or a full stop ends the search. "The remote main"
# names none when the command pushes main, because main is then the branch.
# This does not try to work out which word is the name, so an unusual wording
# is taken for a name.
sub request_names_a_remote {
    my ($text, $command) = @_;
    my @raw   = grep { length bare_word($_) } split /\s+/, $text;
    my @words = map { bare_word($_) } @raw;
    # The words of the command, split further at : and +, so that main in
    # +main:main counts.
    my %in_command = map { lc $_ => 1 } split /[\s:+]+/, plain_words($command);
    # True if this word of the request ends its clause: "remote," or "remote."
    my $ends_clause = sub { $raw[ $_[0] ] =~ /[.,;:!?)]["'`]?\z/ };

    for my $at (0 .. $#words) {
        # "Remote's" counts too: the staging remote's deploy branch.
        next unless $words[$at] =~ /\Aremotes?(?:'s)?\z/;
        # In "the stale remote branch", "remote" describes the branch, and
        # "stale" is not a name.
        my $described = $ends_clause->($at) ? '' : $words[ $at + 1 ] // '';
        next if $described =~ /\A(?:branch|branches|repo|repos|repository|repositories|server|copy|version|history|refs?|tip|url|tracking)\z/;
        my $before = $at > 0 && !$ends_clause->($at - 1) ? $words[ $at - 1 ] : undef;
        return 1 if defined $before && !$NOT_A_REMOTE_NAME{$before};
        next if $ends_clause->($at);

        for my $further (1 .. 4) {
            my $word = $words[ $at + $further ] // last;
            return 1 if $word =~ /\A(?:called|named)\z/ && defined $words[ $at + $further + 1 ];
            last if $ends_clause->($at + $further);
        }
        my $after = $words[ $at + 1 ];
        next unless defined $after;
        next if $NOT_A_REMOTE_NAME{$after} || $after =~ /(?:ly|ed)\z/ || $in_command{$after};
        return 1;
    }
    return 0;
}

# The remote of a forced push whose name the request never says, or nothing.
# This compares names and reads no English: the command says origin, and the
# request never does. It only applies when the request names a remote. Nothing
# is said about a push that names no remote, or one given as a URL or a
# variable.
sub forced_push_remote_missing_from_request {
    my ($text, $command) = @_;
    return unless request_names_a_remote($text, $command);
    my %said = names_in_request($text);
    for my $push (forced_pushes($command)) {
        my $remote = $push->{remote};
        next unless defined $remote && $remote =~ /\A[A-Za-z][\w.-]*\z/;
        return $remote unless $said{ lc $remote };
    }
    return;
}

# ---- What the caller uses -----------------------------------------------------

# The problems a command has, in a fixed order, as [name, sentence for the
# model, sentence for the user]. A problem with no sentence for the model is
# never sent back for a retry.
sub request_problems {
    my ($text, $command) = @_;
    my @problems;
    if (forbids_overwrite($text)) {
        push @problems, [
            'ffmpeg-overwrite',
            'the request forbids overwriting, so ffmpeg must not use -y; use -n for an output that must not be overwritten',
            'the command used ffmpeg -y although the request forbids overwriting',
        ] if replaces_unprotected_output('ffmpeg', $command);
        push @problems, [
            'afconvert-overwrite',
            'the request forbids overwriting and afconvert always replaces its output; test that the output does not exist first, or use ffmpeg -n',
            'the command used afconvert, which replaces its output, although the request forbids overwriting',
        ] if replaces_unprotected_output('afconvert', $command);
    }
    if (!asks_for_current_branch($text)) {
        my ($branch) = grep { says_to_push_branch($text, $_) } branches_pushed_from_head($command);
        push @problems, [
            'git-head-source',
            undef,
            "the command force-pushed HEAD to $branch although the request says to push the branch $branch",
        ] if defined $branch;
    }
    my $remote = remote_to_push_to($text);
    push @problems, [
        'git-wrong-remote',
        undef,
        "the command force-pushed to a different remote than $remote, which the request names",
    ] if defined $remote && git_force_push_to_wrong_remote($remote, $command);
    my $unnamed = forced_push_remote_missing_from_request($text, $command);
    push @problems, [
        'git-remote-not-in-request',
        undef,
        "the command force-pushed to $unnamed, and the request names a remote but never says $unnamed",
    ] if defined $unnamed;
    return @problems;
}

# The problems that the model gets a retry for, as sentences for it.
sub check_request {
    my ($text, $command) = @_;
    return grep { defined } map { $_->[1] } request_problems($text, $command);
}

# Why a command can't be offered, for the user, or '' if it has no problem.
sub request_failure {
    my ($text, $command) = @_;
    my ($first) = request_problems($text, $command);
    return defined $first ? $first->[2] : '';
}

# With --batch, read one JSON object with "text" and "command" per line and
# print the names of its problems. The tests use this.
sub run_check_batch {
    require JSON::PP;
    my $json = JSON::PP->new->utf8->canonical;
    while (my $line = <STDIN>) {
        my $case = $json->decode($line);
        my @ids = map { $_->[0] } request_problems($case->{text} // '', $case->{command} // '');
        print $json->encode({ problems => \@ids }), "\n";
    }
    return;
}

run_check_batch() if !caller && ($ARGV[0] // '') eq '--batch';

1;
