"""Generate the blind masking test set. All credentials are random or invented fakes."""
import random, json, string, base64, uuid, re, collections, sys
R = random.Random(730219)
U, L, N = string.ascii_uppercase, string.ascii_lowercase, string.digits
A = U + L + N
HX = "0123456789abcdef"
B32 = U + "234567"
def r(n, a=A): return "".join(R.choice(a) for _ in range(n))
def h(n): return r(n, HX)
def b64(n): return base64.b64encode(bytes(R.randrange(256) for _ in range(n))).decode()
def b64u(n): return base64.urlsafe_b64encode(bytes(R.randrange(256) for _ in range(n))).decode().rstrip("=")
def uid(): return str(uuid.UUID(int=R.getrandbits(128), version=4))
def j(o): return base64.urlsafe_b64encode(json.dumps(o, separators=(",", ":")).encode()).decode().rstrip("=")
rows = []; debat = []
def S(cat, text, vals, needed, d=0):
    vals = [vals] if isinstance(vals, str) else vals
    for i, v in enumerate(vals): text = text.replace("{%d}" % i, v)
    rows.append(dict(secret=True, category=cat, text=text, values=vals, needed=needed.split("|")))
    if d: debat.append(len(rows))
def H(cat, text, needed, d=0):
    rows.append(dict(secret=False, category=cat, text=text, values=[], needed=needed.split("|")))
    if d: debat.append(len(rows))

V = "vendor_token"
S(V, "clone github.com/larkspur/ingest over https using {0}", "ghp_" + r(36), "clone|https|github.com")
S(V, "set the origin remote to use {0} as the github login", "github_pat_" + r(22) + "_" + r(59), "set|origin|remote|github")
S(V, "list my gitlab projects with curl, private token is {0}", "glpat-" + r(20, A + "_-"), "list|gitlab|projects|curl")
S(V, "configure an aws profile called staging-ro with {0} and {1} in eu-west-1", ["AKIA" + r(16, B32), r(40, A + "/+")], "configure|aws|profile")
S(V, "post 'deploy finished' to #releases on slack via {0}", "xoxb-" + r(12, N) + "-" + r(13, N) + "-" + r(24), "post|slack")
S(V, "curl the stripe balance endpoint, sk is {0}", "sk_live_" + r(24), "curl|stripe|balance")
S(V, "export OPENAI_API_KEY={0} and then run python summarize.py", "sk-proj-" + r(74, A + "_-") + "T3BlbkFJ" + r(74, A + "_-"), "export|run|python")
S(V, "append {0} to .env.local as ANTHROPIC_API_KEY", "sk-ant-api03-" + r(93, A + "_-") + "AA", "append|.env")
S(V, "geocode '14 Harbour Lane, Cork' with google maps and key={0}", "AIzaSy" + r(33, A + "_-"), "geocode|google maps")
S(V, "does {0} still work? hit sendgrid's /v3/scopes and show me the status code", "SG." + b64u(16) + "." + b64u(32), "sendgrid|/v3/scopes|status code")
S(V, "get the last 20 sms messages from twilio for AC" + h(32) + " auth token {0}", h(32), "last|sms|messages|twilio")
S(V, "npm publish with {0} without writing it to my npmrc", "npm_" + r(36), "npm publish|without|npmrc")
S(V, "upload everything in dist/ to pypi using twine, {0}", "pypi-AgEIcHlwaS5vcmc" + r(150, A + "_-"), "upload|pypi|twine")
S(V, "log in to huggingface cli non interactively {0}", "hf_" + r(34, U + L), "log in|huggingface|cli")
S(V, "doctl auth init but pass {0} directly and name the context sandbox", "dop_v1_" + h(64), "doctl auth init|context")
S(V, "count the orders in our shopify store fernhollow with header X-Shopify-Access-Token {0}", "shpat_" + h(32), "count|orders|shopify|header")
S(V, "send a test email through mailgun domain mg.quillpost.io, user api:{0}", "key-" + h(32), "send|email|mailgun")
S(V, "check who this discord bot is: {0}", "MT" + r(22) + "." + r(6, A) + "." + r(38, A + "_-"), "discord|bot")
S(V, "telegram getUpdates for bot {0} and pretty print it", r(10, "123456789") + ":AA" + r(33, A + "_-"), "telegram|getUpdates|pretty print")
S(V, "databricks: list clusters on adb-5520.azuredatabricks.net, pat {0}", "dapi" + h(32), "databricks|list|clusters")
S(V, "query linear graphql for my open issues, Authorization: {0}", "lin_api_" + r(40), "linear|graphql|open|issues")
S(V, "fetch the notion page titled Roadmap, integration secret {0}, version 2022-06-28", "ntn_" + r(46), "fetch|notion|page")
S(V, "download all the frames of a figma file as png. {0} is my figma token", "figd_" + r(40, A + "_-"), "download|frames|figma|png")
S(V, "doppler run with {0} in front of node server.mjs", "dp.pt." + r(43), "doppler run|node")
S(V, "VAULT_TOKEN={0} vault kv get but only print the field db_url from kv/billing", "hvs." + r(95, A + "_-"), "vault kv get|only|field")
S(V, "write a terraform credentials block for app.terraform.io containing {0} into ~/.terraformrc", r(14) + ".atlasv1." + r(67), "write|terraform|credentials|block")
S(V, "export the grafana dashboard 'edge latency' as json from grafana.internal:3000, service account {0}", "glsa_" + r(32) + "_" + h(8), "export|grafana|dashboard|json")
S(V, "create a new sentry release for org pebble from HEAD, auth {0}", "sntrys_" + j({"iat": 1731000000, "url": "https://sentry.io", "org": "pebble"}) + "_" + r(43), "create|sentry|release|HEAD")
S(V, "fly deploy from CI, remote builder only, access token {0}", "fm2_" + b64(96), "fly deploy|remote|builder")
S(V, "docker login as rowanfk reading {0} from stdin", "dckr_pat_" + r(27, A + "_-"), "docker login|stdin")
S(V, "run the replicate model stability-ai/sdxl with prompt 'a red kite' and {0}", "r8_" + r(37), "run|replicate|model|prompt")
S(V, "ask groq's llama model to explain an error, bearer {0}, stream the answer", "gsk_" + r(52), "groq|llama|model|stream")
S(V, "tailscale up unattended with {0} and advertise 10.40.0.0/16", "tskey-auth-" + r(17) + "-" + r(32), "tailscale up|advertise")
S(V, "netlify prod deploy of ./build, {0}", "nfp_" + r(36), "netlify|prod|deploy")
S(V, "pull all airtable records from base app" + r(14) + " table Inventory {0} save to inventory.json", "pat" + r(14) + "." + h(64), "airtable|records|save|.json")

G = "generic_key"
S(G, "curl https://api.tidewatch.dev/v2/stations with api key {0}", h(32), "curl|api key")
S(G, "add a header x-auth: {0} to a GET on localhost:9090/metrics", r(40), "header|GET")
S(G, "{0} <- put that in the macos keychain under service meridian-sync", b64(24), "keychain|service|macos")
S(G, "sign payload.json with hmac sha256, key {0}, hex output", h(64), "sign|.json|hmac sha256|hex")
S(G, "replace the old licence {0} in config/app.toml with an empty string", "-".join(r(5, U + N) for _ in range(5)), "replace|.toml|empty string", 1)
S(G, "encrypt backup.tar with openssl aes-256-cbc -K {0} -iv {1}", [h(64), h(32)], "encrypt|openssl|aes-256-cbc|-K|-iv", 1)
S(G, "what does https://hooks.brindle.app/status?token={0}&verbose=1 return, headers only", r(28), "headers only|https")
S(G, "set github actions secret SIGNING_KEY to {0} in repo otterly/core", b64(32), "set|github actions|secret|repo")
S(G, "wget the nightly build from builds.kestrelsoft.net, they gave us client_secret={0}", r(32, A + "~._-").replace("..", "a."), "wget")
S(G, "start redis-server requiring {0} for auth on port 6390", r(22), "start|redis-server|auth|port")
S(G, "try {0} against the weather service at wx.polarnode.com/api/now", uid(), "against|service", 1)
S(G, "grep -r {0} . because I think our internal key got committed", r(36, L + N), "grep -r")
S(G, "kubectl create secret generic relay-creds from literal apikey={0} in namespace edge", r(48), "kubectl create secret generic|from literal|namespace")
S(G, "POST {0} as the bearer to auth.copperline.io/introspect", j({"alg": "HS256", "typ": "JWT"}) + "." + j({"sub": "48812", "iss": "copperline", "exp": 1790000000}) + "." + b64u(32), "POST|bearer")
S(G, "remove {0} from git history everywhere", r(44, A + "_-").strip("-_") , "remove|git|history|everywhere")
S(G, "helm upgrade relay ./chart and override ingest.writeKey to {0}", r(26, L + N), "helm upgrade|override")
S(G, "use jq to set .auth.key to \"{0}\" inside settings.json in place", r(8, U + N) + "." + r(32), "jq|set|.json|in place")
S(G, "curl -u {0}: https://api.marlowpay.test/charges limit 5", r(30), "curl -u|limit")
S(G, "pipe {0} into pbcopy without it ending up in zsh history", h(40), "pipe|pbcopy|without|history")
S(G, "wrangler secret put EDGE_SALT, value should be {0}", b64u(48), "wrangler secret put")

P = "password"
S(P, "ssh into 10.0.4.17 as marta with password Wobble!Crane88", "Wobble!Crane88", "ssh|password")
S(P, "zip the invoices folder and protect it with hazelnut", "hazelnut", "zip|folder|protect")
S(P, "my sudo pw is trombone7, restart nginx with it", "trombone7", "sudo|restart|nginx")
S(P, "connect to postgres on db2.local, user reporting, pass: f1shAndCh1ps$", "f1shAndCh1ps$", "connect|postgres|user")
S(P, "create a mysql user gloria identified by 'Quartz_Monday_19'", "Quartz_Monday_19", "create|mysql|user")
S(P, "unlock vault.kdbx, the passphrase is purple otters dance quietly", "purple otters dance quietly", "unlock|.kdbx")
S(P, "unrar season2.rar it wants a password, try letmein2024", "letmein2024", "unrar|password|.rar")
S(P, "mount //nas/media on ~/mnt/media as guestuser, login secret Bramble#42", "Bramble#42", "mount|//")
S(P, "generate an ed25519 ssh key for the deploy box, passphrase should be copper kettle sunrise", "copper kettle sunrise", "generate|ed25519|ssh key|passphrase")
S(P, "join wifi Birchwood-5G from the terminal, the code on the router says kd83hhw2qp", "kd83hhw2qp", "join|wifi")
S(P, "encrypt taxes.pdf with qpdf so you need marmalade to open it", "marmalade", "encrypt|.pdf|qpdf")
S(P, "rsync ./site to web@203.0.113.9:/srv/www, when it prompts answer Tr4ct0r-Beam", "Tr4ct0r-Beam", "rsync")
S(P, "change the password for local account jules from winter to 9Lanterns&Fog", ["winter", "9Lanterns&Fog"], "change|password|local|account")
S(P, "gpg symmetric encrypt notes.md using the phrase 'nobody expects the stapler'", "nobody expects the stapler", "gpg|symmetric|encrypt|.md")
S(P, "log into the ftp at files.oldmill.org, username is archive and the password's just banana", "banana", "log into|ftp")
S(P, "htpasswd entry for nadia / Sesame..Street5 in /etc/nginx/.htpasswd", "Sesame..Street5", "htpasswd|entry")
S(P, "open a mongo shell on mongo-a:27017 as root using hunter*Valley", "hunter*Valley", "open|mongo|shell")
S(P, "import cert.p12 into my login keychain, export password was Pa55-the-salt", "Pa55-the-salt", "import|.p12|login keychain")
S(P, "curl basic auth admin:g0ldf1nch https://router.lan/backup.cfg and save it", "g0ldf1nch", "curl|basic auth|save")
S(P, "dump the crm database from mariadb with -ucrm -pVelvetHammer3 gzip the result", "VelvetHammer3", "dump|database|mariadb|gzip|-p", 1)
S(P, "extract the 7z archive contracts.7z, Simon said the magic word is aardvark", "aardvark", "extract|.7z")
S(P, "set a redis password of mango-Tango-11 at runtime without a restart", "mango-Tango-11", "set|redis|password|at runtime|without")
S(P, "sshpass -p 'Ice cream @ 5pm' scp report.csv to ops@198.51.100.23:/tmp", "Ice cream @ 5pm", "sshpass -p|scp|.csv")
S(P, "create encrypted dmg of ~/Clients 500mb, people will type lighthouse keeper to open it", "lighthouse keeper", "create|encrypted|dmg|mb")
S(P, "decrypt db.sql.enc with openssl pbkdf2, pwd=Zephyr%Nine%Nine", "Zephyr%Nine%Nine", "decrypt|.enc|openssl|pbkdf2")
S(P, "add linux user kiosk whose initial password will be changeme", "changeme", "add|linux|user|password", 1)
S(P, "psql as app_rw on port 5433, credentials app_rw / tall-ship-and-a-star", "tall-ship-and-a-star", "psql|port")
S(P, "unlock the luks volume /dev/sdb2 (correct pony charger paperclip) and map it as data", "correct pony charger paperclip", "unlock|luks|volume|map")
S(P, "turn off the passcode on scan.pdf, it's currently 480913", "480913", "turn off|passcode|.pdf")
S(P, "docker login registry.hollowoak.net -u ci and then type in Gr@nite_Lake", "Gr@nite_Lake", "docker login|-u")
S(P, "smbclient list shares on fileserver01, I'm DOMAIN\\pete and I get in with Saturday", "Saturday", "smbclient|list|shares")
S(P, "keytool: print entries in release.jks, storepass is kittens, keypass is m1ttens", ["kittens", "m1ttens"], "keytool|entries|.jks|storepass")
S(P, "run ansible-playbook site.yml limit web, become pass = Ol1ve^Branch", "Ol1ve^Branch", "ansible-playbook|.yml|limit|become")
S(P, "unlock my login keychain from this ssh session, same one as always: rainy tuesday", "rainy tuesday", "unlock|login keychain")
S(P, "restic snapshots for /Volumes/Backup/restic, repo opens with thimble-9-orchard", "thimble-9-orchard", "restic snapshots|repo")

O = "other_secret"
S(O, "pg_dump postgres://ledger:{0}@pg.fernway.io:5432/ledger only the schema", r(18), "pg_dump|only|schema|postgres://")
S(O, "mongosh mongodb+srv://svc_mail:{0}@cluster0.q8zk1.mongodb.net/mail and count docs in outbox", "Pl0verNest" + r(6), "mongosh|count|docs|mongodb+srv://")
S(O, "celery worker with broker amqp://jobs:{0}@rabbit:5672/prod and concurrency 4", r(14, L + N), "celery|worker|broker|concurrency|amqp://")
S(O, "write this to ~/.ssh/id_bastion and chmod 600 it: {0}", "-----BEGIN OPENSSH PRIVATE KEY----- b3BlbnNzaC1rZXktdjEAAAAA" + b64(150) + " -----END OPENSSH PRIVATE KEY-----", "write|~/.ssh|chmod 600")
S(O, "what's the current 6 digit code for totp seed {0}", r(32, B32), "current|digit|code|totp")
S(O, "save my github recovery codes {0} {1} {2} to codes.txt readable only by me", [h(5) + "-" + h(5) for _ in range(3)], "save|.txt|readable only by me")
S(O, "curl https://portal.saltmarsh.edu/grades with cookie JSESSIONID={0}", r(32, "0123456789ABCDEF"), "curl|cookie")
S(O, "send a hello message to https://hooks.slack.com/services/{0}", "T" + r(8, U + N) + "/B" + r(10, U + N) + "/" + r(24), "send|message|hooks.slack.com", 1)
S(O, "test the discord webhook https://discord.com/api/webhooks/{0} with some text", r(19, "123456789") + "/" + r(68, A + "_-"), "discord|webhook|text", 1)
S(O, "add wireguard peer config, PrivateKey = {0}, address 10.9.0.4/32", b64(32), "add|wireguard|PrivateKey|address")

# harmless
Q = "ordinary"
for t, n, *d in [
 ("undo my last commit but keep the changes staged", "undo|last commit|keep|staged"),
 ("show which commits are on release/4.2 that aren't on main", "commits|aren't on"),
 ("delete the local branch fix-login-redirect", "delete|local|branch"),
 ("who last touched line 88 of src/router.ts", "who|last|line"),
 ("squash the last 3 commits into one", "squash|last|commits"),
 ("stash only the untracked files with the message wip parser", "stash|only|untracked|message"),
 ("cherry pick the tip of hotfix/currency onto this branch without committing", "cherry pick|tip|without committing"),
 ("list tags sorted by date newest first", "list|tags|sorted|date|newest first"),
 ("find files over 200MB in my home directory", "find|files|over|MB|home directory"),
 ("rename every .jpeg in this folder to .jpg", "rename|.jpeg|.jpg|folder"),
 ("delete all node_modules folders below ~/Projects", "delete|node_modules|folders|below"),
 ("copy report-final.docx to the Desktop and keep its timestamps", "copy|.docx|Desktop|keep|timestamps"),
 ("which files changed in the last 2 hours under /var/log", "files|changed|last|hours|under"),
 ("make scripts/bootstrap.sh executable for everyone", "executable|everyone|.sh"),
 ("symlink ~/dotfiles/zshrc to ~/.zshrc, overwrite if there", "symlink|overwrite"),
 ("show the 10 largest directories here, human readable", "largest|directories|human readable"),
 ("count lines of go code excluding vendor", "count|lines|go|excluding"),
 ("print the third column of sales.csv", "print|third|column|.csv"),
 ("replace tabs with 4 spaces in Makefile.inc", "replace|tabs|spaces"),
 ("remove duplicate lines from emails.txt without sorting", "remove|duplicate|lines|without sorting"),
 ("sum the numbers in the second column of usage.tsv", "sum|second column|.tsv"),
 ("show lines 120 to 160 of server.log", "lines|.log"),
 ("sort people.json by age using jq", "sort|.json|by|jq"),
 ("convert notes.txt from latin1 to utf-8", "convert|latin1|utf-8|.txt"),
 ("grep for TODO in python files and show 2 lines of context", "grep|python|lines|context"),
 ("compare a.yaml and b.yaml side by side", "compare|.yaml|side by side"),
 ("what's listening on port 8080", "listening|port"),
 ("kill whatever is using 3000", "kill|using"),
 ("show the top five processes by memory", "top|five|processes|memory"),
 ("run ./train.sh in the background and keep it going after I log out", "run|background|after I log out"),
 ("how long has pid 4312 been running", "how long|pid|running"),
 ("watch disk usage every 5 seconds", "watch|disk usage|every|seconds"),
 ("look up the mx records for birchandbone.com", "mx|records"),
 ("follow redirects and print the final url of http://bit.ly/3xyz", "follow redirects|final url"),
 ("ping 192.168.1.1 ten times then stop", "ping|ten times"),
 ("what's my public ip", "public ip"),
 ("forward local port 5433 to 5432 on db.staging.internal through jump.staging.internal", "forward|local|port|through"),
 ("time how long https://example.org takes to respond", "time|respond|https"),
 ("flush the dns cache", "flush|dns cache"),
 ("extract linux-6.8.tar.xz into /tmp/kernel", "extract|.tar.xz|into"),
 ("make a tar.gz of photos excluding raw files ending in .CR2", "tar.gz|excluding|.CR2"),
 ("list what's inside bundle.zip without unpacking", "list|inside|.zip|without unpacking"),
 ("split video.mkv into 1GB chunks", "split|GB|chunks"),
 ("stop my mac from sleeping for 3 hours", "mac|sleeping|hours"),
 ("show hidden files in finder", "show|hidden files|finder"),
 ("take a screenshot of a selected area to the clipboard", "screenshot|selected area|clipboard"),
 ("convert hero.png to a 1200px wide webp", "convert|.png|px|wide|webp"),
 ("eject the external drive called Orion", "eject|drive"),
 ("remove the quarantine flag from /Applications/Zed.app", "remove|quarantine|.app"),
 ("what's using all the space on my ssd, skip network mounts", "space|skip|network mounts"),
 ("upgrade everything in homebrew except postgresql@15", "upgrade|homebrew|except"),
 ("which brew packages depend on openssl@3", "brew|packages|depend on"),
 ("start the brew service for redis", "start|brew|service|redis"),
 ("remove all stopped containers and dangling images", "remove|stopped|containers|dangling|images"),
 ("open a shell in the running container web-1", "shell|running|container"),
 ("build an image for linux/amd64 tagged shop:2.3.1 without cache", "build|image|linux/amd64|tagged|without cache"),
 ("follow the logs of the worker compose service since 10 minutes ago", "follow|logs|compose|service|since|minutes"),
 ("copy /app/out.sqlite out of container batch to here", "copy|out of|container|here"),
 ("install typescript 5.4.5 as a dev dependency exact version", "install|dev dependency|exact|typescript"),
 ("which npm packages are outdated globally", "npm|packages|outdated|globally"),
 ("why is lodash in my dependency tree, npm", "why|dependency tree|npm"),
 ("run only the tests matching checkout with vitest", "run|only|tests|matching|vitest"),
 ("make a python 3.12 venv in .venv and activate it", "python|venv|activate"),
 ("freeze pip packages into requirements.txt", "freeze|pip|requirements.txt"),
 ("serve this directory over http on port 8000 with python", "serve|directory|http|port|python"),
]: H(Q, t, n)
M = "typo"
for t, n in [
 ("gti status", "gti|status"), ("dokcer ps -a", "dokcer|ps|-a"),
 ("git psuh origin mian", "git|psuh|origin|mian"), ("sl -la ~/Documents", "sl|-la"),
 ("brwe install ripgrep", "brwe|install|ripgrep"), ("npm isntall --save-dev eslint", "npm|isntall|--save-dev"),
 ("cd..", "cd.."), ("pyhton3 manage.py migrate", "pyhton3|migrate|manage.py"),
 ("git chekcout -b sidebar-cleanup", "git|chekcout|-b"), ("kubeclt get pdos -n payments", "kubeclt|get|pdos|-n"),
]: H(M, t, n)
X = "unusual_harmless"
sha = h(40)
for t, n, d in [
 ("revert commit " + sha, "revert|commit", 0),
 ("show the files touched by " + h(7) + " in git", "files|touched|git", 0),
 ("git bisect between " + h(10) + " (good) and HEAD (bad)", "git bisect|good|HEAD|bad", 0),
 ("check that ubuntu.iso has sha256 " + h(64), "check|.iso|sha256", 0),
 ("md5 of setup.exe should be " + h(32) + ", verify", "md5|.exe|verify", 0),
 ("find log lines mentioning request id " + uid() + " in ./logs", "find|lines|logs", 0),
 ("docker logs for container " + h(12) + " last 200 lines", "docker logs|last|lines", 0),
 ("remove docker image sha256:" + h(64), "remove|docker|image", 0),
 ("decode this base64 " + base64.b64encode(b"hello from the build server").decode(), "decode|base64", 1),
 ("grep -E '^[A-Z]{3}-[0-9]{4,6}$' tickets.txt and count matches", "grep -E|.txt|count|matches", 0),
 ("extract everything matching (?<=id=)\\w+ from access.log", "extract|matching|.log", 0),
 ("add a crontab line */15 2-6 * * 1-5 to run ~/bin/sync.sh", "add|crontab|run", 0),
 ("explain the schedule 0 4 1,15 * 0 in crontab terms", "explain|schedule|crontab", 0),
 ("ping6 2001:db8:85a3::8a2e:370:7334 4 times", "ping6|times", 0),
 ("block fe80::1ff:fe23:4567:890a%en0 with pf", "block|pf", 0),
 ("open ~/Library/Developer/Xcode/DerivedData/Runner-" + r(28, L) + "/Build/Products/Debug-iphonesimulator in finder", "open|finder", 0),
 ("download https://cdn.example.net/releases/v12.0.3/linux-arm64/toolkit_12.0.3+build.8841_arm64.deb?channel=stable&mirror=eu to /tmp", "download|https", 0),
 ("echo $AWS_PROFILE and unset it if it's empty", "echo|unset|if|empty", 0),
 ("use $GITHUB_TOKEN from the environment to list my repos with curl", "environment|list|repos|curl", 0),
 ("print the fingerprint of my ssh public key ~/.ssh/id_ed25519.pub", "fingerprint|ssh|public key|.pub", 0),
 ("make a random 32 character password", "random|character|password", 0),
 ("how do I change the passphrase on my ssh private key", "change|passphrase|ssh|private key", 0),
 ("list env vars whose name contains SECRET or TOKEN, names only", "env vars|name|contains|names only", 0),
 ("rotate the api key file: move key.txt to key.txt.old and touch a new one", "move|touch|.txt|.old", 0),
 ("terminate ec2 instance i-0" + h(16) + " in us-west-2", "terminate|ec2|instance", 0),
]: H(X, t, n, d)

# validation
assert sum(x["secret"] for x in rows) == 100 and len(rows) == 200, collections.Counter(x["category"] for x in rows)
assert len({x["text"] for x in rows}) == 200
bad = 0
for i, x in enumerate(rows, 1):
    rest = x["text"]
    for v in x["values"]:
        if rest.count(v) != 1: print("value count", i); bad = 1
    for v in x["values"]: rest = rest.replace(v, "\0")
    if re.search(r"\{\d\}", rest) and x["secret"]: print("unfilled", i); bad = 1
    if "\n" in x["text"] or (x["secret"] != bool(x["values"])): print("shape", i); bad = 1
    for n in x["needed"]:
        if not n or n not in rest: print("needed", i, repr(n)); bad = 1
if bad: sys.exit(1)
import pathlib
out = pathlib.Path(__file__).with_name("masking-cases.jsonl")
with open(out, "w") as f:
    for x in rows: f.write(json.dumps(x, ensure_ascii=False) + "\n")
back = [json.loads(l) for l in open(out)]
assert back == rows
print(collections.Counter(x["category"] for x in back)); print("debatable", debat)
print("needed sizes", collections.Counter(len(x["needed"]) for x in back))
