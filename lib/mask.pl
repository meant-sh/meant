#!/usr/bin/perl
# Hide secrets in a line before it is sent to a remote model.
#
# Reads the line on standard input, so it never appears in the process list, and
# prints one JSON object:
#
#   {"blocked":false,"text":"extract payroll.zip, the password is VALUE_1",
#    "values":{"VALUE_1":"Winter2026!"}}
#
# When the line holds a credential in a recognized format, "blocked" is true,
# "text" is null, and nothing may be sent. On any error this exits with a
# non-zero status and prints nothing to standard output. Callers must treat that
# as blocked too.
#
# With --batch, reads one JSON object with a "text" key per line and prints one
# result per line. The tests use this.

use strict;
use warnings;
use Encode qw(decode FB_CROAK);
use File::Basename qw(dirname);
use JSON::PP ();

my $WORDS = '/usr/share/dict/words';
my $VOCAB = dirname(__FILE__) . '/vocab.txt';

# Credentials with a recognized format. A match blocks the whole line.
my @BLOCK = (
    qr/\bsk-ant-[\w-]{8,}/,                         # Anthropic
    qr/\bsk-[\w-]{20,}/,                            # OpenAI and similar
    qr/\bgh[pousr]_\w{20,}/,                        # GitHub
    qr/\bgithub_pat_\w{20,}/,                       # GitHub fine-grained
    qr/\b(?:AKIA|ASIA)[A-Z0-9]{16}\b/,              # AWS key id
    qr/\b[srw]h?[ks]?(?:ec)?_(?:live|test)_\w{10,}/, # Stripe
    qr/\bwhsec_\w{16,}/,                            # Stripe webhook
    qr/\bxox[a-z]-[\w-]{10,}/,                      # Slack
    qr/\bxapp-[\w-]{10,}/,                          # Slack app
    qr/\bAIza[\w-]{30,}/,                           # Google API
    qr/\bya29\.[\w-]{20,}/,                         # Google OAuth
    qr/\bnpm_\w{30,}/,                              # npm
    qr/\bpypi-[\w-]{20,}/,                          # PyPI
    qr/\bgl[a-z]{2,5}-[\w-]{16,}/,                  # GitLab
    qr/\bhf_\w{25,}/,                               # Hugging Face
    qr/\bSG\.[\w-]{16,}\.[\w-]{16,}/,               # SendGrid
    qr/\bdo[opr]_v1_[0-9a-f]{20,}/,                 # DigitalOcean
    qr/\bkey-[0-9a-f]{32}\b/,                       # Mailgun
    qr/\b[0-9a-f]{32}-us\d{1,2}\b/,                 # Mailchimp
    qr/\bpat[\w]{14}\.[0-9a-f]{20,}/,               # Airtable
    qr/\b\d{8,10}:AA[\w-]{30,}/,                    # Telegram bot
    qr{hooks\.slack\.com/services/\S+},             # Slack webhook
    qr{discord(?:app)?\.com/api/webhooks/\S+},      # Discord webhook
    qr/\bshp[a-z]{2}_[0-9a-fA-F]{20,}/,             # Shopify
    qr/\bdp\.(?:pt|st|ct)\.\S{20,}/,                # Doppler
    qr/\blin_(?:api|oauth)_\w{20,}/,                # Linear
    qr/\bntn_\w{20,}|\bsecret_\w{30,}/,             # Notion
    qr/\bsq0[a-z]{3}-[\w-]{20,}/,                   # Square
    qr/\bdapi[0-9a-f]{30,}/,                        # Databricks
    qr/\bATATT[\w=-]{20,}/,                         # Atlassian
    qr/\bhv[sb]\.[\w-]{20,}/,                       # HashiCorp Vault
    qr/\bsbp_\w{20,}/,                              # Supabase
    qr/\bEAA[A-Za-z0-9]{30,}/,                      # Facebook
    qr/\beyJ[\w-]{8,}\.[\w-]{8,}\.[\w-]*/,          # JSON web token
    qr/-----BEGIN [A-Z ]*PRIVATE KEY/,              # private key
    qr/\bAGE-SECRET-KEY-\w+/,                       # age
    qr{AccountKey=[\w+/=]{20,}},                    # Azure storage
    qr{://[^/\s:\@\$]*:[^/\s\@\$<\{]+\@},           # user:password in a URL
);

# File extensions that stay readable while the name in front is hidden.
my $EXT = qr/(?:js|ts|tsx|jsx|mjs|json|ya?ml|toml|csv|tsv|xml|html?|css|scss|py|rb|rs|go|swift|java|kt|c|h|cpp|sh|zsh|md|txt|log|conf|cfg|ini|env|lock|sql|db|sqlite|png|jpe?g|heic|gif|svg|webp|pdf|docx?|xlsx?|pptx?|mp3|mp4|mov|wav|m4a|zip|tar|gz|tgz|bz2|xz|7z|dmg|pkg|iso|app|pem|key|pub|crt|gpg|enc|plist|ipynb|woff2?|ttf|bak|tmp|DS_Store)/;

# Words that announce a secret, such as "password" or "api key".
my $LABEL = qr/(?:pass(?:word|wd|phrase|code)?s?|pas+w?o?r?d|pwd?|pw|phrase|secret|token|creds?|credentials?|pin|api[-_ ]?key|apikey|appid|access[-_ ]?key|[\w-]*[_-](?:key|token|secret|pass(?:word)?|pw|auth)|requirepass|masterauth|identified by|otp|seed)/i;

# Words that end the run of hidden words after a label.
my %STOP = map { $_ => 1 } qw(
    for of in on to from with and or but so then than that which who what where
    when why how is are was be it its my your our the a an this these i you we me
    us at by as into onto out up down off over under not no if set get show list
    find make create add remove delete change update rotate reset copy store save
    file files prompt manager user variable variables env expires expire expired
    expiration length long characters character strong random new old field fields
    column policy hash hashes login via please using use now inside contain
    contains containing
);

# Common commands and subcommands. A word one edit away is a typo the model
# needs to see, not a secret.
my @COMMANDS = grep { length > 2 } qw(
    git status commit checkout branch merge rebase stash push pull fetch clone
    switch restore reset install uninstall upgrade update docker compose kubectl
    brew npm yarn pnpm python python3 pip pip3 node grep find chmod chown mkdir
    touch tail head curl wget ssh rsync tar unzip cargo make sudo export source
    clear exit history which open cat less sed awk xargs sort build start stop
    restart logs images describe apply config remote cherry-pick
);

# Everyday technical words missing from the word lists.
my $EXTRA = q(
    repo repos localhost readme dotfiles config configs env args async auth todo
    url urls json yaml yml toml csv tsv xml html css js ts tsx jsx py rb rs swift
    md txt log logs png jpg jpeg heic gif svg webp pdf mp3 mp4 mov zip tar gz tgz
    bz2 xz dmg pkg app src dist lib bin tmp node_modules venv pid pids cpu gpu ram
    ssd wifi dns ip ipv4 ipv6 tcp udp http https ssl tls ssh sftp vpn lan gb mb kb
    gib mib ms utf utf8 ascii utc changelog monorepo favicon staging dev prod
    webpack vite eslint jest pytest vscode xcode homebrew macos mac osx ios iphone
    icloud airdrop github gitlab bitbucket postgres postgresql mysql sqlite redis
    mongo mongodb nginx apache aws gcp azure s3 ec2 lambda k8s kubernetes kubectl
    docker dockerfile makefile gitignore subfolder subfolders subdirectory
    subdirectories filename filenames timestamp timestamps symlink symlinks
    uncommitted untracked unstaged unstage unpushed upstream rebase cherry-pick
    codebase backend frontend username hostname localhost webserver screenshot
    screenshots clipboard regex dedupe dupes diff diffs commits committed merged
    whats what's i'm i've don't doesn't isn't aren't didn't it's that's there's
    let's can't won't who's where's how's gimme wanna gonna pls plz thx
);

my %vocab;

# Load the words that are safe to send: English, technical words, and the names
# of installed commands. Dies if a list is missing.
sub load_vocab {
    return if %vocab;
    for my $path ($WORDS, $VOCAB) {
        open my $fh, '<', $path or die "cannot read $path: $!\n";
        my $words = do { local $/; <$fh> } // '';
        close $fh;
        die "no words in $path\n" if $words !~ /\w/;
        @vocab{ split /\n/, lc $words } = ();    # in bulk, since one at a time is slow
    }
    for my $dir (split(/:/, $ENV{PATH} // ''), qw(/usr/bin /bin /usr/sbin /sbin /opt/homebrew/bin)) {
        opendir my $dh, $dir or next;
        @vocab{ map { lc } grep { !/\A\.\.?\z/ } readdir $dh } = ();
        closedir $dh;
    }
    @vocab{ split ' ', $EXTRA } = ();
    return;
}

# True if a word, or the word without a common ending, is in the vocabulary.
sub is_known {
    my ($word) = @_;
    load_vocab();
    $word = lc $word;
    $word =~ s/\A'+|'+\z//g;
    return 1 if exists $vocab{$word};
    for my $end (qw('s s es ed d ing er ly)) {
        next unless $word =~ /\A(.*)\Q$end\E\z/s;
        my $base = $1;
        return 1 if exists $vocab{$base} || exists $vocab{ $base . 'e' };
        return 1 if length $base > 3 && $base =~ /(.)\1\z/s && exists $vocab{ substr $base, 0, -1 };
        return 1 if $base =~ /\A(.*)i\z/s && exists $vocab{ $1 . 'y' };
    }
    return 0;
}

# True if $x is at most one edit, or one swapped pair of letters, away from $y.
sub is_near {
    my ($x, $y) = @_;
    return 1 if $x eq $y;
    my ($m, $n) = (length $x, length $y);
    return 0 if abs($m - $n) > 1;
    if ($m == $n) {
        my @diff = grep { substr($x, $_, 1) ne substr($y, $_, 1) } 0 .. $m - 1;
        return 1 if @diff == 1;
        return @diff == 2
            && substr($x, $diff[0], 1) eq substr($y, $diff[1], 1)
            && substr($x, $diff[1], 1) eq substr($y, $diff[0], 1);
    }
    ($x, $y) = ($y, $x) if $m > $n;
    for my $i (0 .. length($y) - 1) {
        return 1 if substr($y, 0, $i) . substr($y, $i + 1) eq $x;
    }
    return 0;
}

# True if a word looks like a mistyped command name.
sub is_typo {
    my ($word) = @_;
    return 0 unless $word =~ /\A[a-z]{2,12}3?\z/;
    return scalar grep { is_near($word, $_) } @COMMANDS;
}

# Quoted text. Keeps URLs, variable references, and HTTP headers for the later
# steps, which hide only part of them.
sub quoted_spans {
    my ($line) = @_;
    my @spans;
    while ($line =~ /(?<!\w)'([^']+)'|"([^"]+)"/g) {
        my $group = defined $1 ? 1 : 2;
        my ($from, $to) = ($-[$group], $+[$group]);
        my $text  = substr $line, $from, $to - $from;
        my @words = split ' ', $text;
        next if $text =~ m{\A\s*(?:https?://|\$)};
        next if @words > 1 && $text =~ /\A[\w-]+:\s/;
        push @spans, [$from, $to];
    }
    return @spans;
}

# Up to eight words after a label such as "password is".
sub labeled_spans {
    my ($line) = @_;
    my @spans;
    while ($line =~ /\b$LABEL\b['"]?(?:\s*(?:=|:)\s*|\s+(?:(?:is|was|to|=|:|as|its|it's|now|called|should\ be)\s+)*|['"]\s*)/gi) {
        my $at = $+[0];
        for (1 .. 8) {
            my $rest = substr $line, $at;
            last unless $rest =~ /\A['"]?([^\s'",]+)['"]?/;
            my ($word, $from, $to, $end) = ($1, $-[1], $+[1], $+[0]);
            last if $word =~ m{\A[\$<\{~/-]} || $STOP{ lc $word };
            push @spans, [$at + $from, $at + $to];
            $at += $end;
            last if substr($line, $at, 1) eq ',';
            $at++ while $at < length $line && substr($line, $at, 1) eq ' ';
        }
    }
    return @spans;
}

# Values in positions where commands take a password: -u user:X, -pX, -U user%X,
# and name:X or name/X when X mixes letters and digits.
sub positional_spans {
    my ($line) = @_;
    my @spans;
    while ($line =~ m{(?:^|\s)-u\s+[^\s:]+:([^\s\$]+)|(?:^|\s)-p\s?(?!\d{1,5}\b)([^\s\$<-][^\s]*)|(?:^|\s)-[UK]\s*\S*?%(\S+)|\b[\w.-]+\s?[:/]\s?(?=\S*[A-Za-z])(?=\S*\d)([^\s/:,.]{6,})(?=[\s,]|\z)}g) {
        for my $group (1 .. 4) {
            push @spans, [$-[$group], $+[$group]] if defined $-[$group];
        }
    }
    return @spans;
}

# Numbers, sizes, versions, dates, and bare symbols, which are safe to send.
# Six or more digits in a row could be a code, so those are not.
sub is_plain_number {
    my ($piece) = @_;
    return 0 if $piece =~ /\A\d{6,}\z/;
    return $piece =~ /\A(?:v?\d+(?:\.\d+)*(?:st|nd|rd|th|[kmgt]i?b?|px|s|m|h|d|ms|min|am|pm|x)?%?|\d+x\d+|\d{4}-\d\d(?:-\d\d)?|[*.~^\$<>&#+\\%-]+|[a-z]\d)\z/i;
}

# True if a name looks random, mixes letters with digits or symbols, or contains
# a word that is not in the vocabulary.
sub is_unusual {
    my ($name) = @_;
    return 0 if is_known($name) || is_typo($name);
    return 1 if length $name >= 28;
    return 1 if $name =~ /[A-Za-z][-_]?\d|\d[-_]?[A-Za-z]/;
    return 1 if $name =~ /[!\@#\$%^&*+=]/ && $name =~ /[A-Za-z]/ && $name !~ /\A[*.]/;
    for my $word ($name =~ /[A-Za-z']+|\d+|[^A-Za-z'\d]+/g) {
        return 1 if length $word > 2 && $word =~ /\A[^\W\d_]/ && !is_known($word);
    }
    return 0;
}

# Every other word, split at path and key=value separators.
sub word_spans {
    my ($line) = @_;
    my @spans;
    while ($line =~ /[^\s'"]+/g) {
        my $from = $-[0];
        my $word = substr $line, $from, $+[0] - $from;
        my $is_first = $from == 0;
        next if $word =~ /\A-{1,2}[A-Za-z][\w-]*\z/;
        next if $word =~ m{(?:^|[=:/"\@])\$[\{\(]?[A-Za-z_]|^<\w[\w -]*>};

        $word =~ s/\A([,;.?!()\[\]\{\}]*)//;
        $from += length $1;
        $word =~ s/[,;.?!()\[\]\{\}]+\z//;
        next if $word eq '';

        if ($word =~ m{\Ahttps?://[^/?#\s]*}) {    # keep the scheme, host, and extension
            my $host = $+[0];
            my $rest = substr $word, $host;
            next if length $rest <= 1;
            my $ext = $rest =~ /(\.$EXT)\z/ ? length $1 : 0;
            push @spans, [$from + $host + 1, $from + length($word) - $ext];
            next;
        }
        if ($word =~ m{\A[A-Za-z0-9+/]{20,}={0,2}\z} && $word =~ /\d/ && $word =~ /[A-Z]/ && $word =~ /[a-z]/) {
            push @spans, [$from, $from + length $word];    # base64
            next;
        }
        next if $is_first && $word =~ /\A[a-z]{1,10}\z/ && $line =~ / /;    # command position

        while ($word =~ m{[^/=:\@,|]+}g) {
            my $at    = $from + $-[0];
            my $piece = substr $word, $-[0], $+[0] - $-[0];
            next if is_plain_number($piece);
            my $name = $piece =~ /\A(.*?)(?:\.$EXT)+\z/s ? $1 : $piece;
            next if $name eq '' || ($name eq '*' && $name ne $piece);
            push @spans, [$at, $at + length $name] if is_unusual($name);
        }
    }
    return @spans;
}

# True if the text holds a credential in a recognized format. lib/context.pl
# also uses this, to keep such a line of a file away from the model.
sub holds_credential {
    my ($text) = @_;
    for my $pattern (@BLOCK) {
        return 1 if $text =~ $pattern;
    }
    return 0;
}

# Return the masked line and a map from placeholder to real value. The masked
# line is undef when the line must not be sent.
sub mask {
    my ($line) = @_;
    return (undef, {}) if holds_credential($line);

    my @merged;
    my @spans = grep { $_->[1] > $_->[0] }
        quoted_spans($line), labeled_spans($line), positional_spans($line), word_spans($line);
    for my $span (sort { $a->[0] <=> $b->[0] || $a->[1] <=> $b->[1] } @spans) {
        if (@merged && $span->[0] <= $merged[-1][1]) {
            $merged[-1][1] = $span->[1] if $span->[1] > $merged[-1][1];
        }
        else {
            push @merged, [@$span];
        }
    }

    my ($text, $at, %placeholder, %value) = ('', 0);
    for my $span (@merged) {
        my ($from, $to) = @$span;
        my $hidden = substr $line, $from, $to - $from;
        if (!exists $placeholder{$hidden}) {
            my $name = 'VALUE_' . (1 + keys %placeholder);
            $placeholder{$hidden} = $name;
            $value{$name} = $hidden;
        }
        $text .= substr($line, $at, $from - $at) . $placeholder{$hidden};
        $at = $to;
    }
    return ($text . substr($line, $at), \%value);
}

my $json = JSON::PP->new->utf8->canonical;

# Mask one line and encode the result.
sub result {
    my ($text, $values) = mask($_[0]);
    return $json->encode({
        blocked => defined $text ? JSON::PP::false : JSON::PP::true,
        text    => $text,
        values  => $values,
    });
}

# Run as a script. lib/suggest.pl loads this file for mask() instead.
sub run_mask {
    binmode STDIN;
    if (@ARGV && $ARGV[0] eq '--batch') {
        while (my $row = <STDIN>) {
            print result($json->decode($row)->{text}), "\n";
        }
    }
    else {
        my $input = do { local $/; <STDIN> } // '';
        my $line = decode('UTF-8', $input, FB_CROAK);
        chomp $line;
        print result($line), "\n";
    }
    return;
}

run_mask() unless caller;

1;
