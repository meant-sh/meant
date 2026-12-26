"""Check that lib/suggest.pl can ask a model on a local server.

Starts a small server here that gives fixed answers, so no model runs. fm is
tests/plugin/fake-fm. Each test gets its own home folder with its own config.
"""
import http.server, json, os, pathlib, signal, subprocess, sys, tempfile, threading, time

ROOT = pathlib.Path(__file__).resolve().parents[2]
SUGGEST = ROOT / "lib" / "suggest.pl"
FAKE_FM = ROOT / "tests" / "plugin" / "fake-fm"

requests_seen = []    # the body of every request the server got


def answer_for(request):
    """The fixed answer for a request. A retry gets a different one."""
    if "Personal corrections" in request: return "ls --by-magic"    # an option ls does not have
    if "must not use -y" in request: return "ffmpeg -n -i take.wav take.m4a"
    if "stubborn" in request: return "afconvert take.wav take.m4a"
    if "never overwrite" in request: return "ffmpeg -y -i take.wav take.m4a"
    if "upstream" in request: return "git push --force origin dev"
    if "fenced" in request: return "```sh\nls -la\n```"
    if "empty" in request: return ""
    if "VALUE_1" in request: return "echo VALUE_1"
    return "echo from the server"


class Handler(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        requests_seen.append(body)
        request = body["messages"][1]["content"]
        if "failing server" in request:
            self.send_response(500); self.end_headers(); return
        reply = json.dumps({"choices": [{"message": {"role": "assistant", "content": answer_for(request)}}]}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(reply)))
        self.end_headers()
        self.wfile.write(reply)

    def log_message(self, *arguments): pass


def suggest(config, line, cwd=None, corrections=None, **extra_env):
    """Run suggest.pl in a new home with this config, and return its result line.

    cwd is the folder to run it in. Without one, it runs where the tests run.
    corrections is a list of saved {"request", "command"} pairs to put in the home.
    """
    with tempfile.TemporaryDirectory(prefix="meant-providers-") as home:
        if corrections:
            saved = pathlib.Path(home, ".local", "share", "meant")
            saved.mkdir(parents=True)
            (saved / "corrections.jsonl").write_text("".join(json.dumps(row) + "\n" for row in corrections))
        if config is not None:
            folder = pathlib.Path(home, ".config", "meant")
            folder.mkdir(parents=True)
            (folder / "config.ini").write_text(config)
        env = {"HOME": home, "PATH": "/usr/bin:/bin", "MEANT_FM": str(FAKE_FM), "MEANT_CONTEXT": "off", **extra_env}
        run = subprocess.run(["/usr/bin/perl", str(SUGGEST)], input=line, capture_output=True, text=True, env=env, cwd=cwd, timeout=60)
        return run.stdout.rstrip("\n")


failed = False


def check(name, passed, detail=""):
    global failed
    failed |= not passed
    print("ok  " if passed else "FAIL", name, "" if passed else f"\n     {detail}")


server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
URL = f"http://127.0.0.1:{server.server_address[1]}/v1"
# A port that nothing listens on: ask for a free one, then close it.
closed = http.server.HTTPServer(("127.0.0.1", 0), Handler)
CLOSED_URL = f"http://127.0.0.1:{closed.server_address[1]}/v1"
closed.server_close()


def config(providers="test, fm", url=URL, extra="location = local"):
    return f"[meant]\nproviders = {providers}\n\n[test]\nbase_url = {url}\nmodel = test-model\n{extra}\n"


result = suggest(None, "show commits")
check("without the setting, fm answers", result == "ok\t0\techo five commits\t\tkeeps", result)
check("and the server is not asked", requests_seen == [], requests_seen)

result = suggest(config(), "show commits")
check("the server's answer is used", result == "ok\t0\techo from the server\t\tkeeps", result)
sent = requests_seen[-1]
check("the server gets the model, temperature 0 and no streaming",
      (sent["model"], sent["temperature"], sent["stream"]) == ("test-model", 0, False), sent)
check("the instructions are the system message and the request is the user's",
      [m["role"] for m in sent["messages"]] == ["system", "user"]
      and sent["messages"][0]["content"].startswith("You translate a request")
      and sent["messages"][1]["content"] == "show commits", sent["messages"])

result = suggest(config(), "list fenced files")
check("a fenced answer is unwrapped", result == "ok\t0\tls -la\t\tkeeps", result)

result = suggest(config(url=CLOSED_URL), "show commits")
check("fm answers when the server is not running, and the note says so",
      result == f"ok\t0\techo five commits\ttest is not running at {CLOSED_URL}, so fm answered\tkeeps", result)
result = suggest(config(providers="test", url=CLOSED_URL), "show commits")
check("with no other provider, it fails with the reason", result == f"fail\ttest is not running at {CLOSED_URL}", result)
result = suggest(config(), "ask the failing server")
check("fm answers after a server error", result.startswith("ok\t0\techo default answer\ttest returned an error (500), so fm answered"), result)
result = suggest(config(), "an empty answer")
check("fm answers after an unusable answer", result.startswith("ok\t0\techo default answer\ttest did not return a usable command, so fm answered"), result)

NO_REPLACE = "turn take.wav into take.m4a and never overwrite it"
result = suggest(config(), NO_REPLACE)
check("a check sends ffmpeg -y back, and the retry is offered", result.split("\t")[:3] == ["ok", "0", "ffmpeg -n -i take.wav take.m4a"], result)
result = suggest(config(), "stubborn: turn take.wav into take.m4a without overwriting it")
check("an answer that still has the problem is refused, and fm is not asked instead",
      result == "fail\tthe command used afconvert, which replaces its output, although the request forbids overwriting", result)
count = len(requests_seen)
result = suggest(config(), "force push dev to upstream")
check("a forced push to the wrong remote is refused without a retry",
      result == "fail\tthe command force-pushed to a different remote than upstream, which the request names"
      and len(requests_seen) == count + 1, result)
result = suggest(None, "show commits")
check("fm's answers are not checked", result == "ok\t0\techo five commits\t\tkeeps", result)

SECRET = "sk-ant-api03-" + "a1B2" * 24
count = len(requests_seen)
result = suggest(config(extra=""), f"print the secretfile key {SECRET}")
sent = json.dumps(requests_seen[count:])
check("a server that is not marked local gets no secret", SECRET not in sent, result)
count = len(requests_seen)
suggest(config(), f"print the key {SECRET}")
check("a server marked local gets the line as typed", SECRET in json.dumps(requests_seen[count:]))

count = len(requests_seen)
result = suggest(config(), "show commits", http_proxy="http://127.0.0.1:9", all_proxy="http://127.0.0.1:9", HTTP_PROXY="http://127.0.0.1:9")
check("a proxy in the environment is not used", result == "ok\t0\techo from the server\t\tkeeps" and len(requests_seen) == count + 1, result)

# What a model on a local server is told about the current folder. The text of
# the block itself is tested in tests/context/folder_test.py.
with tempfile.TemporaryDirectory(prefix="meant-folder-") as folder:
    pathlib.Path(folder, "sales.csv").write_text("date,region,amount\n")
    pathlib.Path(folder, "package.json").write_text('{"scripts": {"dev": "vite"}}')
    pathlib.Path(folder, ".git").mkdir()    # an empty .git stops the search for project files here
    BLOCK = ("\nAbout the current folder:\nFiles in the current folder: .git/, package.json, sales.csv\n"
             "Git: not a repository\nFirst line of sales.csv: date,region,amount")

    def system_message(config_text, line, **extra_env):
        """The instructions the server got for this line, or '' if it was not asked."""
        count = len(requests_seen)
        suggest(config_text, line, cwd=folder, **extra_env)
        return requests_seen[count]["messages"][0]["content"] if len(requests_seen) > count else ""

    sent = system_message(config(providers="test"), "sum the amount column of sales.csv", MEANT_CONTEXT="on")
    check("a server marked local is told about the folder, at the end of the instructions", sent.endswith(BLOCK), sent)
    sent = system_message(config(providers="test"), "start the dev server", MEANT_CONTEXT="on")
    check("the folder comes after the project facts",
          "\nAbout the current project:\n" in sent and sent.endswith("\nAbout the current folder:\nFiles in the current folder: "
          ".git/, package.json, sales.csv\nGit: not a repository"), sent)
    sent = system_message(config(providers="test"), "sum the amount column of sales.csv", MEANT_CONTEXT="off")
    check("with project_context off, it is not", sent != "" and "current folder" not in sent and "date,region" not in sent, sent)
    sent = system_message(config(providers="test", extra=""), "sum the amount column of sales.csv", MEANT_CONTEXT="on")
    check("a server that is not marked local is told nothing about the folder", sent != "" and "current folder" not in sent and "date,region" not in sent, sent)
    sent = system_message(config(providers="test"), "sum the amount column of sales.csv", MEANT_CONTEXT="on", MEANT_TREAT_AS="remote")
    check("nor is any provider that is treated as remote", sent != "" and "current folder" not in sent and "date,region" not in sent, sent)
    with tempfile.TemporaryDirectory(prefix="meant-fm-log-") as log:
        result = suggest(None, "show commits in sales.csv", cwd=folder, MEANT_CONTEXT="on", MEANT_TEST_LOG=log)
        seen_by_fm = "".join(path.read_text() for path in pathlib.Path(log).iterdir())
        check("fm is told nothing about the folder, because ps shows its arguments",
              result.startswith("ok\t") and "You translate a request" in seen_by_fm and "current folder" not in seen_by_fm
              and "date,region" not in seen_by_fm, seen_by_fm)

    # An answer built on a saved correction that keeps a problem is discarded, and
    # suggest.pl starts over without the correction. The folder must not be read
    # a second time for that. This git writes down every time it is started.
    with tempfile.TemporaryDirectory(prefix="meant-git-log-") as tools:
        counting_git = pathlib.Path(tools, "git")
        counting_git.write_text(f'#!/bin/sh\necho "$*" >> "{tools}/calls"\nexit 1\n')
        counting_git.chmod(0o755)
        count = len(requests_seen)
        result = suggest(config(providers="test"), "SHOW keepinvalid RECORDS.", cwd=folder, MEANT_CONTEXT="on", MEANT_GIT=str(counting_git),
                         corrections=[{"request": "show keepinvalid records", "command": "printf private-keepinvalid"}])
        systems = [body["messages"][0]["content"] for body in requests_seen[count:]]
        users = [body["messages"][1]["content"] for body in requests_seen[count:]]
        check("a discarded personal answer is followed by one without the correction",
              result.startswith("ok\t0\techo from the server") and ["Personal corrections" in user for user in users] == [True, True, False], users)
        check("every one of those questions tells the server about the folder",
              all(system.endswith("sales.csv\nGit: not a repository") for system in systems), systems)
        calls = pathlib.Path(tools, "calls").read_text().splitlines()
        check("and the folder was read only once", len(calls) == 1 and "rev-parse" in calls[0], calls)

        # Ctrl-C while git is still answering. git runs in a process group of its
        # own, so suggest.pl has to stop it. This git starts a process of its own
        # and then waits, and writes down its process id first.
        slow_git = pathlib.Path(tools, "slow-git")
        slow_git.write_text('#!/bin/sh\necho $$ > "$MEANT_TEST_PIDFILE"\nsleep 30 &\nwait\n')
        slow_git.chmod(0o755)
        pidfile = pathlib.Path(tools, "pid")
        with tempfile.TemporaryDirectory(prefix="meant-providers-") as home:
            settings = pathlib.Path(home, ".config", "meant")
            settings.mkdir(parents=True)
            (settings / "config.ini").write_text(config(providers="test"))
            env = {"HOME": home, "PATH": "/usr/bin:/bin", "MEANT_FM": str(FAKE_FM), "MEANT_CONTEXT": "on",
                   "MEANT_GIT": str(slow_git), "MEANT_TEST_PIDFILE": str(pidfile)}
            running = subprocess.Popen(["/usr/bin/perl", str(SUGGEST)], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                                       stderr=subprocess.DEVNULL, env=env, cwd=folder)
            running.stdin.write(b"show commits")
            running.stdin.close()
            deadline = time.monotonic() + 0.8    # folder_context gives up by itself after a second
            while not (pidfile.exists() and pidfile.read_text().strip()) and time.monotonic() < deadline:
                time.sleep(0.01)
            interrupted_in_time = pidfile.exists() and time.monotonic() < deadline
            running.send_signal(signal.SIGINT)
            status = running.wait(timeout=10)
            group, gone = int(pidfile.read_text()), False
            for _ in range(40):
                try:
                    os.killpg(group, 0)    # signal 0 sends nothing, it only asks whether the group exists
                    time.sleep(0.05)
                except ProcessLookupError:
                    gone = True
                    break
            check("Ctrl-C while git is answering stops suggest.pl, git, and what git started",
                  interrupted_in_time and status == 1 and gone, (interrupted_in_time, status, gone))

for name, text, problem in [
    ("a provider without a section", "[meant]\nproviders = missing\n", "providers lists missing, which has no [missing] section"),
    ("a server on another computer", config(url="http://example.com/v1"), "[test] needs a base_url on this computer"),
    ("an https address", config(url="https://127.0.0.1:8080/v1"), "[test] needs a base_url on this computer"),
    ("a server without a model", "[meant]\nproviders = test\n[test]\nbase_url = " + URL + "\n", "[test] needs a model"),
    ("a provider listed twice", config(providers="test, test"), "providers lists test twice"),
    ("another format", config(extra="format = anthropic"), "[test] has a format other than openai"),
    ("the name localhost", config(url="http://localhost:8080/v1"), "[test] needs a base_url on this computer"),
]:
    count = len(requests_seen)
    result = suggest(text, "show commits")
    check(f"{name} is a mistake that stops everything",
          result.startswith(f"fail\t{problem}") and result.endswith("in ~/.config/meant/config.ini") and len(requests_seen) == count, result)

server.shutdown()
sys.exit(failed)
