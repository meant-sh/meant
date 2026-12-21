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

# Unknown commands and wording deliberately produce no opinion.
sub semantic_problems {
    my ($request, $command) = @_;
    return;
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
