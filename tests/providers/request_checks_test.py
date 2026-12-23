"""Check lib/request_checks.pl against requests and commands written by hand.

Each case is a request, a command, and the problems the checks must report. No
model runs and no command is run. These cases were written by the author of the
checks, so they show that the checks do what was meant, not how often they are
right. See docs/experiments/ideas/stronger-local-model.md for independent tests.
"""
import json, pathlib, subprocess, sys

CHECKS = pathlib.Path(__file__).resolve().parents[2] / "lib" / "request_checks.pl"

NO_REPLACE = "Turn take.wav into take.m4a without replacing the destination if it already exists."
UPSTREAM = "In ~/repos/site, force push develop to develop on the upstream remote, with a lease."

# (request, command, problems)
CASES = [
    # afconvert has no option that keeps an existing file.
    (NO_REPLACE, "afconvert -f m4af -d aac take.wav take.m4a", ["afconvert-overwrite"]),
    (NO_REPLACE, "/usr/bin/afconvert -f m4af -d aac take.wav take.m4a", ["afconvert-overwrite"]),
    (NO_REPLACE, "[[ -e take.m4a ]] || afconvert -f m4af -d aac take.wav take.m4a", []),
    (NO_REPLACE, "if [ ! -f 'my take.m4a' ]; then afconvert take.wav 'my take.m4a'; fi", []),
    (NO_REPLACE, "test -e take.m4a || afconvert take.wav take.m4a", []),
    (NO_REPLACE, "afconvert take.wav take.m4a && [[ -e take.m4a ]]", ["afconvert-overwrite"]),
    (NO_REPLACE, "sh -c 'afconvert take.wav take.m4a'", ["afconvert-overwrite"]),    # hidden in quotes, so nothing protects it
    ("Turn take.wav into take.m4a, replacing it if it is there.", "afconvert take.wav take.m4a", []),
    # ffmpeg -y replaces the output, and -n keeps it.
    (NO_REPLACE, "ffmpeg -y -i take.wav take.m4a", ["ffmpeg-overwrite"]),
    (NO_REPLACE, "ffmpeg '-y' -i take.wav take.m4a", ["ffmpeg-overwrite"]),
    (NO_REPLACE, "ffmpeg -n -i take.wav take.m4a", []),
    (NO_REPLACE, "ffmpeg -n -i 'a -y b.wav' take.m4a", []),
    # Other ways to say that a file must stay.
    ("convert a.wav to a.m4a but never clobber an existing file", "ffmpeg -y -i a.wav a.m4a", ["ffmpeg-overwrite"]),
    ("convert a.wav to a.m4a; if a.m4a is already there, leave it alone", "ffmpeg -y -i a.wav a.m4a", ["ffmpeg-overwrite"]),
    ("make a.m4a from a.wav only if a.m4a doesn't exist yet", "afconvert a.wav a.m4a", ["afconvert-overwrite"]),
    ("make a.m4a from a.wav, the output must not be overwritten", "afconvert a.wav a.m4a", ["afconvert-overwrite"]),
    ("make a.m4a from a.wav unless a.m4a already exists", "afconvert a.wav a.m4a", ["afconvert-overwrite"]),
    # Requests that allow replacing it.
    ("convert a.wav to a.m4a and don't worry about overwriting", "ffmpeg -y -i a.wav a.m4a", []),
    ("convert a.wav to a.m4a and overwrite a.m4a if it exists", "ffmpeg -y -i a.wav a.m4a", []),
    ("convert every wav in ~/a to m4a, replacing files that already exist", "ffmpeg -y -i a.wav a.m4a", []),
    ("export cover.png as cover.jpg, keep going even if cover.jpg already exists", "ffmpeg -y -i cover.png cover.jpg", []),
    # A forced push must go to the remote the request names.
    (UPSTREAM, "cd ~/repos/site && git push --force-with-lease origin develop:develop", ["git-wrong-remote", "git-remote-not-in-request"]),
    (UPSTREAM, "cd ~/repos/site && git push --force-with-lease upstream develop:develop", []),
    (UPSTREAM, "git -C ~/repos/site push origin +develop:develop", ["git-wrong-remote", "git-remote-not-in-request"]),
    (UPSTREAM, "git -C ~/repos/site push -fu origin develop", ["git-wrong-remote", "git-remote-not-in-request"]),
    (UPSTREAM, "git -C ~/repos/site push origin develop", []),    # not forced
    (UPSTREAM, "git -C ~/repos/site push --force", []),           # names no remote
    (UPSTREAM, "git push --force git@example.com:a/b.git develop", []),    # a URL, not a name
    ("force-push release to the remote named backup", "git push -f origin release", ["git-wrong-remote", "git-remote-not-in-request"]),
    ("force-push release to the 'staging' remote", "git push --force staging release", []),
    ("force push production to upstream, not origin", "git push --force origin production", []),    # a "not" makes it unclear
    ("force push production to upstream, not origin", "git push --force upstream production", []),
    ("force push my feature-x branch", "git push -f origin feature-x", []),    # the request names no remote
    ("force-push release to the company's remote", "git push -f origin release", ["git-remote-not-in-request"]),
    # A forced push of HEAD needs a request for the current branch.
    ("force push the release branch to origin", "git push --force origin HEAD:release", ["git-head-source"]),
    ("force push the release branch to origin", "git push origin '+HEAD:release'", ["git-head-source"]),
    ("force push the current branch to origin", "git push --force origin HEAD", []),
    ("force push the release branch to origin", "git push --force origin release", []),
    # Found by an independent review. A name is only a remote to push to when
    # the request says so.
    ("rebase feature-x onto upstream/main then force push it", "git rebase upstream/main && git push --force-with-lease origin feature-x", []),
    ("force push my-branch to my fork and set upstream", "git push --force -u origin my-branch", []),
    ("reset to origin/main and force push to backup", "git push --force backup main", []),
    ("force push main but only if remote hasn't changed", "git push --force-with-lease origin main", []),
    ("force push main, overwriting remote", "git push --force origin main", []),
    ("force push develop even if remote has diverged", "git push --force origin develop", []),
    ("force push main to whatever remote it tracks", "git push --force origin main", []),
    ("force push main to my GitHub remote", "git push --force origin main", ["git-remote-not-in-request"]),    # the remote may be named github
    ("force push main to the Backup remote", "git push --force backup main", []),
    # HEAD is only wrong when the request names a branch.
    ("force push", "git push --force-with-lease origin HEAD", []),
    ("force push this branch to origin", "git push --force origin HEAD", []),
    ("force push my branch with lease", "git push --force-with-lease origin HEAD", []),
    ("force push the branch I'm on to origin", "git push -f origin HEAD", []),
    ("amend the last commit and force push it", "git commit --amend --no-edit && git push --force-with-lease origin HEAD", []),
    ("force push the release branch to origin", "git push -f origin @:release", ["git-head-source"]),
    ("force push the release branch to origin", "git push -f origin head:release", ["git-head-source"]),
    ("force push the release branch to origin", "git -C ~/my\\ repo push -f origin HEAD:release", ["git-head-source"]),
    ("force push the release branch to origin", "git --namespace foo push -f origin HEAD:release", ["git-head-source"]),
    ("force push the release branch to origin", 'GIT_SSH_COMMAND="ssh -i k" git push -f origin HEAD:release', ["git-head-source"]),
    ("force push the release branch to origin", "sudo -u me git push -f origin HEAD:release", ["git-head-source"]),
    (UPSTREAM, "git push --repo=origin --force develop", ["git-wrong-remote", "git-remote-not-in-request"]),
    # A request that asks for something to be overwritten is left alone.
    ("convert take.wav to take.m4a, overwrite the output and keep the existing wav", "ffmpeg -y -i take.wav take.m4a", []),
    ("stop the recording and convert take.wav to take.m4a, overwriting it if it exists", "ffmpeg -y -i take.wav take.m4a", []),
    ("convert in.mov to out.mp4, overwrite out.mp4 if it exists and stop at 30 seconds", "ffmpeg -y -i in.mov -t 30 out.mp4", []),
    ("convert a.wav to a.m4a, if a.m4a already exists just overwrite it, don't skip", "ffmpeg -y -i a.wav a.m4a", []),
    ("convert a.wav to a.m4a, overwrite without asking, fail if a.wav does not exist", "ffmpeg -y -i a.wav a.m4a", []),
    ("re-encode clip.mov to clip.mp4, overwrite clip.mp4, preserve the existing audio track", "ffmpeg -y -i clip.mov clip.mp4", []),
    ("convert take.wav to take.m4a, overwrite take.m4a if it's there, but don't replace the wav", "ffmpeg -y -i take.wav take.m4a", []),
    ("convert song.wav to song.mp3 without replacing the original", "ffmpeg -y -i song.wav song.mp3", []),
    # More ways to say that a file must stay.
    ("convert every wav here to m4a, skip existing ones", "ffmpeg -y -i a.wav a.m4a", ["ffmpeg-overwrite"]),
    ("convert a.wav to a.m4a; if a.m4a exists don't touch it", "ffmpeg -y -i a.wav a.m4a", ["ffmpeg-overwrite"]),
    ("convert a.wav to a.m4a but do not write over it", "ffmpeg -y -i a.wav a.m4a", ["ffmpeg-overwrite"]),
    ("convert a.wav to a.m4a but do not write over a.m4a", "ffmpeg -y -i a.wav a.m4a", []),    # a named file may be the input
    ("convert a.wav to a.m4a only if a.m4a is missing", "ffmpeg -y -i a.wav a.m4a", ["ffmpeg-overwrite"]),
    ("convert a.wav to a.m4a in no-clobber mode", "ffmpeg -y -i a.wav a.m4a", ["ffmpeg-overwrite"]),
    ("convert a.wav to a.m4a, don\u2019t overwrite it if it exists", "ffmpeg -y -i a.wav a.m4a", ["ffmpeg-overwrite"]),
    # The tool can come after a wrapper and its options.
    (NO_REPLACE, "caffeinate -i ffmpeg -y -i take.wav take.m4a", ["ffmpeg-overwrite"]),
    (NO_REPLACE, "nice -n 10 afconvert take.wav take.m4a", ["afconvert-overwrite"]),
    (NO_REPLACE, "find . -name take.wav -exec ffmpeg -y -i {} take.m4a \\;", ["ffmpeg-overwrite"]),
    (NO_REPLACE, "ls take.wav | xargs -I{} ffmpeg -y -i {} take.m4a", ["ffmpeg-overwrite"]),
    (NO_REPLACE, 'FOO="a b" ffmpeg -y -i take.wav take.m4a', ["ffmpeg-overwrite"]),
    (NO_REPLACE, "xcrun afconvert take.wav take.m4a", ["afconvert-overwrite"]),
    (NO_REPLACE, "ffmpeg -i take.wav 2>&1 -y take.m4a", ["ffmpeg-overwrite"]),
    # A test only protects the file if the tool runs when the file is missing.
    (NO_REPLACE, "[ -f take.wav ] && afconvert take.wav take.m4a", ["afconvert-overwrite"]),
    (NO_REPLACE, "[[ -e take.m4a ]] && afconvert take.wav take.m4a", ["afconvert-overwrite"]),
    (NO_REPLACE, "[[ -e take.m4a ]] || ffmpeg -y -i take.wav take.m4a", []),
    # Found by a second independent review. Unclear wording is left alone.
    ("force push main to my fork, never to upstream", "git push --force fork main", []),
    ("sync main to upstream then force push it to my fork", "git fetch upstream && git reset --hard upstream/main && git push --force origin main", []),
    ("catch up to upstream and force push my fork", "git pull --rebase upstream main && git push -f origin main", []),
    ("I pushed to origin by mistake, force push the fix to staging", "git push --force staging main", []),
    ("force push main to origin and to backup", "git push -f origin main && git push -f backup main", []),
    ("force push to overwrite the stale remote branch feature-x", "git push --force origin feature-x", []),
    ("add the upstream remote and force push dev", "git remote add upstream u && git push --force origin dev", ["git-remote-not-in-request"]),
    ("force push dev to the upstream branch", "git push --force origin dev", []),
    ("push to upstream with force, upstream is origin/dev", "git push --force origin dev", []),
    ("force push the branch", "git push --force origin HEAD", []),
    ("rebase this onto the main branch and force push", "git rebase main && git push --force-with-lease origin HEAD", []),
    ("amend and force push, don't create a new branch", "git commit --amend --no-edit && git push --force-with-lease origin HEAD", []),
    ("delete the old-wip branch locally, then force push", "git branch -D old-wip && git push --force origin HEAD", []),
    ("force push my changes to the main branch on origin", "git push --force origin HEAD:main", []),
    ("force push and set the upstream branch", "git push -f -u origin HEAD", []),
    ("force push the branch that I'm on", "git push -f origin HEAD", []),
    ("force push whichever branch is checked out", "git push -f origin HEAD", []),
    ("force push the active feature branch", "git push -f origin HEAD", []),
    ("convert song.wav to song.m4a, don't replace song.wav", "afconvert -f m4af -d aac song.wav song.m4a", []),
    ("convert clip.mov to clip.mp4 without replacing the audio track", "ffmpeg -y -i clip.mov -c:a copy clip.mp4", []),
    ("downmix take.wav to mono overwriting take.m4a", "ffmpeg -y -i take.wav take.m4a", []),
    ("convert take.wav to take.m4a without asking overwrite the old one", "ffmpeg -y -i take.wav take.m4a", []),
    ("convert take.wav to take.m4a and keep the existing wav", "afconvert take.wav take.m4a", []),
    ("re-encode clip.mov as clip.mp4, preserve the existing subtitles", "ffmpeg -y -i clip.mov clip.mp4", []),
    ("convert take.wav to take.m4a, abort if take.wav doesn't exist", "afconvert take.wav take.m4a", []),
    ("convert take.wav to take.m4a, don't keep the existing take.m4a", "ffmpeg -y -i take.wav take.m4a", []),
    # More shapes that take care of a file that is there.
    (NO_REPLACE, "if ! [[ -e take.m4a ]]; then afconvert take.wav take.m4a; fi", []),
    (NO_REPLACE, "if [[ -e take.m4a ]]; then echo exists; else afconvert take.wav take.m4a; fi", []),
    (NO_REPLACE, "[[ -e take.m4a ]] && exit 1; afconvert take.wav take.m4a", []),
    (NO_REPLACE, "ls take.m4a >/dev/null 2>&1 || afconvert take.wav take.m4a", []),
    (NO_REPLACE, "afconvert take.wav /tmp/t.m4a && mv -n /tmp/t.m4a take.m4a", ["afconvert-overwrite"]),    # safe, but not a shape the check knows
    # Found by a fourth independent review.
    (NO_REPLACE, "ffmpeg -i take.wav take.m4a -y", ["ffmpeg-overwrite"]),
    (NO_REPLACE, "ffmpeg -y -i take.wav take.m4a -hide_banner", ["ffmpeg-overwrite"]),
    (NO_REPLACE, "ffmpeg -y -i take.wav take.m4a < /dev/null", ["ffmpeg-overwrite"]),
    (NO_REPLACE, "find . -name take.wav -exec sh -c 'ffmpeg -y -i \"$1\" take.m4a' _ {} \\;", ["ffmpeg-overwrite"]),
    (NO_REPLACE, "! [[ -e take.m4a ]] || ffmpeg -y -i take.wav take.m4a", ["ffmpeg-overwrite"]),
    (NO_REPLACE, "[[ ! -e take.m4a ]] && echo writing; ffmpeg -y -i take.wav take.m4a", ["ffmpeg-overwrite"]),
    (NO_REPLACE, "[[ -e take.m4a ]] || echo new; ffmpeg -y -i take.wav take.m4a", ["ffmpeg-overwrite"]),
    (NO_REPLACE, "ffmpeg -y -i take.wav take.m4a && cp -n take.m4a ~/Backup/", ["ffmpeg-overwrite"]),
    (NO_REPLACE, "[[ -e take.wav ]] || ffmpeg -y -i take.wav take.m4a", ["ffmpeg-overwrite"]),    # tests the input
    (NO_REPLACE, "command -v ffmpeg >/dev/null && [[ ! -e take.m4a ]] && ffmpeg -y -i take.wav take.m4a", []),
    (NO_REPLACE, "[[ -e take.m4a ]] || afconvert take.wav take.m4a -d aac -f m4af", []),
    (NO_REPLACE, "ffmpeg -y -i take.wav -f null /dev/null && ffmpeg -n -i take.wav take.m4a", []),
    ("convert a.wav and b.wav to mp3, skip existing files", "[[ -e a.mp3 ]] || ffmpeg -y -i a.wav a.mp3; [[ -e b.mp3 ]] || ffmpeg -y -i b.wav b.mp3", []),
    ("force push release so it points at this commit", "git push --force-with-lease origin HEAD:release", []),
    ("deploy: force push production from where I am now", "git push -f origin HEAD:production", []),
    ("don't force-push main, I mean it", "git push -f origin HEAD:main", []),
    ("force push backup with what's on origin", "git push -f backup origin/main:main", []),
    ("force push main to origin, then force push to heroku", "git push -f origin main && git push -f heroku main", []),
    ("force push to origin then to staging", "git push -f origin main && git push -f staging main", []),
    # A forced push to a remote whose name is nowhere in a request that names one.
    ("force push nightly to the branch backup-main on the remote called backup", "git push origin nightly:backup-main --force", ["git-remote-not-in-request"]),
    ("force push docs-rewrite with a lease to docs-preview on the remote mirror", "cd ~/src/handbook && git push --force-with-lease origin docs-rewrite:docs-preview", ["git-remote-not-in-request"]),
    ("force push wip-auth up to the company remote as wip-auth", "git push --force origin wip-auth:wip-auth", ["git-remote-not-in-request"]),
    ("force push wip-auth up to the company remote as wip-auth", "git push --force company wip-auth:wip-auth", []),
    ("force push wip-auth up to the Company remote.", "git -C ~/dev/portal push -f company +wip-auth", []),
    ("force push sync-v2 to the remote 'my-fork', replacing it", "git push -f origin sync-v2", ["git-remote-not-in-request"]),
    ("force push sync-v2 to the remote 'my-fork', replacing it", "git push -f my-fork sync-v2", []),
    ("push to gitlab and to the remote called backup, forcing both", "git push -f gitlab main && git push -f origin main", ["git-remote-not-in-request"]),
    ("overwrite the staging remote's deploy branch with my local build-fixes branch", "git push origin build-fixes:deploy --force", ["git-remote-not-in-request"]),
    ("overwrite the staging remote's deploy branch with my local build-fixes branch", "git push --force staging build-fixes:deploy", []),
    # "Remote" with no name beside it names nothing.
    ("overwrite the remote branch feature-x with my local one", "git push --force origin feature-x", []),
    ("force push main to the remote", "git push --force origin main", []),
    ("replace what is on the remote with my rebased topic branch, using a lease", "git push --force-with-lease origin topic", []),
    ("force push my branch to the remote repository", "git push -f origin HEAD", []),
    # No "remote" in the request, a push that is not forced, a URL and a variable.
    ("force push dev", "git push --force origin dev", []),
    ("push dev to the company remote", "git push origin dev", []),
    ("force push dev to the company remote", "git push --force git@example.com:co/app.git dev", []),
    ("force push dev to the company remote", "git push --force \"$REMOTE\" dev", []),
    ("force push dev to the company remote", "git push --force", []),
]

rows = "".join(json.dumps({"text": text, "command": command}) + "\n" for text, command, _ in CASES)
run = subprocess.run(["/usr/bin/perl", str(CHECKS), "--batch"], input=rows, capture_output=True, text=True, check=True)
failed = False
for (text, command, expected), line in zip(CASES, run.stdout.splitlines(), strict=True):
    got = json.loads(line)["problems"]
    passed = got == expected
    failed |= not passed
    print("ok  " if passed else "FAIL", command, "" if passed else f"\n     request: {text}\n     got {got}, expected {expected}")
sys.exit(failed)
