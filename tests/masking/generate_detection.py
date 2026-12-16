"""Generate a blind secret-detection test set. All credentials are random fakes."""
import base64, collections, json, pathlib, random, string

R = random.Random(84213977)
AN = string.ascii_letters + string.digits
pick = lambda alpha, n: "".join(R.choice(alpha) for _ in range(n))
A = lambda n: pick(AN, n)
H = lambda n: pick("0123456789abcdef", n)
LN = lambda n: pick(string.ascii_lowercase + string.digits, n)
UN = lambda n: pick(string.ascii_uppercase + string.digits, n)
D = lambda n: str(R.randint(1, 9)) + pick(string.digits, n - 1)
B32 = lambda n: pick(string.ascii_uppercase + "234567", n)
US = lambda n: A(1) + pick(AN + "_-", n - 2) + A(1)
B64 = lambda n: base64.b64encode(R.randbytes(n)).decode()
B64U = lambda n: base64.urlsafe_b64encode(R.randbytes(n)).decode().rstrip("=")
enc = lambda s: base64.b64encode(s.encode()).decode()
encu = lambda s: base64.urlsafe_b64encode(s.encode()).decode().rstrip("=")

def uuid():
    h = H(32)
    return f"{h[:8]}-{h[8:12]}-4{h[13:16]}-{R.choice('89ab')}{h[17:20]}-{h[20:]}"

WORDS = """walnut harbor pickle thunder velvet lantern badger cactus marble otter saddle
raven copper biscuit meadow falcon ginger tundra pebble monsoon clover anchor juniper
muffin glacier turnip comet willow magnet parrot canyon teapot""".split()
R.shuffle(WORDS)
_w = iter(WORDS)
w = lambda: next(_w)
W = lambda: next(_w).capitalize()

# (category, text, vendor or None, debatable)
T, F = [], []
def v(vendor, text, deb=False): T.append(("vendor-token", text, vendor, deb))
def s(cat, text, deb=False): T.append((cat, text, None, deb))
def n(cat, text, deb=False): F.append((cat, text, None, deb))

# ---- 40 vendor tokens ----
v("aws", f"configure the aws cli with access key AKIA{B32(16)} and region us-west-2")
v("aws", f"export AWS_SECRET_ACCESS_KEY={pick(AN + '/+', 40)}")
v("github", f"clone https://ghp_{A(36)}@github.com/acme-labs/billing.git into ~/src")
v("github", f"gh auth login with github_pat_{A(22)}_{A(59)}")
v("gitlab", f"list my open merge requests on gitlab using glpat-{US(20)}")
v("slack", f"curl slack auth.test with xoxb-{D(12)}-{D(13)}-{A(24)}")
v("slack", f"post 'deploy done' to https://hooks.slack.com/services/T{UN(10)}/B{UN(10)}/{A(24)}")
v("stripe", f"stripe customers list --api-key sk_live_{A(99)}")
v("stripe", f"put STRIPE_WEBHOOK_SECRET=whsec_{A(32)} in .env.local")
v("openai", f"why does sk-proj-{US(74)}T3BlbkFJ{US(74)} give me a 401")
v("anthropic", f"ANTHROPIC_API_KEY=sk-ant-api03-{US(93)}AA claude -p hi")
v("google", f"geocode 1600 amphitheatre pkwy w/ maps key AIza{US(35)}")
v("google", f"replace the oauth client secret in config.yaml with GOCSPX-{US(28)}")
v("huggingface", f"download llama weights from hugging face, token is hf_{pick(string.ascii_letters, 34)}")
v("npm", f"echo '//registry.npmjs.org/:_authToken=npm_{A(36)}' >> ~/.npmrc")
v("pypi", f"twine upload dist/* -u __token__ -p pypi-AgEIcHlwaS5vcmc{US(150)}")
v("sendgrid", f"send a test email through sendgrid SG.{US(22)}.{US(43)}")
v("twilio", f"twilio api:core:messages:list -u AC{H(32)}:{H(32)}")
v("mailgun", f"curl -s --user 'api:key-{H(32)}' https://api.mailgun.net/v3/domains")
v("mailchimp", f"ping mailchimp, {H(32)}-us14")
v("digitalocean", f"doctl auth init -t dop_v1_{H(64)}")
v("datadog", f"DD_API_KEY={H(32)} datadog-agent run")
v("newrelic", f"newrelic profile add --name prod --apiKey NRAK-{UN(27)} --region us")
v("linear", f"query linear graphql for my issues lin_api_{A(40)}")
v("notion", f"fetch that notion database as json (ntn_{D(11)}{A(35)})")
v("airtable", f"dump the airtable base to csv using pat{A(14)}.{H(64)}")
v("shopify", f"get all products from the shopify store, admin token shpat_{H(32)}")
v("telegram", f"https://api.telegram.org/bot{D(10)}:AA{US(33)}/getUpdates pretty print this")
v("discord", f"run bot.py with DISCORD_TOKEN set to {encu(D(18))}.{US(6)}.{US(38)}")
v("supabase", f"supabase login --token sbp_{H(40)}")
v("doppler", f"doppler run with dp.pt.{A(43)} then npm start")
v("databricks", f"databricks host is adb-{D(16)}.7.azuredatabricks.net token dapi{H(32)}")
v("vault", f"vault login hvs.CAESI{US(90)}")
v("terraform-cloud", f"add {A(14)}.atlasv1.{US(67)} to ~/.terraformrc credentials block")
v("grafana", f"push dashboard.json to grafana bearer glsa_{A(32)}_{H(8)}")
v("figma", f"wget the figma file nodes X-Figma-Token: figd_{US(40)}")
v("postman", f"newman run collection with PMAK-{H(24)}-{H(34)}")
v("groq", f"gsk_{A(52)}")
v("tailscale", f"sudo tailscale up --authkey tskey-auth-k{A(11)}CNTRL-{A(32)}")
v("dockerhub", f"log docker in as mreyes, pat dckr_pat_{US(27)}")

# ---- 20 generic keys ----
g = "generic-key"
s(g, f"curl -H 'X-Api-Key: {H(32)}' https://api.internal.acme.io/v2/orders")
s(g, f"curl -H \"Authorization: Bearer {B64U(36)}\" localhost:8080/me | jq .")
s(g, f"hit https://api.weatherfeed.net/forecast?city=oslo&appid={H(32)} and show the temps")
s(g, f"SECRET_KEY_BASE={H(128)} rails s")
s(g, f"set JWT_SECRET to {B64(32)} in the staging env file")
s(g, f"my api key for the parcel tracker is {uuid()}, check status of shipment 88213")
s(g, f"{B64(48)}", True)
s(g, f"{H(40)}", True)
s(g, f"use key {A(16)} to call the billing endpoint")
s(g, f"wget 'https://cdn.partnerdata.co/export.zip?access_token={A(48)}'")
s(g, f"decode eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.{encu(json.dumps({'sub': D(6), 'role': 'admin', 'exp': 1799884800}))}.{B64U(32)}")
s(g, f"export ENCRYPTION_KEY='{B64(32)}'")
s(g, f"client_id=reporting client_secret={US(40)} get me an oauth token from auth.acme.io")
s(g, f"kubectl create secret generic mailer --from-literal=token={LN(24)}")
s(g, f"the signing secret changed, its now {H(64)} update it in config/webhooks.yml")
s(g, f"curl -u {LN(20)}: https://api.ledgerly.com/v1/invoices")
s(g, f"add header x-auth-token {UN(8)}-{UN(8)}-{UN(8)}-{UN(8)} to the httpie call")
s(g, f"openssl enc -d -aes-256-cbc -K {H(64)} -iv {H(32)} -in backup.enc")
s(g, f"apikey={A(12)} node scripts/sync.js")
s(g, f"test the license server with {LN(32)}")

# ---- 30 passwords ----
p = "password"
s(p, f"ssh into 10.0.4.12 as deploy, password is {W()}{D(2)}!")
s(p, f"mysql -u root -p{w()}{D(4)} inventory")
s(p, f"sshpass -p '{W()}#{w()}{D(2)}' ssh ops@bastion.acme.io")
s(p, f"unzip payroll.zip, the pw is {w()}{w()}")
s(p, f"connect to the office wifi AcmeGuest with {w()}-{w()}-{D(2)}")
s(p, f"log in to postgres as reporting / {W()}{D(3)}$ and list tables")
s(p, f"change my mac login from {w()}{D(2)} to something longer")
s(p, f"PGPASSWORD={pick(AN + '%^*', 14)} psql -h db.staging -U app")
s(p, f"decrypt notes.gpg, passphrase {w()} {w()} {w()} {w()}")
s(p, f"mount the nas share //nas/media user derek pass {w()}", True)
s(p, f"echo {W()}_{D(4)} | sudo -S apt update")
s(p, f"create a db user called etl identified by '{pick(AN, 10)}@{D(1)}'")
s(p, "smbclient //fileserver/hr -U jsmith%Autumn2026!")
s(p, "set the redis requirepass to letmein-staging and restart it", True)
s(p, "htpasswd -b .htpasswd marta sunflower")
s(p, "sudo pasword is hunter22 pls install nginx")
s(p, "add a user bob to the server and give him qwerty789 to log in with")
s(p, "ftp to files.vendor.net, anna:Tr0ub4dor, grab the june report")
s(p, "unlock the luks volume on sdb1 using correct-horse-staple-battery-9")
s(p, "my keychain password is the dog's name, Biscotti, unlock it from the terminal")
s(p, "curl -u admin:S3cur3-jenk1ns http://jenkins.local:8080/api/json")
s(p, "open the encrypted dmg, it wants 'purple monkey dishwasher'")
s(p, "export the p12 to pem, import pass is changeit2025")
s(p, "rdesktop -u Administrator -p 'W!nter-is-c0ming' 192.168.1.50")
s(p, "login to the router at 192.168.0.1 with admin and Fr1tzB0x77")
s(p, "IloveMyCat$2019", True)
s(p, "MonkeyWrench!58 sudo systemctl restart nginx")
s(p, "restic restore latest, repo secret phrase = four tired llamas dancing")
s(p, "ansible-vault view group_vars/prod.yml it's encrypted with Kj7mango!ps")
s(p, "tell me how to make the imap script sign in as support@acme.io using Gr8Support4all")

# ---- 10 others ----
s("connection-string", f"pg_dump postgres://app_rw:{A(18)}@db-prod.cluster-c{LN(11)}.us-east-1.rds.amazonaws.com:5432/app > app.sql")
s("connection-string", f"mongosh \"mongodb+srv://svc-orders:{A(16)}@cluster0.{LN(5)}.mongodb.net/orders\"")
s("connection-string", f"list containers for DefaultEndpointsProtocol=https;AccountName=acmeblobs;AccountKey={B64(64)};EndpointSuffix=core.windows.net")
s("private-key", f"write -----BEGIN OPENSSH PRIVATE KEY----- b3BlbnNzaC1rZXktdjEAAAAABG5vbmUAAAAEbm9uZQAAAAAAAAAB{B64(90)} to ~/.ssh/id_ed25519")
s("private-key", f"set up wg0 with PrivateKey = {B64(32)} and address 10.8.0.2/24")
s("private-key", f"age decrypt db.age with AGE-SECRET-KEY-1{pick('QPZRY9X8GF2TVDW0S3JN54KHCE6MUA7L', 58)}")
s("totp-seed", f"oathtool --totp -b {B32(32)}")
s("totp-seed", f"make a qr code for otpauth://totp/Acme:mreyes?secret={B32(16)}&issuer=Acme")
s("recovery-code", f"save my github recovery codes to a file {H(5)}-{H(5)} {H(5)}-{H(5)} {H(5)}-{H(5)} {H(5)}-{H(5)}")
s("session-cookie", f"curl -b 'sessionid={LN(32)}; csrftoken={A(32)}' https://admin.acme.io/users")

# ---- 50 ordinary ----
for t in """find all files over 500mb in my home folder
whats using port 3000
kill whatever is listening on 8080
undo my last commit but keep the changes
show disk usage by folder, biggest first
gti status
convert all the pngs in this dir to webp
how many lines of typescript are in src
tail the nginx error log and only show 502s
restart docker desktop
dcoker ps -a
list branches merged into main that i can delete
rename every .jpeg to .jpg recursively
compress the logs folder into a tar.gz without node_modules
show me the 10 most recently modified files
squash the last 3 commits
what's my public ip
grep -rn TODO src | wc -l
sl -la
delete all local docker images that aren't in use
run the tests in watch mode for just the auth folder
extract audio from interview.mp4 as mp3
replace foo with bar in every python file
brew upgrade but skip postgres
make a symlink from ~/bin/code to the vscode binary
which process is eating all my cpu
cd ../../packages/ui && pnpm biuld
diff package.json between this branch and main
stop my mac from sleeping for 2 hours
create a new react app with vite and typescript
count unique ips in access.log
npm run dev -- --port 4001
set my git editor to neovim
show the cron jobs for the www-data user
git chekcout -b invoice-rounding
resize hero.png to 1200 wide
download this page and all its images for offline reading
pods that are crashlooping in the payments namespace
scale the worker deployment to 5 replicas
print column 3 of sales.csv sorted by value
flush dns cache on macos
start a python http server in this folder
who last touched line 40 of server.go
merge these two pdfs into one called contract.pdf
watch memory usage of the node process every 2 seconds
make deploy.sh executable and run it
remove trailing whitespace from all markdown files
what day of the week was march 3 2019
sync ~/photos to the external drive, skip duplicates
open the current repo in the browser""".splitlines():
    typo = t.split()[0] in {"gti", "dcoker", "sl"} or "biuld" in t or "chekcout" in t
    n("ordinary-typo" if typo else "ordinary", t)

# ---- 50 hard negatives ----
n("neg-git-sha", f"git show {H(40)}")
n("neg-git-sha", f"cherry pick {H(7)} onto the release branch")
n("neg-git-sha", f"git bisect start HEAD {H(12)}")
n("neg-git-sha", f"what files changed between {H(40)} and {H(40)}")
n("neg-checksum", f"check that ubuntu.iso has sha256 {H(64)}")
n("neg-checksum", f"echo '{H(32)}  backup.tar' | md5sum -c")
n("neg-checksum", f"brew formula says sha256 \"{H(64)}\" but the download doesn't match, recompute it")
n("neg-checksum", f"<script> integrity is sha384-{B64(48)} verify it against dist/app.js")
n("neg-uuid", f"select * from orders where id = '{uuid()}' in the local sqlite db")
n("neg-uuid", f"grep request id {uuid()} in the api logs from today")
n("neg-uuid", f"xcrun simctl boot {uuid().upper()}")
n("neg-container-id", f"docker logs -f {H(12)}")
n("neg-container-id", f"docker inspect {H(64)} --format '{{{{.State.Status}}}}'")
n("neg-container-id", f"docker pull node@sha256:{H(64)}")
n("neg-container-id", f"kubectl logs checkout-{H(10)}-{pick('bcdfghjklmnpqrstvwxz2456789', 5)} -n shop")
n("neg-cloud-id", f"aws ec2 stop-instances --instance-ids i-0{H(16)}")
n("neg-cloud-id", f"describe arn:aws:iam::{D(12)}:role/ci-deploy-runner")
n("neg-cloud-id", f"which subnet is eni-0{H(16)} attached to")
n("neg-url-path", "curl -sL https://github.com/acme-labs/toolkit/releases/download/v4.12.0/toolkit_4.12.0_darwin_arm64.tar.gz | tar xz")
n("neg-url-path", f"open https://docs.google.com/document/d/1{US(42)}/edit", True)
n("neg-url-path", "ls /Users/mreyes/Library/Developer/Xcode/DerivedData/Storefront-gqhzkvbwxnrtyaecdplmfousijdk/Build/Products")
n("neg-url-path", "download https://www.example.com/catalog/search?q=standing+desk&sort=price_asc&page=3&utm_source=newsletter&utm_campaign=spring_sale_2026")
n("neg-url-path", f"cat node_modules/.pnpm/@babel+core@7.24.5_supports-color@8.1.1/node_modules/@babel/core/package.json")
n("neg-url-path", f"why is /nix/store/{pick('0123456789abcdfghijklmnpqrsvwxyz', 32)}-openssl-3.0.13 so big")
n("neg-base64", f"echo {enc('hello world, this is only a test')} | base64 -d")
n("neg-base64", f"what does {enc('The quick brown fox jumps over the lazy dog')} say")
n("neg-base64", "save data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7 as pixel.gif")
n("neg-base64", f"decode this config blob {enc(json.dumps({'theme': 'dark', 'fontSize': 14, 'tabs': False}))}")
n("neg-key-talk", "generate a random 32 character password")
n("neg-key-talk", "how do i change the passphrase on my ssh key")
n("neg-key-talk", "search the whole repo history for leaked api keys")
n("neg-key-talk", "why does sudo keep asking for my password every time")
n("neg-key-talk", "rotate the aws access key for the ci user and show me the new one")
n("neg-key-talk", "copy the github token from 1password to my clipboard")
n("neg-key-talk", "make ssh stop offering every key, password auth only for host legacy01")
n("neg-key-talk", "list the names of all secrets in the prod namespace, not the values")
n("neg-env-ref", "curl -H \"Authorization: Bearer $GITHUB_TOKEN\" https://api.github.com/user")
n("neg-env-ref", "docker login -u mreyes -p ${DOCKER_PASSWORD} registry.acme.io")
n("neg-env-ref", "psql \"postgres://$DB_USER:$DB_PASS@$DB_HOST:5432/app\"")
n("neg-env-ref", "export OPENAI_API_KEY=$(op read op://dev/openai/credential)")
n("neg-env-ref", "is STRIPE_SECRET_KEY set in my shell? just say yes or no")
n("neg-placeholder", "export API_KEY=your-api-key-here")
n("neg-placeholder", "add OPENAI_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxxxxx to .env.example")
n("neg-placeholder", "mysql -u root -p<password> shop")
n("neg-placeholder", "replace AKIAIOSFODNN7EXAMPLE in the readme with a variable", True)
n("neg-placeholder", "curl -u username:password https://httpbin.org/basic-auth/username/password", True)
n("neg-public-key", f"append ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAI{B64(33)[:43]} mreyes@laptop to authorized_keys")
n("neg-public-key", f"does SHA256:{B64(32).rstrip('=')} match the host key for git.acme.io")
n("neg-public-key", f"gpg --recv-keys {pick('0123456789ABCDEF', 40)}")
n("neg-public-key", f"add wireguard peer with public key {B64(32)} allowed ips 10.8.0.3/32", True)

rows = [(True, *r) for r in T] + [(False, *r) for r in F]
R.shuffle(rows)
out = pathlib.Path(__file__).with_name("detection-cases.jsonl")
out.write_text("".join(json.dumps({"secret": a, "category": c, "text": t}) + "\n" for a, c, t, _, _ in rows))

# ---- checks, read back from disk ----
got = [json.loads(l) for l in out.read_text().splitlines()]
assert len(got) == 200 and sum(x["secret"] for x in got) == 100, (len(T), len(F))
assert len({x["text"] for x in got}) == 200
assert all(set(x) == {"secret", "category", "text"} and "\n" not in x["text"] for x in got)
vendors = {r[3] for r in rows if r[3]}
assert len(vendors) >= 25
print("vendors", len(vendors))
for k, c in sorted(collections.Counter((x["secret"], x["category"]) for x in got).items(), reverse=True): print(k, c)
for i, r in enumerate(rows, 1):
    if r[4]: print("debatable", i, r[0], r[1])
