"""Check the folder block that lib/context.pl writes for a model on a local server.

A model was trained on this block, so its text must not drift. The functions in
the first half of this file are a copy of the Python code that wrote the
training data. Each test builds a folder, asks both that copy and
folder_context() in lib/context.pl, and compares the two texts byte for byte.

If you change a rule in lib/context.pl, the model has to be trained again on the
new text. Don't edit the copy here to make a test pass.

No model runs. git only runs on repositories this file creates in a temporary
folder.
"""
import os, pathlib, re, stat, subprocess, sys, tempfile, time

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
# Prints the block for the request in the first argument, from the current folder.
ASK = (
    f"require '{ROOT}/lib/context.pl'; "
    "print Encode::encode('UTF-8', folder_context(Encode::decode('UTF-8', $ARGV[0])))"
)
# The same, and then how long it took and whether a child process is left over.
# waitpid gives -1 when there is no child left to collect.
ASK_TIMED = (
    f"require '{ROOT}/lib/context.pl'; my $start = Time::HiRes::time(); my $block = folder_context('show the log'); "
    "printf qq(%.2f %d %s), Time::HiRes::time() - $start, waitpid(-1, POSIX::WNOHANG()), $block eq '' ? 'empty' : 'block'"
)
# Stands in for a git that hangs. It starts a process of its own, so the test
# can see that everything git started is stopped too.
SLOW_GIT = '#!/bin/sh\necho $$ > "$MEANT_TEST_PIDFILE"\nsleep 30 &\nwait\n'
failures = []

# ---- A copy of the code that wrote the training data ----------------------------

MAX_LISTING = 60
MAX_GIT_NAMES = 20
MAX_TEXT_BYTES = 1024 * 1024
FIRST_LINE_CHARS = 200
SNIFF_BYTES = 8192


def folder_listing(work):
    """Top-level names in the folder, sorted, folders with a trailing slash."""
    names = []
    for name in sorted(os.listdir(work)):
        path = os.path.join(work, name)
        is_folder = os.path.isdir(path) and not os.path.islink(path)
        names.append(name + "/" if is_folder else name)
    return names


def work_git(work, env, arguments):
    """Run one read-only git query from the folder. Returns (status, text)."""
    done = subprocess.run(
        ["/usr/bin/git", "-c", "core.fsmonitor=false"] + arguments,
        cwd=work, env={**env, "GIT_OPTIONAL_LOCKS": "0"}, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
    )
    return done.returncode, done.stdout.decode("utf-8", "replace")


def git_summary(work, env):
    """The branch, local branch names and remote names, or None outside a repository."""
    status, text = work_git(work, env, ["rev-parse", "--is-inside-work-tree"])
    if status != 0 or text.strip() != "true":
        return None
    status, text = work_git(work, env, ["symbolic-ref", "--short", "-q", "HEAD"])
    branch = text.strip() if status == 0 and text.strip() else None
    _, text = work_git(work, env, ["for-each-ref", "--format=%(refname:short)", "refs/heads"])
    branches = text.split("\n")
    _, text = work_git(work, env, ["remote"])
    remotes = text.split("\n")
    return {
        "branch": branch,
        "branches": [name for name in branches if name][:MAX_GIT_NAMES],
        "remotes": [name for name in remotes if name][:MAX_GIT_NAMES],
    }


def named_in_request(name, request):
    """True when the exact file name stands as a word of its own in the request."""
    pattern = r"(?<![\w./-])" + re.escape(name) + r"(?![\w-])(?!\.\w)(?!/)"
    return re.search(pattern, request) is not None


def paths_in_request(request):
    """Words of the request that hold a slash, without quotes or end punctuation."""
    found = []
    for word in request.split():
        word = word.strip("\"'`()[]").rstrip(".,;:!?")
        if "/" in word and not word.startswith(("/", "~", "-")) and ".." not in word.split("/"):
            found.append(word.lstrip("./") if word.startswith("./") else word)
    return found


def first_line_of(path):
    """The first line of a small text file, cut to 200 characters. None for anything else."""
    try:
        info = os.lstat(path)
        if not stat.S_ISREG(info.st_mode) or info.st_size >= MAX_TEXT_BYTES:
            return None
        with open(path, "rb") as handle:
            chunk = handle.read(SNIFF_BYTES)
    except OSError:
        return None
    if b"\0" in chunk:
        return None
    text = None
    for cut in range(0, 4):
        try:
            text = chunk[:len(chunk) - cut].decode("utf-8")
            break
        except UnicodeDecodeError:
            continue
    if text is None:
        return None
    lines = text.splitlines()
    return lines[0][:FIRST_LINE_CHARS] if lines else ""


def first_lines(work, request):
    """{name: first line} for each text file that the request names exactly."""
    wanted = []
    for name in sorted(os.listdir(work)):
        if named_in_request(name, request):
            wanted.append(name)
    for relative in paths_in_request(request):
        real = os.path.realpath(os.path.join(work, relative))
        if real.startswith(os.path.realpath(work) + "/") and relative not in wanted:
            wanted.append(relative)
    found = {}
    for name in wanted:
        line = first_line_of(os.path.join(work, name))
        if line is not None:
            found[name] = line
    return found


def plain(text):
    """Replace control characters, so a file name or a first line cannot add lines to the prompt."""
    return re.sub(r"[\x00-\x1f\x7f]", "?", text)


def context_block(snapshot):
    """The text added to the end of the system message."""
    names = [plain(name) for name in snapshot["listing"]]
    lines = ["Files in the current folder: " + (", ".join(names) if names else "none")]
    git = snapshot.get("git")
    if git is None:
        lines.append("Git: not a repository")
    else:
        parts = ["branch " + plain(git["branch"]) if git["branch"] else "no branch checked out"]
        if git["branches"]:
            parts.append("branches " + ", ".join(plain(name) for name in git["branches"]))
        parts.append("remotes " + ", ".join(plain(name) for name in git["remotes"]) if git["remotes"] else "no remotes")
        lines.append("Git: " + "; ".join(parts))
    for name, line in snapshot.get("first_lines", {}).items():
        if line:
            lines.append("First line of " + plain(name) + ": " + plain(line))
    return "\nAbout the current folder:\n" + "\n".join(lines)


def reference_block(work, request, env):
    """What the training code would have written for this folder and request."""
    return context_block({
        "listing": folder_listing(work)[:MAX_LISTING],
        "git": git_summary(work, env),
        "first_lines": first_lines(work, request),
    })


# ---- The tests ------------------------------------------------------------------

def group_is_gone(group):
    """True once no process is left in this process group. Waits up to two seconds."""
    for _ in range(40):
        try:
            os.killpg(group, 0)    # signal 0 sends nothing, it only asks whether the group exists
        except ProcessLookupError:
            return True
        except PermissionError:
            pass
        time.sleep(0.05)
    return False


def perl_block(work, request, env):
    """What lib/context.pl writes for this folder and request."""
    done = subprocess.run(["/usr/bin/perl", "-e", ASK, request], cwd=work, env=env, capture_output=True, check=True)
    return done.stdout.decode("utf-8")


def check(name, passed, detail=""):
    print("ok  " if passed else "FAIL", name)
    if not passed:
        failures.append(name)
        print("     ", detail)


def same(name, work, request, env, must_hold=()):
    """Check that both sides write the same block, and that it holds the given texts."""
    expected, found = reference_block(work, request, env), perl_block(work, request, env)
    missing = [text for text in must_hold if text not in expected]
    check(name, expected == found and not missing, f"reference: {expected!r}\n      perl:      {found!r}\n      missing:   {missing}")


def git(work, env, *arguments):
    subprocess.run(["/usr/bin/git", *arguments], cwd=work, env=env, check=True, capture_output=True)


def make_plain_folder(work):
    """Names of every kind: hidden, with spaces, a folder, links, and one with a line break in it."""
    (work / "notes").mkdir(parents=True)
    (work / "notes" / "todo.txt").write_text("buy milk\n")
    (work / ".hidden").write_text("x\n")
    (work / "Zebra.txt").write_text("capital letters sort first\n")
    (work / "summer trip.jpeg").write_bytes(b"\xff\xd8\xff\xe0\0\0JFIF")
    (work / "caf\u00e9.txt").write_text("cr\u00e8me br\u00fbl\u00e9e\n", encoding="utf-8")
    (work / "odd\nname.txt").write_text("a name with a line break\n")
    (work / "sales.csv").write_text("date,region,amount\n2026-01-01,north,10\n")
    (work / "app.log").write_text("started\n")
    (work / "app.log.1").write_text("older\n")
    (work / "tabs.tsv").write_text("id\tname\tprice\n")
    (work / "windows.txt").write_bytes(b"first\r\nsecond\r\n")
    (work / "blank-first.txt").write_text("\nsecond line\n")
    (work / "empty.txt").write_text("")
    (work / "long.txt").write_text("x" * 500 + "\n")
    (work / "separator.txt").write_text("before\u2028after\n", encoding="utf-8")
    (work / "broken.txt").write_bytes(b"caf\xe9 in Latin-1\n")
    (work / "tail.txt").write_bytes(b"good start\xff")
    # 8191 letters, then a character of three bytes that the 8192-byte read cuts in two.
    (work / "split.txt").write_bytes(b"a" * 8191 + "\u20ac".encode("utf-8") + b"\n")
    with open(work / "huge.txt", "wb") as handle:
        handle.write(b"header\n" + b"y" * MAX_TEXT_BYTES)
    os.symlink("notes", work / "notes-link")
    os.symlink("sales.csv", work / "sales-link.csv")
    os.symlink("/usr/share/dict", work / "outside")
    # Opening a pipe that nobody writes to must not hang.
    os.mkfifo(work / "pipe.txt")


def main():
    with tempfile.TemporaryDirectory() as temp:
        temp = pathlib.Path(temp).resolve()
        # git must not read the developer's own settings.
        env = {
            "HOME": str(temp / "home"), "PATH": "/usr/bin:/bin", "LANG": "en_US.UTF-8",
            "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": "/dev/null",
            "GIT_AUTHOR_NAME": "Sam Tester", "GIT_AUTHOR_EMAIL": "sam@example.com",
            "GIT_COMMITTER_NAME": "Sam Tester", "GIT_COMMITTER_EMAIL": "sam@example.com",
        }
        (temp / "home").mkdir()

        empty = temp / "empty"
        empty.mkdir()
        same("an empty folder", empty, "list the files", env, ["Files in the current folder: none", "Git: not a repository"])

        work = temp / "plain"
        make_plain_folder(work)
        same("names are sorted, folders get a slash, links do not", work, "list the files", env,
             [".hidden, Zebra.txt, app.log, app.log.1", "notes/, notes-link, odd?name.txt", "Git: not a repository"])
        same("a named file adds its first line", work, "sum the amount column of sales.csv", env,
             ["First line of sales.csv: date,region,amount"])
        same("a name at the end of a sentence counts", work, "show me app.log.", env, ["First line of app.log: started"])
        same("a name inside a longer name does not count", work, "show me app.log.1 and myapp.log and sales.csv.bak", env,
             ["First line of app.log.1: older"])
        same("two names, in sorted order", work, "compare sales.csv with Zebra.txt", env,
             ["First line of Zebra.txt: capital letters sort first\nFirst line of sales.csv"])
        same("a name with letters outside ASCII", work, "print caf\u00e9.txt", env, ["First line of caf\u00e9.txt: cr\u00e8me br\u00fbl\u00e9e"])
        same("a name glued to a letter outside ASCII does not count", work, "print \u00e9sales.csv", env)
        same("tabs in a first line become question marks", work, "sort tabs.tsv by price", env, ["First line of tabs.tsv: id?name?price"])
        same("a Windows line ending is not part of the line", work, "read windows.txt", env, ["First line of windows.txt: first"])
        same("an empty first line is left out", work, "read blank-first.txt and empty.txt", env)
        same("a long line is cut to 200 characters", work, "read long.txt", env, ["First line of long.txt: " + "x" * 200])
        same("a Unicode line separator ends the line", work, "read separator.txt", env, ["First line of separator.txt: before"])
        same("a file that is not UTF-8 is left out", work, "read broken.txt", env)
        same("up to three bad bytes at the end are dropped", work, "read tail.txt", env, ["First line of tail.txt: good start"])
        same("a character cut in two by the read is dropped", work, "read split.txt", env, ["First line of split.txt: " + "a" * 200])
        same("a binary file is left out", work, "resize 'summer trip.jpeg'", env)
        same("a file of 1 MB or more is left out", work, "read huge.txt", env)
        same("a link to a file is left out", work, "read sales-link.csv", env)
        same("a named pipe is left out, without waiting for a writer", work, "read pipe.txt", env)
        same("a path into a folder counts", work, "open notes/todo.txt", env, ["First line of notes/todo.txt: buy milk"])
        same("a path that starts with ./ counts", work, "open ./notes/todo.txt and (./sales.csv)", env,
             ["First line of notes/todo.txt: buy milk\nFirst line of sales.csv"])
        same("a path through a link inside the folder counts", work, "open notes-link/todo.txt", env, ["First line of notes-link/todo.txt"])
        same("a path that leaves the folder does not count", work, "open outside/words and ../home/x and /etc/hosts and ~/x/y", env)
        same("a folder named in the request adds nothing", work, "list notes and notes/", env)

        crowded = temp / "crowded"
        crowded.mkdir()
        for number in range(75):
            (crowded / f"file-{number:03}.txt").write_text(f"line {number}\n")
        same("only the first 60 names are listed, and a later one can still be named", crowded, "read file-070.txt", env,
             ["file-059.txt\n", "First line of file-070.txt: line 70"])
        check("the 61st name is not listed", "file-060.txt" not in perl_block(crowded, "list the files", env))

        repo = temp / "repo"
        repo.mkdir()
        git(repo, env, "init", "-q", "-b", "main")
        same("a repository without a commit", repo, "show the log", env, ["Git: branch main; no remotes"])
        (repo / "readme.md").write_text("# Title\n")
        (repo / "src").mkdir()
        git(repo, env, "add", "readme.md")
        git(repo, env, "commit", "-q", "-m", "first")
        git(repo, env, "branch", "dev")
        git(repo, env, "branch", "feature/login")
        git(repo, env, "remote", "add", "origin", "https://example.com/repo.git")
        git(repo, env, "remote", "add", "backup", "https://example.com/backup.git")
        same("branches and remotes", repo, "push dev to backup and show readme.md", env,
             ["Git: branch main; branches dev, feature/login, main; remotes backup, origin", "First line of readme.md: # Title"])
        same("a folder inside a repository", repo / "src", "show the log", env, ["Files in the current folder: none\nGit: branch main; branches"])
        same("inside .git is not a work tree", repo / ".git", "show the log", env, ["Git: not a repository"])
        git(repo, env, "checkout", "-q", "--detach")
        same("no branch checked out", repo, "show the log", env, ["Git: no branch checked out; branches dev"])
        for number in range(30):
            git(repo, env, "branch", f"topic-{number:02}")
        git(repo, env, "pack-refs", "--all")
        same("only the first 20 branches are named", repo, "show the log", env, ["topic-16; remotes"])

        # The rules from here on are not in the training code, so there is no
        # copy to compare with. Each one only leaves something out, or changes
        # text that the training data never held.
        mixed = temp / "mixed"
        (mixed / "secrets").mkdir(parents=True)
        (mixed / ".ssh").mkdir()
        secret_names = (
            ".env", ".env.local", ".envrc", ".env-production", "env.local", "prod.env", "server.pem", "id_ed25519",
            "credentials.json", "api-token.txt", ".zsh_history", "psql_history", "prod.tfvars", "terraform.tfstate",
            ".dev.vars", "kubeconfig", "secrets/config.yml", ".ssh/config",
        )
        for name in secret_names:
            (mixed / name).write_text("HIDDEN-VALUE 1\n")
        os.symlink("secrets", mixed / "s")
        (mixed / "id_ed25519.pub").write_text("ssh-ed25519 PUBLIC\n")
        (mixed / "notes.txt").write_text("key sk-ant-api03-" + "a1B2" * 24 + "\n")
        (mixed / "url.txt").write_text("postgres://admin:hunter2@db.example.com/app\n")
        (mixed / "settings.txt").write_text("password=hunter3\n")
        (mixed / "deploy.txt").write_text("API_KEY: hunter4\n")
        # The credential starts after the 200 characters that would be kept.
        (mixed / "wide.txt").write_text("x" * 190 + " sk-ant-api03-" + "a1B2" * 24 + "\n")
        (mixed / "header.csv").write_text("id,name,password,token\n")
        (mixed / "plain.txt").write_text("nothing to hide\n")
        found = perl_block(mixed, "show " + " ".join(secret_names) + " id_ed25519.pub notes.txt url.txt settings.txt deploy.txt "
                                  "wide.txt header.csv plain.txt", env)
        check("files whose names look secret give no first line", "HIDDEN-VALUE" not in found, found)
        check("a first line with a credential is left out", "sk-ant" not in found and "hunter2" not in found, found)
        check("a first line with a labelled value is left out", "hunter3" not in found and "hunter4" not in found, found)
        check("a credential past the 200 characters still drops the line", "wide.txt: " not in found, found)
        check("their names are still listed", ".env, .env-production, .env.local, .envrc, .ssh/" in found, found)
        check("other files still give their first line",
              found.endswith("First line of header.csv: id,name,password,token\nFirst line of id_ed25519.pub: ssh-ed25519 PUBLIC\n"
                             "First line of plain.txt: nothing to hide"), found)
        found = perl_block(mixed, "show s/config.yml", env)
        check("a link into a secret folder does not hide what it is", "HIDDEN-VALUE" not in found, found)
        found = perl_block(mixed / "secrets", "show config.yml", env)
        check("inside a secret folder, no file gives its first line", "HIDDEN-VALUE" not in found and "config.yml" in found, found)
        found = perl_block(mixed / ".ssh", "show config", env)
        check("the same inside .ssh", "HIDDEN-VALUE" not in found and "Files in the current folder: config" in found, found)

        odd = temp / "odd"
        odd.mkdir()
        (odd / "invoice\u202efdp.exe").write_text("x\n")    # shows as "invoiceexe.pdf" in a terminal
        (odd / "two\u2028lines.txt").write_text("x\n")
        (odd / "next\u0085line.txt").write_text("x\n")
        (odd / "left\u200emark.txt").write_text("x\n")
        found = perl_block(odd, "list the files", env)
        check("characters that break or reorder a line become question marks",
              "Files in the current folder: invoice?fdp.exe, left?mark.txt, next?line.txt, two?lines.txt\n" in found, repr(found))

        wide = temp / "wide"
        wide.mkdir()
        for number in range(40):
            (wide / (f"{number:02}-" + "n" * 97)).write_text("x\n")    # each name is 100 characters
        listing = perl_block(wide, "list the files", env).split("\n")[2]
        # 19 names of 100 characters with ", " between them are 1,936 characters. A 20th would pass 2,000.
        check("the list of names stops before 2,000 characters",
              listing.count(", ") == 18 and listing.endswith("18-" + "n" * 97) and len(listing) < 2000 + 30, listing)

        found = perl_block(repo, "show readme.md", {**env, "MEANT_GIT": str(temp / "no-git-here")})
        check("without a git to ask, a repository keeps its names and first lines and loses only the Git line",
              "Files in the current folder: .git/, readme.md, src/\nFirst line of readme.md: # Title" in found and "Git:" not in found, found)
        found = perl_block(empty, "show the log", {**env, "MEANT_GIT": str(temp / "no-git-here")})
        check("outside a repository, git is not needed", found.endswith("Git: not a repository"), found)

        slow_git = temp / "slow-git"
        slow_git.write_text(SLOW_GIT)
        slow_git.chmod(0o755)
        pidfile = temp / "slow-git.pid"
        started = time.monotonic()
        done = subprocess.run(["/usr/bin/perl", "-e", ASK_TIMED], cwd=repo, capture_output=True, text=True,
                              env={**env, "MEANT_GIT": str(slow_git), "MEANT_TEST_PIDFILE": str(pidfile)})
        seconds, child, block = done.stdout.split()
        check("a git that hangs is given up on after a second", 0.9 < float(seconds) < 1.5 and time.monotonic() - started < 3, done.stdout)
        check("and there is no block then", block == "empty", done.stdout)
        check("and no finished git is left to collect", child == "-1", done.stdout)
        check("and git is stopped with everything it started", group_is_gone(int(pidfile.read_text())))

        locked = temp / "locked"
        locked.mkdir()
        os.chmod(locked, 0o300)
        check("a folder that cannot be read gives no block", perl_block(locked, "list the files", env) == "")
        os.chmod(locked, 0o700)

    print(f"\n{len(failures)} failed" if failures else "\nall passed")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
