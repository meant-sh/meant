#!/usr/bin/perl
use strict;
use warnings;
use JSON::PP ();

my %CHECK_WRAPPER = map { $_ => 1 } qw(
    sudo doas env xargs nohup nice time command builtin exec noglob nocorrect
    caffeinate timeout gtimeout stdbuf
);
my %CHECK_SHELL_WORD = map { $_ => 1 } qw(do then else elif if while until time ! {);
my %GIT_OPTION_VALUE = map { $_ => 1 } qw(-C --git-dir --work-tree --exec-path -c);
my %PROBLEM_TEXT = (
    'ffmpeg-overwrite' => 'the request forbids overwriting, so ffmpeg must not use -y; use -n for an output that must not be overwritten',
    'git-head-source' => 'the forced push must use the requested local branch instead of HEAD unless the request explicitly asks for HEAD or the current branch',
);
my %FAILURE_TEXT = (
    'ffmpeg-overwrite' => 'fm used ffmpeg -y although the request forbids overwriting',
    'git-head-source' => 'fm used HEAD as the source of a forced push without a request for HEAD or the current branch',
);

sub forbids_overwrite {
    my ($text) = @_;
    return $text =~ /\b(?:do\s+not|don't|never|must\s+not|cannot|can't)\s+overwrite\b|\bwithout\s+overwriting\b/i;
}

sub requests_current_head {
    my ($text) = @_;
    return $text =~ /\bHEAD\b|\b(?:current|checked[-\s]out)\s+branch\b|\bcurrently\s+checked\s+out\b/i;
}

# Only unquote exact options and simple HEAD refspecs that these checks
# understand. The safe ref characters exclude shell separators. Every other
# quoted string remains data, so its metacharacters cannot split the command.
my $SAFE_REF_TEXT = qr/[A-Za-z0-9_.\/\@:+=~^{}-]+/;
my $ACTIVE_SHELL_WORD = qr/(?:-y|-f|--force(?:-with-lease(?:=$SAFE_REF_TEXT)?)?|\+?HEAD(?::$SAFE_REF_TEXT)?)/;
sub simple_command_parts {
    my ($command) = @_;
    $command =~ s/'($ACTIVE_SHELL_WORD)'/$1/g;
    $command =~ s/"($ACTIVE_SHELL_WORD)"/$1/g;
    $command =~ s/'[^']*'|"(?:[^"\\]|\\.)*"/ _ /g;
    return split /\|\||&&|[|;&()]|\$\(/, $command;
}

sub simple_command_words {
    my ($part) = @_;
    my @words = split ' ', $part;
    shift @words while @words && (
        $words[0] =~ /\A\w+=/
        || $CHECK_WRAPPER{$words[0]}
        || $CHECK_SHELL_WORD{$words[0]}
    );
    return @words;
}

sub ffmpeg_forces_overwrite {
    my ($command) = @_;
    for my $part (simple_command_parts($command)) {
        my @words = simple_command_words($part);
        my $tool = shift @words // next;
        $tool =~ s{.*/}{};
        next unless $tool eq 'ffmpeg';
        for my $word (@words) {
            last if $word eq '--';
            return 1 if $word eq '-y';
        }
    }
    return 0;
}

sub git_force_push_uses_head {
    my ($command) = @_;
    for my $part (simple_command_parts($command)) {
        my @words = simple_command_words($part);
        my $tool = shift @words // next;
        $tool =~ s{.*/}{};
        next unless $tool eq 'git';
        my $subcommand = '';
        while (@words) {
            my $word = shift @words;
            if ($word eq 'push') {
                $subcommand = $word;
                last;
            }
            if ($GIT_OPTION_VALUE{$word}) {
                shift @words;
                next;
            }
            next if $word =~ /\A--(?:git-dir|work-tree|exec-path)=/;
            next if $word =~ /\A-/;
            last;
        }
        next unless $subcommand eq 'push';
        my ($forced, $head) = (0, 0);
        for my $word (@words) {
            $forced = 1 if $word eq '-f' || $word =~ /\A--force(?:-with-lease(?:=\S*)?)?\z/ || $word =~ /\A\+/;
            $head = 1 if $word =~ /\A\+?HEAD(?::|\z)/;
        }
        return 1 if $forced && $head;
    }
    return 0;
}

sub provider_constraint_ids {
    my ($text, $command) = @_;
    my @ids;
    push @ids, 'ffmpeg-overwrite' if forbids_overwrite($text) && ffmpeg_forces_overwrite($command);
    push @ids, 'git-head-source' if !requests_current_head($text) && git_force_push_uses_head($command);
    return @ids;
}

sub check_provider_constraints {
    my ($text, $command) = @_;
    return map { $PROBLEM_TEXT{$_} } provider_constraint_ids($text, $command);
}

sub provider_constraint_failure {
    my ($text, $command) = @_;
    my ($first) = provider_constraint_ids($text, $command);
    return defined $first ? $FAILURE_TEXT{$first} : '';
}

sub run_check_batch {
    my $json = JSON::PP->new->utf8;
    while (my $line = <STDIN>) {
        my $case = $json->decode($line);
        my @ids = sort { $a cmp $b } provider_constraint_ids($case->{text}, $case->{command} // '');
        print $json->encode({ pair => $case->{pair}, problems => \@ids }), "\n";
    }
}

run_check_batch() if $0 eq __FILE__;
1;
