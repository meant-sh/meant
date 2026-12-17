# Facts about the current project that help the model pick the right command,
# such as "This project uses pnpm".
#
# Each detector below looks for one kind of project. To support another, add an
# entry to @DETECTORS:
#
#   files   names to look for, in the current folder or one above it
#   words   a pattern for requests that the facts could help with. The facts are
#           also used if the request mentions one of their names.
#   facts   a function that gets the folder and the file found, and returns a list
#           of { fact, names, search, command }, where only fact is required
#
#     fact    one short sentence
#     names   a list to put after it, such as script names
#     search  extra words for finding cookbook examples, such as "pnpm"
#     command a pattern that finds one of the names in a command, such as
#             "make NAME". A command with any other name there is wrong.
#
# Only ever pass on names, never the contents of a file. A project from someone
# else could hold text that is meant to mislead the model. clean_names() drops
# anything that does not look like a plain name.

use strict;
use warnings;
use Cwd qw(getcwd);
use JSON::PP ();

my $MAX_NAMES = 25;
my $MAX_BYTES = 200_000;

# Requests about running or building a project, or about its packages. These are
# strict on purpose. Facts that don't belong to a request mislead the model: with
# looser patterns it answered "push this branch" with "pnpm push".
my $THING   = qr/(?:it|this|that|everything|all|app|application|project|server|site|website|code|program|script|suite|specs?|tests?|stuff|dev|prod|production|release|binary|service|coverage)/i;
my $RUNNING = qr/\b(?:run|start|launch|serve|build|compile|test|lint|format|typecheck|type.?check|deploy|watch|preview|fire up|boot)\w*\b(?:\W+\w+){0,4}?\W+$THING\b|\b(?:dev server|unit tests?|type errors?|lint errors?|linter|formatter|test suite|hot reload)\b|\A\W*(?:run|start|build|compile|test|lint|format|typecheck|deploy)\W*\z|\b(?:optimi[sz]ed|release|production|debug) (?:build|version|binary)\b/i;
my $PACKAGES = qr/\b(?:dependenc\w*|deps?|packages?|librar\w+|lockfile|node_modules|requirements)\b|\A\W*(?:please |can you |now )?(?:install|add|remove|uninstall|upgrade|update|bump)\W+(?:the |a )?[\w\@\/.-]+(?:\W+(?:with|to|as|from)\b.*)?\W*\z|\binstall\b.*\b(?:everything|all|needs?)\b/i;

# Requests that name a file or another tool are about that, not the project.
my $SOMETHING_ELSE = qr/\b(?:git|branch(?:es)?|commits?|committed|rebase|merged?|stash|origin|remote|tag|cherry|finder|mac|macos|port|brew|homebrew|symlink|folder|folders|directory|clipboard|zip|tar|ssh|csv|column|lines?|virtual ?env|globally)\b|\.(?:sh|py|zip|log|txt|csv|png|jpe?g)\b/i;

my @DETECTORS = (
    {
        files => ['package.json'],
        words => qr/$RUNNING|$PACKAGES|\b(?:npm|pnpm|yarn|bun|workspace)\b/i,
        facts => \&node_facts,
    },
    {
        files => ['pyproject.toml', 'requirements.txt', 'Pipfile', 'setup.py'],
        words => qr/$RUNNING|$PACKAGES|\b(?:python prompt|pip|virtual ?env\w*)\b/i,
        facts => \&python_facts,
    },
    {
        files => ['Cargo.toml'],
        words => qr/$RUNNING|$PACKAGES|\b(?:cargo|crates?|clippy)\b/i,
        facts => sub { return { fact => 'This is a Rust project. Use cargo.', search => 'cargo rust' } },
    },
    {
        files => ['go.mod'],
        words => qr/$RUNNING|$PACKAGES|\b(?:golang|race detector)\b/i,
        facts => sub { return { fact => 'This is a Go project. Use the go command.', search => 'go' } },
    },
    {
        files => ['Package.swift'],
        words => qr/$RUNNING|$PACKAGES|\bswift\b/i,
        facts => sub { return { fact => 'This is a Swift package. Use the swift command.', search => 'swift' } },
    },
    {
        files => ['Gemfile'],
        words => qr/$RUNNING|$PACKAGES|\b(?:gems?|bundle|rails|rake|migrations?)\b/i,
        facts => sub {
            my ($folder) = @_;
            return -e "$folder/bin/rails"
                ? { fact => 'This is a Rails project. Use bin/rails and bundle.', search => 'rails bundle' }
                : { fact => 'This is a Ruby project. Use bundle.', search => 'bundle' };
        },
    },
    {
        files => ['Makefile', 'makefile', 'GNUmakefile'],
        words => qr/$RUNNING|\bmake targets?\b/i,
        facts => sub {
            my ($folder, $file) = @_;
            my @targets = read_text("$folder/$file") =~ /^([A-Za-z][\w.-]*)[ \t]*:(?![=:])/mg;
            return { fact => 'There is a Makefile. Run "make" and one of these targets', names => \@targets, command => qr/(?:\A|[;&|] *)make ([A-Za-z][\w.-]*)(?![\w=.-])/ };
        },
    },
    {
        files => ['justfile', 'Justfile', '.justfile'],
        words => qr/$RUNNING|\brecipes?\b/i,
        facts => sub {
            my ($folder, $file) = @_;
            my @recipes = read_text("$folder/$file") =~ /^\@?([A-Za-z][\w-]*)[^:=\n]*:(?!=)/mg;
            return { fact => 'There is a justfile. Run "just" and one of these recipes', names => \@recipes, command => qr/(?:\A|[;&|] *)just ([A-Za-z][\w-]*)/ };
        },
    },
    {
        files => ['compose.yaml', 'compose.yml', 'docker-compose.yml', 'docker-compose.yaml'],
        words => qr/\b(?:docker|compose|containers?|services|stack)\b/i,
        facts => \&compose_facts,
    },
    {
        files => ['.git'],
        words => qr/\b(?:main|master|trunk|default) branch\b|\bmain\b|\bmaster\b|\bthe main one\b/i,
        about_git => 1,
        facts => \&git_facts,
    },
);

# Return (text for the model, extra words for the cookbook search, rules for
# check_project_names). All are empty if nothing about the project seems useful.
sub project_context {
    my ($line) = @_;
    my (@facts, @search, @rules);
    for my $detector (@DETECTORS) {
        my ($folder, $file) = find_up(@{ $detector->{files} }) or next;
        my @found = eval { $detector->{facts}->($folder, $file) };
        next unless $line =~ $detector->{words} || mentions_name($line, map { clean_names(@{ $_->{names} // [] }) } @found);
        next if !$detector->{about_git} && $line =~ $SOMETHING_ELSE;
        for my $found (@found) {
            my $text = $found->{fact};
            if ($found->{names}) {
                my @names = clean_names(@{ $found->{names} }) or next;
                $text .= ': ' . join(', ', @names) . '.';
                push @rules, { command => $found->{command}, names => \@names } if $found->{command};
            }
            push @facts,  $text;
            push @search, $found->{search} if $found->{search};
        }
    }
    return ('', '', []) unless @facts;
    return ("\nAbout the current project:\n" . join("\n", map { "- $_" } @facts), join(' ', @search), \@rules);
}

# Say which names in a command the project does not have, such as a script that
# the model made up. $rules comes from project_context().
sub check_project_names {
    my ($command, $rules) = @_;
    my @problems;
    for my $rule (@$rules) {
        my %known = map { $_ => 1 } @{ $rule->{names} };
        while ($command =~ /$rule->{command}/g) {
            my $name = $1;
            push @problems, "there is no \"$name\" here, only " . join(', ', @{ $rule->{names} }) unless $known{$name};
        }
    }
    return @problems;
}

# Names that are also everyday words. "find empty folders inside build" does not
# mean the build script.
my %COMMON_NAME = map { $_ => 1 } qw(
    all and app build check clean dev dist docs format help install lint main prod
    run serve start stop test tests unit update watch web
);

# True if a line shares a word with any of these names, so that "seed the
# database" finds a target called seed-db.
sub mentions_name {
    my ($line, @names) = @_;
    my %words = map { $_ => 1 } grep { length > 2 && !$COMMON_NAME{$_} } lc($line) =~ /[a-z0-9]+/g;
    for my $name (@names) {
        for my $part (lc($name) =~ /[a-z0-9]+/g) { return 1 if $words{$part} }
    }
    return 0;
}

# ---- Detectors that need more than a line -------------------------------------

sub node_facts {
    my ($folder) = @_;
    my $package = eval { JSON::PP->new->utf8->decode(read_text("$folder/package.json")) } // {};
    $package = {} unless ref $package eq 'HASH';

    my $manager = node_manager();
    my @facts = { fact => "The package manager here is $manager.", search => $manager };
    my $scripts = $package->{scripts};
    push @facts, { fact => "Run \"$manager run\" and one of these scripts", names => [sort keys %$scripts], command => qr/\b$manager run ([\w:.\/-]+)/ } if ref $scripts eq 'HASH';
    push @facts, { fact => 'It is a monorepo with several packages.' } if $package->{workspaces} || find_up('pnpm-workspace.yaml');
    return @facts;
}

# Which package manager a JavaScript project uses. In a monorepo, the answer is
# usually in the folder at the top, so look at each folder on the way up.
sub node_manager {
    my %lockfiles = (
        'pnpm-lock.yaml' => 'pnpm', 'pnpm-workspace.yaml' => 'pnpm', 'yarn.lock' => 'yarn',
        'bun.lock'       => 'bun',  'bun.lockb'           => 'bun',  'package-lock.json' => 'npm',
    );
    for my $folder (folders_up()) {
        return $1 if read_text("$folder/package.json") =~ /"packageManager"\s*:\s*"(npm|pnpm|yarn|bun)\@/;
        for my $name (sort keys %lockfiles) { return $lockfiles{$name} if -e "$folder/$name" }
    }
    return 'npm';
}

sub python_facts {
    my ($folder) = @_;
    my ($tool) = map { $_->[1] } grep { find_up($_->[0]) } (['uv.lock', 'uv'], ['poetry.lock', 'poetry'], ['Pipfile', 'pipenv']);
    return { fact => "This Python project uses $tool. Use $tool, not pip.", search => $tool } if $tool;
    my @facts = { fact => 'This is a Python project. Use python3 and pip.', search => 'python pip' };
    push @facts, { fact => 'Its packages are listed in requirements.txt.' } if -e "$folder/requirements.txt";
    push @facts, { fact => 'Its virtual environment is in .venv.' } if -d "$folder/.venv";
    return @facts;
}

sub compose_facts {
    my ($folder, $file) = @_;
    # Services are the names indented one step under "services:".
    my ($services) = read_text("$folder/$file") =~ /^services:[ \t]*\n((?:[ \t]+.*\n|\s*\n|#.*\n)*)/m;
    my ($indent) = ($services // '') =~ /^([ \t]+)\S/m;
    my @names = defined $indent ? $services =~ /^$indent([\w.-]+):/mg : ();
    return { fact => 'This project uses docker compose. These are its only services', names => \@names, command => qr/\bcompose (?:logs|restart|start|stop|exec|run|up|build|pull|kill|top|rm)(?: -{1,2}[a-z][\w-]*(?:[ =]\d+)?)* ([a-z][\w-]*)/, search => 'docker compose' };
}

# Reads git's own files, because starting git takes longer.
sub git_facts {
    my ($folder) = @_;
    my $git = "$folder/.git";
    return unless -d $git;    # worktrees and submodules keep this elsewhere
    my @facts;
    # The main branch, if it is not called main. The remote knows its name, and
    # without one, use the first usual name that exists.
    my ($main) = read_text("$git/refs/remotes/origin/HEAD") =~ m{refs/remotes/origin/(\S+)};
    my $packed = read_text("$git/packed-refs");
    ($main) = grep { -e "$git/refs/heads/$_" || $packed =~ m{ refs/heads/$_$}m } qw(main master trunk develop) unless $main;
    return if !$main || $main eq 'main';
    push @facts, { fact => 'The main branch here is not called main. Its name is', names => [$main] };
    return @facts;
}

# ---- Helpers ------------------------------------------------------------------

# The current folder and the ones above it. Stops at the top of a git repo and at
# the home folder, so nothing that belongs to another project is read.
sub folders_up {
    my $folder = getcwd() // return;
    my @folders;
    while ($folder ne '' && $folder ne '/') {
        push @folders, $folder;
        last if -e "$folder/.git" || $folder eq ($ENV{HOME} // '');
        $folder =~ s{/[^/]*\z}{};
    }
    return @folders;
}

# Look for any of these names in those folders. Returns (folder, name).
sub find_up {
    my @names = @_;
    for my $folder (folders_up()) {
        for my $name (@names) { return ($folder, $name) if -e "$folder/$name" }
    }
    return;
}

sub read_text {
    my ($path) = @_;
    return '' unless -f $path;
    open my $fh, '<', $path or return '';
    my $text = '';
    read $fh, $text, $MAX_BYTES;
    return $text;
}

# Keep only short, plain names, such as "test:unit" or "feature/login".
sub clean_names {
    my %seen;
    my @names = grep { m{\A[A-Za-z0-9_][\w.:/\@-]{0,49}\z}a && !$seen{$_}++ } @_;
    splice @names, $MAX_NAMES if @names > $MAX_NAMES;
    return @names;
}

1;
