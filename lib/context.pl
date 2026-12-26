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
# For project facts, only ever pass on names, never the contents of a file. A
# project from someone else could hold text that is meant to mislead the model.
# clean_names() drops anything that does not look like a plain name.
#
# folder_context(), at the end of this file, is a second and separate kind of
# context: the names in the current folder, a few git names, and the first line
# of files that the request names. It has its own rules, written above it.

use strict;
use warnings;
use Cwd qw(getcwd);
use Encode ();
use Fcntl qw(O_RDONLY O_NOFOLLOW O_NONBLOCK);
use File::Basename ();
use JSON::PP ();
use POSIX ();
use Time::HiRes ();

# holds_credential() and labeled_spans() live in lib/mask.pl. lib/suggest.pl has loaded it already.
# The tests load this file alone, so load it here if it is missing.
require(File::Basename::dirname(__FILE__) . '/mask.pl') unless defined &holds_credential;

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

# ---- The current folder ---------------------------------------------------------
#
# folder_context() returns a block like this for a model on a local server:
#
#   About the current folder:
#   Files in the current folder: a.txt, notes/, sales.csv
#   Git: branch main; branches dev, main; remotes backup, origin
#   First line of sales.csv: date,region,amount
#
# A model was trained on exactly this text, so every rule below has to stay the
# same as in the code that wrote the training data: the wording, the order, the
# limits, and what is left out. tests/context/folder_test.py holds a copy of that
# code and compares the two. Change both or neither.
#
# A few things here are not in the training code. Each one only leaves something
# out, or only changes text that the training data never held:
#
#   - The first line of a file is not passed on if the file looks like it holds
#     secrets. See looks_secret() and line_holds_secret().
#   - plain() also replaces a few characters that can break or reorder a line.
#   - The list of names stops early at $MAX_LISTING_CHARS characters.
#   - The Git line is left out if the folder may be a repository and git is not
#     installed where git_program() looks.
#   - If the folder cannot be read within $FOLDER_SECONDS, there is no block.
#
# Everything else in the block is passed on as it is. File names, branch names
# and first lines cannot be masked, because the model has to copy them into the
# command. So the block must only ever go to a model that runs on this computer.

# At most this many names are listed. The rest are left out without a note.
my $MAX_LISTING = 60;
# The list of names also stops before it grows past this many characters. In
# training the longest list was a few hundred characters, so this changes
# nothing the model has seen. It keeps 60 very long names, which someone else
# may have chosen, from crowding out the instructions.
my $MAX_LISTING_CHARS = 2000;
# At most this many branch names, and this many remote names.
my $MAX_GIT_NAMES = 20;
# A file of this size or more is never read.
my $MAX_TEXT_BYTES = 1024 * 1024;
# A first line is cut to this many characters.
my $FIRST_LINE_CHARS = 200;
# How much of a file is read to find its first line and to tell text from binary.
my $SNIFF_BYTES = 8192;
# Stop reading names from a folder after this many. Reading 20,000 names takes
# about 30 milliseconds. A folder with more than that would slow down every
# request, and 60 names out of so many tell the model little anyway.
my $MAX_FOLDER_ENTRIES = 20_000;
# How long all of this may take, git included. It runs before every request to a
# local server, so a slow disk or a huge repository must not hold the answer up.
my $FOLDER_SECONDS = 1;

# What a "word character" is in the training code, which is Python: a letter or
# a number in any language, or the underscore. Perl's \w also matches accents
# that stand alone, so it is spelled out here.
my $WORD = qr/[\p{L}\p{N}_]/;

# File and folder names that often hold secrets. The first line of such a file is
# never passed on, even to a local model, because it is likely to be the secret
# itself. The x flag allows the spaces and comments, and the i flag ignores case.
my $SECRET_NAME = qr{
    \A \.env                      # .env, .envrc, .env.local, .env-production
  | \A env \.                     # env.local
  | \. env \z                     # production.env
  | \A \.dev\.vars \z             # Cloudflare's local secrets
  | _history \z                   # .zsh_history, .psql_history: typed passwords end up here
  | \. tfvars (?: \.json )? \z    # Terraform variables
  | \. tfstate (?: \.backup )? \z # Terraform state, which holds every secret it manages
  | \. (?: pem | key | p12 | pfx | jks | keystore | kdbx | asc | gpg | age | ovpn ) \z
  | \A id_ [a-z0-9]+ \z           # SSH private keys such as id_ed25519. id_ed25519.pub is public.
  | \A \. (?: netrc | npmrc | pypirc | pgpass | htpasswd | ssh | aws | gnupg ) \z
  | kubeconfig | credential | secret | passw | token | private   # anywhere in the name
}xi;

# Characters that plain() replaces with "?", besides the ASCII control characters.
#   85, 2028, 2029       line breaks in Unicode, which could start a new line
#   61C, 200E, 200F      marks that switch the writing direction
#   202A-202E, 2066-2069 controls that can show text in a different order than
#                        it is stored, so a name reads as something it is not
my $MISLEADING = qr/[\x{85}\x{2028}\x{2029}\x{61c}\x{200e}\x{200f}\x{202a}-\x{202e}\x{2066}-\x{2069}]/;

# The process id of a git that is still running, so it can be stopped when the
# time is up or when this script is told to stop.
my $git_pid;

# Return the block for the model, or '' if the folder could not be read in time.
# $request is the line the user typed, as characters and not as bytes.
sub folder_context {
    my ($request) = @_;
    # The inner eval catches the alarm while the work runs. The outer one catches
    # an alarm that arrives just after the work is done and before it is turned off.
    my $block = eval {
        local $SIG{ALRM} = sub {
            # Stop git first. Leaving the read of its output closes the pipe, and
            # that close waits until git has ended.
            stop_folder_git();
            die "reading the folder took too long\n";
        };
        Time::HiRes::alarm($FOLDER_SECONDS);
        my $text = eval { folder_block($request) };
        Time::HiRes::alarm(0);
        $text;
    };
    stop_folder_git();
    return $block // '';
}

# Stop a git that folder_context() started and that is still running. Does
# nothing otherwise. lib/suggest.pl also calls this when it is told to stop, for
# example by Ctrl-C.
sub stop_folder_git {
    my $pid = $git_pid // return;
    $git_pid = undef;
    # git runs in a process group of its own, whose number is its process id. A
    # minus sign sends the signal to the whole group, so anything git started
    # stops too. The plain id is for the moment before the group exists.
    kill 'KILL', -$pid, $pid;
    waitpid $pid, 0;    # collect it, so no finished process is left behind
    return;
}

# Build the block. Dies if the folder cannot be read.
sub folder_block {
    my ($request) = @_;
    my $folder = getcwd() // die "there is no current folder\n";
    my @names = folder_names($folder);

    my @listed = listed_names($folder, \@names);
    my @lines = ('Files in the current folder: ' . (@listed ? join(', ', @listed) : 'none'));
    my $git = git_line($folder);
    push @lines, $git if defined $git;

    for my $name (named_files($request, $folder, \@names)) {
        my $line = first_line_of($folder, $name);
        # An empty first line is left out, like a file that is not text.
        push @lines, 'First line of ' . plain($name) . ': ' . plain($line) if defined $line && $line ne '';
    }
    return "\nAbout the current folder:\n" . join("\n", @lines);
}

# Every name in the folder, hidden ones included, sorted the way Python sorts
# them: by the number of each character. Names are returned as characters.
sub folder_names {
    my ($folder) = @_;
    opendir my $handle, $folder or die "cannot read the folder: $!\n";
    my @names;
    while (defined(my $name = readdir $handle)) {
        next if $name eq '.' || $name eq '..';
        push @names, Encode::decode('UTF-8', $name);
        last if @names >= $MAX_FOLDER_ENTRIES;
    }
    closedir $handle;
    return sort @names;
}

# The names to show: the first $MAX_LISTING, each made plain, with a slash after
# a folder. Only these few are looked at on disk. The list stops early if the
# next name would take it past $MAX_LISTING_CHARS.
sub listed_names {
    my ($folder, $names) = @_;
    my @listed;
    my $chars = 0;
    for my $name (@$names) {
        last if @listed >= $MAX_LISTING;
        my $shown = plain(is_folder("$folder/" . as_bytes($name)) ? "$name/" : $name);
        # Two more for the ", " in front of every name but the first.
        $chars += length($shown) + (@listed ? 2 : 0);
        last if $chars > $MAX_LISTING_CHARS;
        push @listed, $shown;
    }
    return @listed;
}

# True for a real folder. A link to a folder is listed without the slash,
# because it is a link and not a folder. lstat looks at the link itself.
sub is_folder {
    my ($path) = @_;
    return lstat($path) && -d _;
}

# A name as the bytes the disk knows it by.
sub as_bytes {
    my ($name) = @_;
    return Encode::encode('UTF-8', $name);
}

# Replace characters that could add a line to the instructions, or show a name
# as something it is not, with "?". File names and first lines come from whoever
# made the files, which may not be the user.
sub plain {
    my ($text) = @_;
    $text =~ s/[\x00-\x1f\x7f]|$MISLEADING/?/g;
    return $text;
}

# The files whose first line the model gets: names in the folder that the request
# spells out exactly, then paths in the request such as "data/sales.csv".
sub named_files {
    my ($request, $folder, $names) = @_;
    my @wanted = grep { named_in_request($_, $request) } @$names;
    my $top = Cwd::realpath($folder) // return @wanted;
    for my $path (paths_in_request($request)) {
        next if grep { $_ eq $path } @wanted;
        my $file = "$folder/" . as_bytes($path);
        next unless lstat $file;
        # The file has to sit inside the current folder once links are followed.
        my $real = eval { Cwd::realpath($file) } // next;
        push @wanted, $path if index($real, "$top/") == 0;
    }
    return @wanted;
}

# True when the exact file name stands as a word of its own in the request.
#
# The name must not be glued to more name characters on either side, so
# "app.log" is not found inside "app.log.1" or "myapp.log", and "notes" is not
# found inside "notes.txt". A full stop at the end of a sentence is fine.
sub named_in_request {
    my ($name, $request) = @_;
    # A plain search first. It gives the same answer for nearly every name and is
    # much faster than a pattern for each of thousands of names.
    return 0 if index($request, $name) < 0;
    # (?<! ... )        nothing before it that could be an earlier part of a name or path
    # \Q...\E           the name itself, with no character in it read as a pattern
    # (?! $WORD | - )   no word character or hyphen right after it
    # (?! \. $WORD )    no ".ext" right after it
    # (?! / )           not a folder part of a longer path
    return $request =~ m{ (?<! $WORD | [./-] ) \Q$name\E (?! $WORD | - ) (?! \. $WORD ) (?! / ) }x ? 1 : 0;
}

# Words of the request that hold a slash, such as "keys/readme.txt", without
# quotes or end punctuation. Paths that start at / or ~, or that go up with "..",
# point outside the folder and are left out.
sub paths_in_request {
    my ($request) = @_;
    my @found;
    # Python splits at these four old separator characters too, and Perl's \s
    # does not know them.
    for my $word (grep { $_ ne '' } split /[\s\x1c-\x1f]+/u, $request) {
        $word =~ s/\A["'`()\[\]]+//;
        $word =~ s/["'`()\[\]]+\z//;
        $word =~ s/[.,;:!?]+\z//;
        next unless $word =~ m{/} && $word !~ m{\A[/~-]};
        # The limit of -1 keeps empty parts, as Python's split does.
        next if grep { $_ eq '..' } split m{/}, $word, -1;
        # "./a/b" means "a/b". The training code removes every leading dot and
        # slash here, so "./.cache/x" becomes "cache/x". Keep it the same.
        $word =~ s{\A[./]+}{} if $word =~ m{\A\./};
        push @found, $word;
    }
    return @found;
}

# True if a file is likely to hold secrets, going by names alone. $name is the
# path as the request spells it and $path is the same file from the root.
#
# The name in the request is not enough. "s/config.yml" can be a link into a
# folder called secrets, and "config" is an everyday name until the current
# folder is ~/.ssh. So every part of the real path is checked as well, with
# links followed, which includes the parts of the current folder's own path.
sub looks_secret {
    my ($name, $path) = @_;
    my $real = eval { Cwd::realpath($path) } // return 1;    # when in doubt, it is secret
    # On a Mac, /tmp, /var and /etc are links into the system folder /private.
    # That "private" says nothing about the files, so it is not counted.
    $real =~ s{\A/private/(?=(?:tmp|var|etc)/)}{/};
    return scalar grep { $_ =~ $SECRET_NAME } split(m{/}, $name), split(m{/}, Encode::decode('UTF-8', $real));
}

# True if a line of a file seems to hold a secret: a credential in a format that
# lib/mask.pl recognizes, or a value after a label such as "password=" or
# "API_KEY:". labeled_spans() returns where such values are.
sub line_holds_secret {
    my ($line) = @_;
    return 1 if holds_credential($line);
    my @labeled = labeled_spans($line);
    return scalar @labeled;
}

# The first line of a small text file, cut to $FIRST_LINE_CHARS characters.
# Returns nothing for anything else.
#
# Only a plain file under 1 MB counts, never a link. A file counts as text when
# the part that is read holds no NUL byte and is valid UTF-8. No more than
# $SNIFF_BYTES bytes of it are ever read.
sub first_line_of {
    my ($folder, $name) = @_;
    my $path = "$folder/" . as_bytes($name);
    return if looks_secret($name, $path);
    my $chunk = start_of_plain_file($path) // return;
    return if index($chunk, "\0") >= 0;

    # The read may have stopped in the middle of a character. Drop up to three
    # bytes from the end to find a place where the text is whole.
    my $text;
    for my $cut (0 .. 3) {
        my $part = substr $chunk, 0, length($chunk) - $cut;
        $text = eval { Encode::decode('UTF-8', $part, Encode::FB_CROAK) };
        last if defined $text;
    }
    return unless defined $text;

    # Everything before the first line break. Python counts all of these as one:
    # newline, carriage return, vertical tab, form feed, the separators 1C to 1E,
    # next line (85), and the Unicode line and paragraph separators.
    my ($line) = $text =~ /\A([^\n\r\x0b\x0c\x1c\x1d\x1e\x85\x{2028}\x{2029}]*)/;
    # Look for a secret in the whole line before it is cut. A cut could leave too
    # little of a credential to recognize, and still enough to give it away.
    return if line_holds_secret($line);
    return substr $line, 0, $FIRST_LINE_CHARS;
}

# The first $SNIFF_BYTES bytes of a plain file under 1 MB. Returns nothing for a
# link, a folder, a pipe, a bigger file, or a file that cannot be read.
sub start_of_plain_file {
    my ($path) = @_;
    # The file is opened first and then examined through the open handle. If it
    # were examined by name and opened afterwards, it could be swapped for a link
    # in between. O_NOFOLLOW refuses to open a link. O_NONBLOCK keeps the open
    # from waiting for ever on a named pipe that nobody writes to.
    sysopen my $handle, $path, O_RDONLY | O_NOFOLLOW | O_NONBLOCK or return;
    my @info = stat $handle;
    return unless @info && -f _ && $info[7] < $MAX_TEXT_BYTES;
    my $chunk = '';
    # sysread may return less than it was asked for, so read until there is
    # enough or the file ends. The fourth argument appends to what is there.
    while (length $chunk < $SNIFF_BYTES) {
        my $read = sysread $handle, $chunk, $SNIFF_BYTES - length $chunk, length $chunk;
        return unless defined $read;
        last if $read == 0;
    }
    close $handle;
    return $chunk;
}

# ---- Asking git about the folder ------------------------------------------------

# The line about git, such as "Git: branch main; no remotes". Returns nothing if
# the folder may be a repository and there is no git to ask. The block then has
# no Git line, because "not a repository" could be false.
#
# This starts git, unlike git_facts() above. The answers have to be the ones git
# gives, with worktrees, packed refs and included config files all handled, and
# reading git's files by hand would get some of those wrong. Starting git four
# times takes 20 to 40 milliseconds. Outside a repository it is not started at all.
sub git_line {
    my ($folder) = @_;
    return 'Git: not a repository' unless may_be_in_repository($folder);
    my $git = git_program() // return;

    my ($status, $text) = ask_git($git, 'rev-parse', '--is-inside-work-tree');
    $text =~ s/\A\s+|\s+\z//g;
    return 'Git: not a repository' unless $status == 0 && $text eq 'true';

    # symbolic-ref also answers on a branch that has no commit yet.
    ($status, $text) = ask_git($git, 'symbolic-ref', '--short', '-q', 'HEAD');
    $text =~ s/\A\s+|\s+\z//g;
    my @parts = ($status == 0 && $text ne '' ? 'branch ' . plain($text) : 'no branch checked out');

    my (undef, $branches) = ask_git($git, 'for-each-ref', '--format=%(refname:short)', 'refs/heads');
    my @branches = first_git_names($branches);
    push @parts, 'branches ' . join(', ', @branches) if @branches;

    my (undef, $remotes) = ask_git($git, 'remote');
    my @remotes = first_git_names($remotes);
    push @parts, @remotes ? 'remotes ' . join(', ', @remotes) : 'no remotes';
    return 'Git: ' . join('; ', @parts);
}

# The first $MAX_GIT_NAMES lines of git's output that are not empty, made plain.
sub first_git_names {
    my ($text) = @_;
    my @names = grep { $_ ne '' } split /\n/, $text;
    splice @names, $MAX_GIT_NAMES if @names > $MAX_GIT_NAMES;
    return map { plain($_) } @names;
}

# False when git would find no repository, so that it need not be started. git
# looks for ".git" in the folder and in each one above it. The two variables can
# point it at a repository somewhere else, so with them it has to be asked.
sub may_be_in_repository {
    my ($folder) = @_;
    return 1 if defined $ENV{GIT_DIR} || defined $ENV{GIT_WORK_TREE};
    while (1) {
        return 1 if -e "$folder/.git";
        last if $folder eq '' || $folder eq '/';
        $folder =~ s{/[^/]*\z}{};
    }
    return 0;
}

# Where the real git is, or nothing if it is not installed.
#
# /usr/bin/git is left out on purpose. On a Mac without Apple's developer tools
# it is a stand-in that opens a window asking to install them, and it is slower
# to start even when they are there. /var/db/xcode_select_link points at the
# developer tools that are in use.
#
# MEANT_GIT names the only program to try. The tests use it to stand in a git
# that is slow or missing, as MEANT_FM does for fm.
sub git_program {
    if (defined $ENV{MEANT_GIT}) {
        return -x $ENV{MEANT_GIT} ? $ENV{MEANT_GIT} : undef;
    }
    my $selected = readlink '/var/db/xcode_select_link';
    for my $path (
        (defined $selected ? "$selected/usr/bin/git" : ()),
        '/Library/Developer/CommandLineTools/usr/bin/git',
        '/Applications/Xcode.app/Contents/Developer/usr/bin/git',
        '/opt/homebrew/bin/git',
        '/usr/local/bin/git',
    ) {
        return $path if -x $path;
    }
    return;
}

# Run one read-only git query in the current folder. Returns (exit status, output
# as characters).
#
# GIT_OPTIONAL_LOCKS=0 keeps git from refreshing its index while it reads, and
# core.fsmonitor=false keeps a repository from someone else from starting a
# program of its choice. The arguments go to git as a list, so no shell reads them.
sub ask_git {
    my ($git, @arguments) = @_;
    # This form of open starts a child process whose output is read from $out.
    # In the child, open returns 0.
    my $pid = open my $out, '-|';
    die "cannot start git: $!\n" unless defined $pid;
    if ($pid == 0) {
        # A process group of its own, so that stop_folder_git() can stop git
        # together with anything git starts.
        POSIX::setpgid(0, 0);
        open STDIN,  '<', '/dev/null';
        open STDERR, '>', '/dev/null';
        $ENV{GIT_OPTIONAL_LOCKS} = '0';
        # _exit leaves at once if git cannot be started, without running any of
        # this script's own clean-up in the child.
        exec {$git} $git, '-c', 'core.fsmonitor=false', @arguments or POSIX::_exit(127);
    }
    $git_pid = $pid;
    # The same call as in the child. Whichever of the two runs first makes the
    # group, so it exists before this process could want to stop it.
    POSIX::setpgid($pid, $pid);
    my $output = do { local $/; <$out> } // '';
    close $out;    # waits for git and sets $?
    my $status = $? >> 8;
    $git_pid = undef;
    # Bytes that are not valid UTF-8 become the replacement character.
    return ($status, Encode::decode('UTF-8', $output));
}

1;
