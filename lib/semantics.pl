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
    return '.' if $request =~ /\b(?:under here|in this (?:folder|directory)|(?:the )?current (?:folder|directory))\b/i;
    return $1 if $request =~ /\b(?:under|inside)\s+((?:~|\.{1,2})?\/[\w.~\/-]+|[A-Za-z0-9_.-]+(?:\/[A-Za-z0-9_.-]+)*)\b/i;
    return;
}

# Return 1 for textual containment, 0 for known outside, undef when uncertain.
sub root_within {
    my ($root, $scope) = @_;
    return undef if $root =~ /['"\\]/ || $root =~ /\$(?!HOME\b)/;
    # Keep a lone "/" intact; stripping its slash would turn it into an empty,
    # apparently relative root instead of the filesystem root.
    $root =~ s{/\z}{} if $root ne '/';
    $scope =~ s{/\z}{} if $scope ne '/';
    if ($scope eq '.') {
        return 0 if $root =~ /\A(?:~|\$HOME|\/|\.\.(?:\/|\z))/;
        return undef if $root =~ /\A\$/;
        return 1 if $root eq '.' || $root =~ /\A\.\// || $root !~ /\A\.\./;
    }
    return 1 if $root eq $scope || index($root, "$scope/") == 0;
    return 0 if $root =~ /\A(?:~|\$HOME|\/)/ && $scope =~ /\A(?:~|\$HOME|\/)/;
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

# Unknown commands and wording deliberately produce no opinion.
sub semantic_problems {
    my ($request, $command) = @_;
    my @problems;
    push @problems, scope_problem($request, $command);
    return @problems;
}

sub main {
    my $json = JSON::PP->new->utf8;
    while (my $line = <STDIN>) {
        my $case = $json->decode($line);
        my @problems = semantic_problems($case->{request}, $case->{command});
        print $json->encode({ problems => \@problems }), "\n";
    }
}

main() unless caller;
1;
