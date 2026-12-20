#!/usr/bin/perl
# Store personal cookbook examples in a user-only JSON Lines file.
#
# As a library, this provides correction_file(), correction_examples(),
# save_correction(), ensure_correction_file(), and correction_is_sensitive(). As
# a script with --save or --sensitive, it reads two nonempty UTF-8 fields
# separated by one NUL on standard input. Standard input keeps personal values
# out of the process list. The --ensure mode prepares the file without reading
# standard input.

use strict;
use warnings;
use B ();
use Encode qw(decode FB_CROAK);
use Errno qw(ENOENT);
use Fcntl qw(:DEFAULT :flock :mode);
use File::Basename qw(dirname);
use File::Path qw(make_path);
use File::Temp qw(tempfile);
use JSON::PP ();

require(dirname(__FILE__) . '/mask.pl');

my $JSON = JSON::PP->new->utf8->canonical;
my $READ_WARNING = 'Some personal examples could not be read';

sub correction_file {
    return ($ENV{HOME} // '') . '/.local/share/meant/corrections.jsonl';
}

# JSON numbers and strings are both plain Perl scalars. POK distinguishes the
# string values JSON::PP decoded from numeric values, so {"request": 1} is not
# accepted as a personal example.
sub is_json_string {
    my ($value) = @_;
    return defined $value && !ref $value
        && (B::svref_2object(\$value)->FLAGS & B::SVf_POK());
}

# Return only the two public fields. Extra fields in a valid object are ignored.
sub correction_from_json {
    my ($bytes) = @_;
    my $row = eval { $JSON->decode($bytes) };
    return unless ref $row eq 'HASH';
    return unless exists $row->{request} && exists $row->{command};
    return unless is_json_string($row->{request}) && is_json_string($row->{command});
    return { request => $row->{request}, command => $row->{command} };
}

# Read raw bytes because each JSON row carries its own UTF-8 encoding. A bad row
# does not hide the valid rows when reading for retrieval.
sub read_correction_lines {
    my ($fh) = @_;
    my (@examples, $malformed);
    while (defined(my $line = <$fh>)) {
        my $example = correction_from_json($line);
        if ($example) { push @examples, $example }
        else          { $malformed = 1 }
    }
    return (\@examples, $malformed);
}

sub correction_examples {
    return ([], $READ_WARNING) unless ($ENV{HOME} // '') ne '';
    my $file = correction_file();

    # Check before opening so a FIFO cannot block the reader. O_NOFOLLOW and the
    # stat check protect the open itself if the path changes after lstat.
    if (!lstat $file) {
        return ([], '') if $! == ENOENT;
        return ([], $READ_WARNING);
    }
    return ([], $READ_WARNING) if -l _ || !-f _;
    return ([], $READ_WARNING) unless sysopen(my $fh, $file, O_RDONLY | O_NOFOLLOW);
    return ([], $READ_WARNING) unless S_ISREG((stat $fh)[2]);

    my ($examples, $malformed) = read_correction_lines($fh);
    my $read_failed = !close $fh;
    return ($examples, $malformed || $read_failed ? $READ_WARNING : '');
}

# Create the final directory if needed, then tighten its permissions on every
# save. Reject a symbolic link or another kind of file at that path.
sub prepare_correction_directory {
    my ($directory) = @_;
    if (lstat $directory) {
        return 0 if -l _ || !-d _;
    }
    else {
        return 0 unless $! == ENOENT;
        my $errors;
        make_path($directory, { mode => 0700, error => \$errors });
        return 0 if $errors && @$errors;
    }
    return chmod 0700, $directory;
}

sub ensure_correction_file_unlocked {
    return (0, 'home unavailable') unless ($ENV{HOME} // '') ne '';

    my $file = correction_file();
    my $directory = dirname($file);
    return (0, 'cannot prepare personal directory')
        unless prepare_correction_directory($directory);

    # Saves and preparation share this lock so a save cannot replace the file
    # between its type check and chmod.
    my $lock_path = "$file.lock";
    if (lstat $lock_path) {
        return (0, 'unsupported lock file') if -l _ || !-f _;
    }
    elsif ($! != ENOENT) {
        return (0, 'cannot inspect lock file');
    }
    return (0, 'cannot open lock file')
        unless sysopen(my $lock_fh, $lock_path, O_RDWR | O_CREAT | O_NOFOLLOW, 0600);
    return (0, 'unsupported lock file') unless S_ISREG((stat $lock_fh)[2]);
    return (0, 'cannot secure lock file') unless chmod 0600, $lock_fh;
    return (0, 'cannot lock personal examples') unless flock($lock_fh, LOCK_EX);

    my $file_fh;
    if (lstat $file) {
        return (0, 'unsupported personal file') if -l _ || !-f _;
        # O_NONBLOCK prevents a FIFO swapped in after lstat from blocking the
        # open. It has no effect on regular files.
        return (0, 'cannot open personal file')
            unless sysopen($file_fh, $file, O_RDONLY | O_NOFOLLOW | O_NONBLOCK);
    }
    elsif ($! == ENOENT) {
        return (0, 'cannot create personal file')
            unless sysopen($file_fh, $file, O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW, 0600);
    }
    else {
        return (0, 'cannot inspect personal examples');
    }
    return (0, 'unsupported personal file') unless S_ISREG((stat $file_fh)[2]);
    return (0, 'cannot secure personal file') unless chmod 0600, $file_fh;
    return (0, 'cannot close personal file') unless close $file_fh;
    return (1, '');
}

sub ensure_correction_file {
    my ($ok, $reason);
    my $finished = eval {
        ($ok, $reason) = ensure_correction_file_unlocked();
        1;
    };
    return $finished ? ($ok, $reason) : (0, 'cannot prepare personal file');
}

sub save_correction_unlocked {
    my ($request, $command) = @_;
    return (0, 'invalid input') unless is_json_string($request) && length $request;
    return (0, 'invalid input') unless is_json_string($command) && length $command;
    return (0, 'home unavailable') unless ($ENV{HOME} // '') ne '';

    my $file = correction_file();
    my $directory = dirname($file);
    return (0, 'cannot prepare personal directory')
        unless prepare_correction_directory($directory);

    # The lock lives beside the data file, so atomic replacement does not move
    # the lock out from under another shell that is waiting to save.
    my $lock_path = "$file.lock";
    if (lstat $lock_path) {
        return (0, 'unsupported lock file') if -l _ || !-f _;
    }
    elsif ($! != ENOENT) {
        return (0, 'cannot inspect lock file');
    }
    return (0, 'cannot open lock file')
        unless sysopen(my $lock_fh, $lock_path, O_RDWR | O_CREAT | O_NOFOLLOW, 0600);
    return (0, 'unsupported lock file') unless S_ISREG((stat $lock_fh)[2]);
    return (0, 'cannot secure lock file') unless chmod 0600, $lock_fh;
    return (0, 'cannot lock personal examples') unless flock($lock_fh, LOCK_EX);

    my $examples = [];
    my $existing_fh;
    if (lstat $file) {
        return (0, 'unsupported personal file') if -l _ || !-f _;
        return (0, 'cannot read personal examples')
            unless sysopen($existing_fh, $file, O_RDONLY | O_NOFOLLOW);
        return (0, 'unsupported personal file') unless S_ISREG((stat $existing_fh)[2]);
        my $malformed;
        ($examples, $malformed) = read_correction_lines($existing_fh);
        return (0, 'malformed personal file') if $malformed;
        return (0, 'cannot secure personal file') unless chmod 0600, $existing_fh;
        return (0, 'cannot read personal examples') unless close $existing_fh;
    }
    elsif ($! != ENOENT) {
        return (0, 'cannot inspect personal examples');
    }

    for my $example (@$examples) {
        return (1, '') if $example->{request} eq $request && $example->{command} eq $command;
    }

    # Write beside the destination so rename is atomic. File::Temp opens the
    # file exclusively, and chmod makes its final permissions explicit.
    my ($temp_fh, $temp_path) = tempfile('.corrections.XXXXXXXXXX', DIR => $directory, UNLINK => 0);
    if (!chmod 0600, $temp_fh) {
        close $temp_fh;
        unlink $temp_path;
        return (0, 'cannot secure temporary file');
    }
    my $write_failed = 0;
    for my $example (@$examples, { request => $request, command => $command }) {
        $write_failed ||= !print {$temp_fh} $JSON->encode($example), "\n";
    }
    $write_failed ||= !close $temp_fh;
    if ($write_failed) {
        unlink $temp_path;
        return (0, 'cannot write personal examples');
    }
    if (!rename $temp_path, $file) {
        unlink $temp_path;
        return (0, 'cannot replace personal examples');
    }
    return (1, '');
}

sub save_correction {
    my ($request, $command) = @_;
    my ($ok, $reason);
    my $finished = eval {
        ($ok, $reason) = save_correction_unlocked($request, $command);
        1;
    };
    return $finished ? ($ok, $reason) : (0, 'cannot save personal example');
}

sub correction_is_sensitive {
    my ($request, $command) = @_;
    my $sensitive = 0;
    my $finished = eval {
        for my $field ($request, $command) {
            my ($masked, $values) = mask($field);
            if (!defined $masked || ref $values ne 'HASH' || %$values || $masked ne $field) {
                $sensitive = 1;
                last;
            }
        }
        1;
    };
    return 1 unless $finished;
    return $sensitive;
}

sub run_corrections {
    binmode STDIN;
    binmode STDOUT;
    if (@ARGV == 1 && $ARGV[0] eq '--ensure') {
        my ($ok, $reason) = ensure_correction_file();
        print $ok ? "ok\n" : "fail\t$reason\n";
        return;
    }
    if (@ARGV != 1 || ($ARGV[0] ne '--save' && $ARGV[0] ne '--sensitive')) {
        print "fail\tinvalid arguments\n";
        return;
    }
    my $sensitive = $ARGV[0] eq '--sensitive';
    my $input = do { local $/; <STDIN> } // '';
    my @fields = split /\0/, $input, -1;
    if (@fields != 2 || !length $fields[0] || !length $fields[1]) {
        print $sensitive ? "sensitive\n" : "fail\tinvalid input\n";
        return;
    }

    my ($request, $command);
    my $decoded = eval {
        $request = decode('UTF-8', $fields[0], FB_CROAK);
        $command = decode('UTF-8', $fields[1], FB_CROAK);
        1;
    };
    if (!$decoded) {
        print $sensitive ? "sensitive\n" : "fail\tinvalid UTF-8\n";
        return;
    }
    if ($sensitive) {
        print correction_is_sensitive($request, $command) ? "sensitive\n" : "clear\n";
        return;
    }
    my ($ok, $reason) = save_correction($request, $command);
    print $ok ? "ok\n" : "fail\t$reason\n";
    return;
}

run_corrections() unless caller;

1;
