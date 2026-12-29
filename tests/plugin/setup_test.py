"""Set up the trained model in a real zsh, with stand-ins for every program.

Nothing is installed, downloaded or given to launchd, and your own config file
is never touched. Needs tmux.
"""
import pathlib, sys, tempfile, time

from test import ROOT, Shell, check, failures, tmux

TOOL = ROOT / "tests/plugin/fake-setup-tool"
MODEL = ".local/share/meant/models/meant-qwen3.5-4b-v2-q4_k_m.gguf"
# The file of the first version of the model, which an earlier meant.sh downloaded.
OLDER_MODEL = ".local/share/meant/models/meant-qwen3.5-4b-q4_k_m.gguf"
AGENT = "Library/LaunchAgents/sh.meant.model.plist"
CONFIG = ".config/meant/config.ini"
OFFERED = ".local/state/meant/setup-offered"
QUESTION = "Show what setup does first."


def shell(tools=("sysctl", "df", "curl", "shasum", "launchctl", "brew", "llama-server"), offer_setup=False, fake=None, **options):
    """A shell whose setup only finds the stand-ins named in `tools`."""
    folder = pathlib.Path(tempfile.mkdtemp(prefix="meant-bin-"))
    for name in tools:
        (folder / name).symlink_to(TOOL)
    # The offer comes before the first prompt, so wait for it and not for "%".
    s = Shell(environment=f"MEANT_SETUP_BIN={folder}", offer_setup=offer_setup, prompt=QUESTION if offer_setup else "%", **options)
    s.bin = folder
    for name, text in (fake or {}).items():
        s.write(f".fake/{name}", text)
    return s


def run(s, text=QUESTION, command="meant setup"):
    """Run meant setup on an empty screen and wait for some text of it."""
    s.enter("clear"); time.sleep(0.3)
    s.enter(command)
    return s.wait(text)


def calls(s):
    path = s.home / ".fake/calls"
    return path.read_text() if path.exists() else ""


def changed_nothing(s):
    return not (s.home / AGENT).exists() and not (s.home / CONFIG).exists() and not (s.home / MODEL).exists()


def test_first_terminal():
    s = shell(offer_setup=True)
    check("the first new terminal offers the trained model", "180 of 200 right" in s.screen() and "126 of 200 right" in s.screen() and "Enter  Yes. Download it (2.7 GB)" in s.screen(), s)
    check("it says that this is a welcome, what meant.sh uses now and what is asked", all(t in s.screen() for t in ("Welcome to meant.sh", "fm, the model built into macOS", "Switch to the trained model?", "No. Keep the built-in model.")) and len(s.screen().strip().split("\n")) <= 15, s)
    s.type("?"); check("? says what setting it up will do", s.wait("Ask it first") and all(t in s.screen() for t in ("Download the model", "Start the model when you log in", "3.4 GB")), s)
    check("and asks again", s.screen().rstrip().endswith(QUESTION), s)
    check("nothing has run before the answer", "brew" not in calls(s) and "launchctl" not in calls(s) and changed_nothing(s), s)
    s.key("n"); check("n declines", s.wait("Nothing was changed") and changed_nothing(s), s)
    check("and it is remembered", (s.home / OFFERED).exists(), s)
    s.enter("echo typed normally"); check("the terminal works afterward", s.wait("\ntyped normally"), s)
    home = s.home

    s = shell(offer_setup=True); s.type("e")
    check("another key declines and starts the next command", s.wait("% e") and "Nothing was changed" in s.screen() and changed_nothing(s), s)
    check("and the animation fixed the title", "maent" not in s.screen() and "Welcome to meant.sh" in s.screen(), s)
    s.type("cho kept"); s.key("Enter"); check("which runs as typed", s.wait("\nkept"), s)

    s = shell(offer_setup=True); s.key("Escape")
    check("Esc declines", s.wait("Nothing was changed") and changed_nothing(s), s)

    s = shell(offer_setup=True); s.key("C-c")
    check("Ctrl-C declines", s.wait("Nothing was changed") and changed_nothing(s), s)

    s = shell(offer_setup=True); s.key("Enter")
    check("Enter accepts", s.wait("Ready.", 15), s)
    check("the model is downloaded, checked and in place", (s.home / MODEL).exists() and not (s.home / (MODEL + ".part")).exists() and "Downloaded the model and checked it" in s.screen(), s)
    check("the config file asks it first", (s.home / CONFIG).read_text() ==
          "[meant]\nproviders = trained, fm\n\n[trained]\nbase_url = http://127.0.0.1:8766/v1\nmodel = meant-sh-qwen3.5-4b\nlocation = local\ntimeout = 10\n", s)
    agent = (s.home / AGENT).read_text() if (s.home / AGENT).exists() else ""
    check("the agent runs the tested server command", all(f"<string>{t}</string>" in agent for t in
          (str(s.bin / "llama-server"), str(s.home / MODEL), "127.0.0.1", "8766", "--reasoning", "off", "--sleep-idle-seconds", "300")), s)
    check("launchd got the agent", f"launchctl bootstrap gui/" in calls(s) and "brew" not in calls(s), s)
    check("the download is pinned to a revision", "/resolve/9c9e9bb767d36a65fcccd58fa0174f3759fb89fd/meant-qwen3.5-4b-v2-q4_k_m.gguf" in calls(s), s)

    for name, options, fake in (
        ("someone who chose their own providers", {"config": "[meant]\nproviders = fm\n"}, {}),
        ("a Mac with 8 GB of memory", {}, {"memory": "8589934592"}),
        ("a Mac with a full disk", {}, {"free-kb": "1000000"}),
    ):
        s = shell(offer_setup=False, **options, fake=fake)
        (s.home / OFFERED).unlink(); s.enter("exec zsh -i"); time.sleep(1.5)
        check(f"no offer for {name}", QUESTION not in s.screen() and "trained" not in s.screen(), s)
        s.enter("exec zsh -i"); time.sleep(1.0)
        check("and none later either", QUESTION not in s.screen() and (s.home / OFFERED).exists(), s)

    s = shell(offer_setup=False, tools=("sysctl", "df", "curl", "shasum", "launchctl"))
    (s.home / OFFERED).unlink(); s.enter("exec zsh -i"); time.sleep(1.5)
    check("no offer without llama.cpp and Homebrew", QUESTION not in s.screen(), s)
    return home


def test_meant_setup():
    s = shell(); s.enter("meant setup")
    check("meant setup makes the offer", s.wait(QUESTION) and "Set up meant.sh" in s.screen() and "Welcome" not in s.screen(), s)
    check("and stops the offer in new terminals", (s.home / OFFERED).exists(), s)
    s.key("C-c"); check("Ctrl-C declines there too", s.wait("Nothing was changed") and changed_nothing(s), s)
    run(s)
    s.type("x"); check("another key declines without typing it", s.wait("Nothing was changed") and not s.screen().rstrip().endswith("x"), s)

    s = shell(tools=("sysctl", "df", "curl", "shasum", "launchctl", "brew")); s.enter("meant --setup")
    check("without llama.cpp the offer says it installs it", s.wait(QUESTION) and "Yes. Install llama.cpp, download it (2.7 GB)" in s.screen(), s)
    s.type("?"); check("and the details name the brew command", s.wait("brew install llama.cpp"), s)
    s.type("y"); check("y installs it with Homebrew first", s.wait("Ready.", 15) and "Installed llama.cpp" in s.screen() and "brew install llama.cpp" in calls(s), s)
    check("and the agent uses it", str(s.bin / "llama-server") in (s.home / AGENT).read_text(), s)

    check("meant setup then shows that it is on", run(s, "set up and answering") and "turn it off" in s.screen(), s)
    s.key("Enter"); time.sleep(0.4); check("Enter leaves it", (s.home / AGENT).exists(), s)
    run(s, "remove it"); s.type("o")
    check("o turns it off", s.wait("asks fm again") and not (s.home / AGENT).exists() and "launchctl bootout" in calls(s), s)
    check("and keeps the download", (s.home / MODEL).exists(), s)
    check("and takes it out of providers", "providers" not in (s.home / CONFIG).read_text(), s)
    check("the next offer knows the model is here", run(s) and "It is already downloaded" in s.screen(), s)
    downloads = calls(s).count("--continue-at")
    s.key("Enter"); check("and setting up again downloads nothing", s.wait("Ready.", 15) and calls(s).count("--continue-at") == downloads, s)
    run(s, "remove it"); s.type("r")
    check("r removes the model file too", s.wait("Deleted the model file") and not (s.home / MODEL).exists() and not (s.home / AGENT).exists(), s)

    s = shell(config="# mine\n[meant]\nproviders = qwen, fm\nprefix = m\n\n[qwen]\nbase_url = http://127.0.0.1:8765/v1\nmodel = q\n\n[trained]\ntimeout = 30\n")
    run(s, command="m setup"); s.key("Enter"); s.wait("Ready.", 15)
    text = (s.home / CONFIG).read_text()
    check("other providers stay behind it, with comments and a chosen timeout", "# mine\n[meant]\nproviders = trained, qwen, fm\nprefix = m\n" in text and
          "timeout = 30" in text and "timeout = 10" not in text and "location = local" in text, s)
    run(s, "remove it"); s.type("o"); s.wait("asks fm again")
    check("turning it off leaves the other providers", "providers = qwen, fm\n" in (s.home / CONFIG).read_text(), s)

    s = shell(); s.enter("\\meant setup | cat"); check("a pipe gets a message and no offer", s.wait("needs a terminal") and QUESTION not in s.screen(), s)
    s.enter("meant setup a python project"); check("a request that starts with setup still goes to the model", not s.wait(QUESTION, 1.5), s)


CHECKED = ".local/state/meant/model-checked"
LOCK = ".local/state/meant/model-update.lock"
LOG = "Library/Logs/meant/model.log"


def older_setup(**options):
    """A shell where an earlier meant.sh set up the first version of the model."""
    s = shell(**options); run(s); s.key("Enter"); s.wait("Ready.", 15)
    (s.home / MODEL).rename(s.home / OLDER_MODEL)
    (s.home / AGENT).write_text((s.home / AGENT).read_text().replace(MODEL.rsplit("/", 1)[1], OLDER_MODEL.rsplit("/", 1)[1]))
    (s.home / CHECKED).unlink()
    return s


def new_terminal(s):
    """Run what a new terminal runs once before its first prompt."""
    s.enter("clear"); time.sleep(0.3)
    s.enter("precmd_functions+=(_meant_update_model_once)")


def wait_for(test, seconds=15):
    end = time.time() + seconds
    while time.time() < end:
        if test():
            return True
        time.sleep(0.1)
    return False


def test_update():
    s = shell()
    check("a Mac without the model only notes that it looked", wait_for(lambda: (s.home / CHECKED).exists(), 3) and "newer version" not in s.screen(), s)
    run(s); s.key("Enter"); s.wait("Ready.", 15)
    downloads = calls(s).count("--continue-at")
    (s.home / CHECKED).unlink(); new_terminal(s)
    check("a model that is up to date is left alone", wait_for(lambda: (s.home / CHECKED).exists(), 3) and calls(s).count("--continue-at") == downloads and "newer version" not in s.screen(), s)

    s = older_setup(); new_terminal(s)
    check("after an update of meant.sh a new terminal says the model is downloading", s.wait("downloading a newer version of its model in the background"), s)
    check("and no key is needed", wait_for(lambda: (s.home / MODEL).exists() and not (s.home / OLDER_MODEL).exists()), s)
    check("the agent runs the new file", wait_for(lambda: MODEL.rsplit("/", 1)[1] in (s.home / AGENT).read_text()) and "launchctl bootout" in calls(s), s)
    check("the download is pinned and checked", "/resolve/9c9e9bb767d36a65fcccd58fa0174f3759fb89fd/" in calls(s) and "shasum -a 256" in calls(s), s)
    check("and it is not tried again", wait_for(lambda: (s.home / CHECKED).exists() and not (s.home / LOCK).exists()) and "now runs the new model" in (s.home / LOG).read_text(), s)
    check("the prompt was free meanwhile", s.screen().rstrip().endswith("%"), s)

    s = older_setup(); s.write(".fake/busy-bootstraps", "2"); new_terminal(s); s.wait("in the background")
    check("the switch gets through when launchd is still stopping the older server", wait_for(lambda: "now runs the new model" in (s.home / LOG).read_text(), 20)
          and (s.home / AGENT).exists() and not (s.home / OLDER_MODEL).exists(), s)

    s = older_setup(fake={"download-step": "2"}); new_terminal(s); s.wait("in the background")
    check("meant setup shows a running update and offers no second one", run(s, "is downloading in the background") and "update it" not in s.screen(), s)
    s.key("Enter"); new_terminal(s); time.sleep(1)
    check("a second terminal starts no second download", calls(s).count("--continue-at") == 2, s)

    s = older_setup(); s.write(".fake/download-fails", ""); new_terminal(s); s.wait("in the background")
    check("a failed download keeps the older model", wait_for(lambda: "The download failed" in (s.home / LOG).read_text()) and (s.home / OLDER_MODEL).exists()
          and OLDER_MODEL.rsplit("/", 1)[1] in (s.home / AGENT).read_text(), s)
    check("and a later terminal tries again", wait_for(lambda: not (s.home / LOCK).exists()) and not (s.home / CHECKED).exists(), s)

    s = older_setup(); s.write(".fake/bad-sha256", ""); new_terminal(s); s.wait("in the background")
    check("a file that is not the model is deleted and never started", wait_for(lambda: "not the model that was published" in (s.home / LOG).read_text())
          and not (s.home / MODEL).exists() and not (s.home / (MODEL + ".part")).exists() and (s.home / OLDER_MODEL).exists(), s)

    s = older_setup(); s.write(".fake/new-model-never-starts", ""); s.enter("export MEANT_SETUP_START_SECONDS=3"); new_terminal(s); s.wait("in the background")
    check("if the server does not answer with the new file, the older one runs again", wait_for(lambda: "the older one runs again" in (s.home / LOG).read_text(), 20)
          and (s.home / OLDER_MODEL).exists() and OLDER_MODEL.rsplit("/", 1)[1] in (s.home / AGENT).read_text() and not (s.home / MODEL).exists(), s)
    check("and it stops trying by itself", (s.home / CHECKED).exists(), s)
    (s.home / ".fake/new-model-never-starts").unlink()
    check("meant setup then offers the update", run(s, "A newer version of the model is out") and "update it" in s.screen(), s)
    s.key("Enter"); time.sleep(0.4); check("Enter leaves the older file", (s.home / OLDER_MODEL).exists() and not (s.home / MODEL).exists(), s)
    run(s, "update it"); s.type("u")
    check("u switches to the new file and deletes the older one", s.wait("Deleted the older model file", 15) and (s.home / MODEL).exists() and not (s.home / OLDER_MODEL).exists(), s)
    check("and the agent runs the new file", MODEL.rsplit("/", 1)[1] in (s.home / AGENT).read_text(), s)

    s = older_setup(); (s.home / CHECKED).write_text("0.0.0\n"); s.write(".fake/download-fails", "")
    run(s, "update it"); s.type("u")
    check("a failed update with u keeps the older file and its agent", s.wait("The download failed") and (s.home / OLDER_MODEL).exists() and (s.home / AGENT).exists(), s)
    run(s, "remove it"); s.type("r")
    check("r removes an older model file too", s.wait("Deleted the model file") and not (s.home / OLDER_MODEL).exists(), s)


def test_from_settings():
    s = shell(); s.enter("meant settings"); s.wait("Esc cancel")
    s.key("Right", "Down", "Down", "Down", "Down", "Down")
    check("the settings have a row for the trained model", s.wait("❯ Trained model") and "Not set up" in s.screen() and "Enter open setup" in s.screen(), s)
    s.type("r"); s.key("Left", "Right"); time.sleep(0.3); check("which no key changes", "Not set up" in s.screen() and "Not set up  changed" not in s.screen(), s)
    s.key("Enter"); check("Enter on it makes the offer", s.wait(QUESTION) and "Set up meant.sh" in s.screen(), s)
    s.key("Enter"); check("which sets the model up", s.wait("Ready.", 15) and s.wait("Press any key to go back"), s)
    s.key("Space"); check("and a key goes back to the settings", s.wait("❯ Trained model") and "On" in s.screen() and "Ready." not in s.screen(), s)
    check("with the unsaved change still there", "‹ only when asked ›  changed" in s.screen() and "automatic" not in (s.home / CONFIG).read_text(), s)
    s.key("Enter"); s.wait("remove it"); s.type("o"); s.wait("asks fm again"); s.key("Space")
    check("Enter on it again can turn the model off", s.wait("Not set up") and not (s.home / AGENT).exists(), s)
    s.key("Up", "Enter"); check("and saving still works afterward", s.wait("Saved") and "automatic = off" in (s.home / CONFIG).read_text(), s)
    s.enter("echo typed normally"); check("and so does the terminal", s.wait("\ntyped normally"), s)


def test_problems():
    for name, fake, tools, message in (
        ("a taken port", {"port-taken": ""}, None, "already using port 8766"),
        ("a failed download", {"download-fails": ""}, None, "The download failed. curl: (22)"),
        ("a download that is not the model", {"bad-sha256": ""}, None, "not the model that was published"),
        ("a server that never starts", {"server-never-starts": ""}, None, None),
        ("a failed brew install", {"brew-fails": ""}, ("sysctl", "df", "curl", "shasum", "launchctl", "brew"), "could not install llama.cpp"),
    ):
        s = shell(fake=fake, **({"tools": tools} if tools else {}))
        run(s); s.key("Enter")
        if message is None:
            # Waiting 90 seconds for the server would slow the test, so stop it.
            s.wait("Starting the model", 15); s.key("C-c"); message = "Stopped while the model was starting"
        check(f"{name} is explained", s.wait(message, 15) and "to try again" in s.screen(), s)
        check("and leaves no agent and no config", not (s.home / AGENT).exists() and not (s.home / CONFIG).exists(), s)
        s.enter("echo still works"); check("and the terminal works afterward", s.wait("\nstill works"), s)
        if "bad-sha256" in fake:
            check("and the bad file is deleted", not (s.home / (MODEL + ".part")).exists() and not (s.home / MODEL).exists(), s)

    s = shell(fake={"download-step": "1.5"}); run(s); s.key("Enter")
    check("the download shows how far it is", s.wait("of 2.7 GB", 10), s)
    s.key("C-c"); check("Ctrl-C stops it and keeps the part", s.wait("The part that was downloaded is kept") and (s.home / (MODEL + ".part")).exists(), s)
    (s.home / ".fake/download-step").write_text("0.1")
    run(s); s.key("Enter")
    check("the next try finishes", s.wait("Ready.", 15) and "--continue-at -" in calls(s), s)

    s = shell(fake={"memory": "8589934592"}); s.enter("meant setup")
    check("a Mac with 8 GB is warned and defaults to no", s.wait("Enter  No. Keep") and "This Mac has 8 GB of memory" in s.screen(), s)
    s.key("Enter"); check("so Enter changes nothing there", s.wait("Nothing was changed") and changed_nothing(s), s)

    s = shell(tools=("sysctl", "df", "curl", "shasum", "launchctl")); s.enter("meant setup")
    check("without Homebrew it says how to get it", s.wait("brew.sh") and QUESTION not in s.screen(), s)

    s = shell(); tmux("resize-window", "-x", "60", "-y", "30"); time.sleep(1.2); s.enter("meant setup")
    check("a narrow window still shows the whole offer", s.wait(QUESTION) and "180 of 200 right" in s.screen() and "━" not in s.screen(), s)
    s.key("Enter"); check("and sets it up", s.wait("Ready.", 15), s)
    tmux("kill-server")


if __name__ == "__main__":
    test_first_terminal()
    test_meant_setup()
    test_update()
    test_from_settings()
    test_problems()
    print(f"\n{len(failures)} failed" if failures else "\nall passed")
    sys.exit(1 if failures else 0)
