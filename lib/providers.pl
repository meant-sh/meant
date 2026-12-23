#!/usr/bin/perl
# Which models write commands, and how to ask one that runs on a local server.
#
# fm needs no settings. Any other provider is a server on this computer that
# speaks the Chat Completions API, such as llama.cpp's llama-server. The user
# starts the server and describes it in ~/.config/meant/config.ini:
#
#   [meant]
#   providers = qwen, fm
#
#   [qwen]
#   base_url = http://127.0.0.1:8080/v1
#   model = qwen2.5-coder-14b-instruct-q4_k_m
#   location = local
#   timeout = 10
#
# Providers are tried in the order of the list. Without the list, only fm is
# used. See "Using a model on a local server" in docs/CONFIGURATION.md.

use strict;
use warnings;
use Encode qw(decode encode);
use HTTP::Tiny ();
use JSON::PP ();

# Section names that are not providers a user can define.
my %RESERVED_NAME = map { $_ => 1 } qw(meant fm);

# Only a server on this computer can be asked for now: 127.0.0.1 or [::1], an
# optional port, and an optional path of plain characters. A request to it is
# not encrypted, so it must never go to another machine. The name localhost is
# left out because the hosts file can point it somewhere else. The a at the end
# keeps \d and \w to ASCII.
my $LOCAL_URL = qr{\Ahttp://(?:127\.0\.0\.1|\[::1\])(?::\d{1,5})?(?:/[\w.~-]+)*/?\z}a;

# Read the config file into { section => { key => value } }. It reads lines the
# same way as _meant_setting in meant.plugin.zsh: a later value replaces an
# earlier one, and lines that start with ; or # are comments.
sub read_config {
    my ($file) = @_;
    my (%config, $section);
    open my $fh, '<:encoding(UTF-8)', $file or return \%config;
    while (my $row = <$fh>) {
        $row =~ s/\A\s+|\s+\z//g;
        next if $row eq '' || $row =~ /\A[;#]/;
        if ($row =~ /\A\[(.*)\]\z/) { $section = $1; next }
        next unless defined $section && $row =~ /\A([^=]*?)\s*=\s*(.*)\z/;
        $config{$section}{$1} = $2;
    }
    close $fh;
    return \%config;
}

# The providers to try. Returns (names in order, settings of each server by
# name, what is wrong with the settings). The last one is '' if all is well.
# A mistake is reported instead of skipped, so that a typing error can't
# quietly send requests to a different model than the user chose.
sub configured_providers {
    my ($file) = @_;
    my $config = read_config($file);
    my $list   = $config->{meant}{providers} // '';
    my @names  = grep { $_ ne '' } split /[\s,]+/, $list;
    return (['fm'], {}, '') unless @names;

    my (%servers, %seen);
    for my $name (@names) {
        return ([], {}, "providers lists $name twice") if $seen{$name}++;
        next if $name eq 'fm';
        # A name is a letter, then letters, digits, _ and -.
        my $usable = !$RESERVED_NAME{$name} && $name =~ /\A[A-Za-z][\w-]*\z/a;
        return ([], {}, "$name can't be the name of a provider") unless $usable;
        my $section = $config->{$name}
            or return ([], {}, "providers lists $name, which has no [$name] section");

        my $format = $section->{format} // 'openai';
        return ([], {}, "[$name] has a format other than openai, the only one that works so far") if $format ne 'openai';
        my $base_url = $section->{base_url} // '';
        return ([], {}, "[$name] needs a base_url on this computer, such as http://127.0.0.1:8080/v1")
            unless $base_url =~ $LOCAL_URL;
        my $model = $section->{model} // '';
        return ([], {}, "[$name] needs a model") if $model eq '';
        # One to four digits that don't start with 0, the same as for fm.
        my $timeout = ($section->{timeout} // '') =~ /\A([1-9]\d{0,3})\z/ ? $1 : 10;

        $base_url =~ s{/\z}{};
        $servers{$name} = {
            name     => $name,
            base_url => $base_url,
            model    => $model,
            timeout  => $timeout,
            # Only the user can know that the server keeps the text on this
            # computer, so anything but "local" counts as remote.
            location => ($section->{location} // '') eq 'local' ? 'local' : 'remote',
        };
    }
    return (\@names, \%servers, '');
}

# Ask a server for an answer. Returns (answer, reason it failed).
#
# The request goes in the body of an HTTP request, never in an argument, so
# `ps` can't show it. The messages are the same two that fm sends to a custom
# model provider: the instructions as the system message, and the request as
# the user's. Temperature 0 makes the model give its most likely answer, as
# --greedy does for fm.
sub ask_server {
    my ($server, $text, $instructions) = @_;
    my $name = $server->{name};
    my $body = JSON::PP->new->utf8->encode({
        model       => $server->{model},
        temperature => 0,
        stream      => JSON::PP::false,
        messages    => [
            { role => 'system', content => $instructions },
            { role => 'user',   content => $text },
        ],
    });

    # Setting the proxies to undef stops HTTP::Tiny from reading http_proxy and
    # all_proxy from the environment. A proxy would get the user's request.
    # Following no redirects keeps the server from sending us anywhere else.
    my $http = HTTP::Tiny->new(
        timeout      => $server->{timeout},
        max_redirect => 0,
        proxy        => undef,
        http_proxy   => undef,
        https_proxy  => undef,
    );
    # HTTP::Tiny's timeout is for each read, so the alarm limits the whole call.
    # HTTP::Tiny catches the alarm itself and reports it like its own timeout,
    # as status 599 below. The eval is here in case a later version does not.
    my $response;
    my $done = eval {
        local $SIG{ALRM} = sub { die "timeout\n" };
        alarm $server->{timeout};
        $response = $http->post(
            "$server->{base_url}/chat/completions",
            { headers => { 'Content-Type' => 'application/json' }, content => $body },
        );
        alarm 0;
        1;
    };
    alarm 0;
    return (undef, "$name timed out after $server->{timeout}s") unless $done;

    # HTTP::Tiny reports a failure of its own, such as no connection, as status
    # 599 with the reason as the content.
    if ($response->{status} == 599) {
        return (undef, "$name timed out after $server->{timeout}s") if $response->{content} =~ /timed? ?out/i;
        return (undef, "$name is not running at $server->{base_url}") if $response->{content} =~ /connect|refused/i;
        return (undef, "$name stopped before it answered");
    }
    return (undef, "$name returned an error ($response->{status})") unless $response->{success};

    my $answer = eval { JSON::PP->new->utf8->decode($response->{content})->{choices}[0]{message}{content} };
    return (undef, "$name did not return a usable answer") unless defined $answer && !ref $answer;
    return ($answer, undef);
}

1;
