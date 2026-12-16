"""Prototype: hide secrets in a line before it is sent to a remote model.

mask(line) returns (text, values). text is None when the line holds a credential
in a recognized format and must not be sent. Otherwise sensitive-looking values
are replaced with VALUE_1, VALUE_2, and so on, and restore() puts them back.

restore() does not quote values for the shell. The real plugin must do that.

Usage: python3 prototype/mask.py "extract payroll.zip, the password is Winter2026!"
"""
import functools,os,re,sys
HERE=os.path.dirname(os.path.abspath(__file__))
# ---- block list: credentials with a recognisable format
BLOCK=re.compile("|".join([r"\bsk-ant-[\w-]{8,}",r"\bsk-[\w-]{20,}",r"\bgh[pousr]_\w{20,}",r"\bgithub_pat_\w{20,}",r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b",r"\b[srw]h?[ks]?(?:ec)?_(?:live|test)_\w{10,}",r"\bwhsec_\w{16,}",r"\bxox[a-z]-[\w-]{10,}",r"\bxapp-[\w-]{10,}",r"\bAIza[\w-]{30,}",r"\bya29\.[\w-]{20,}",r"\bnpm_\w{30,}",r"\bpypi-[\w-]{20,}",r"\bgl[a-z]{2,5}-[\w-]{16,}",r"\bhf_\w{25,}",r"\bSG\.[\w-]{16,}\.[\w-]{16,}",r"\bdo[opr]_v1_[0-9a-f]{20,}",r"\bkey-[0-9a-f]{32}\b",r"\b[0-9a-f]{32}-us\d{1,2}\b",r"\bpat[\w]{14}\.[0-9a-f]{20,}",r"\b\d{8,10}:AA[\w-]{30,}",r"hooks\.slack\.com/services/\S+",r"discord(?:app)?\.com/api/webhooks/\S+",r"\bshp[a-z]{2}_[0-9a-fA-F]{20,}",r"\bdp\.(?:pt|st|ct)\.\S{20,}",r"\blin_(?:api|oauth)_\w{20,}",r"\bntn_\w{20,}|\bsecret_\w{30,}",r"\bsq0[a-z]{3}-[\w-]{20,}",r"\bdapi[0-9a-f]{30,}",r"\bATATT[\w=-]{20,}",r"\bhv[sb]\.[\w-]{20,}",r"\bsbp_\w{20,}",r"\bEAA[A-Za-z0-9]{30,}",r"\beyJ[\w-]{8,}\.[\w-]{8,}\.[\w-]*",r"-----BEGIN [A-Z ]*PRIVATE KEY",r"\bAGE-SECRET-KEY-\w+",r"AccountKey=[\w+/=]{20,}",r"://[^/\s:@$]*:[^/\s@$<{]+@"]))
# ---- vocabulary that is safe to send
@functools.lru_cache(None)
def vocab():
  v={w.strip().lower() for w in open("/usr/share/dict/words")}
  for d in os.environ.get("PATH","").split(":")+["/usr/bin","/bin","/usr/sbin","/sbin","/opt/homebrew/bin"]:
    try:v|={x.lower() for x in os.listdir(d)}
    except OSError:pass
  v|={w.strip() for w in open(os.path.join(HERE,"..","lib","vocab.txt"))}   # technical words, see tests/README.md
  v|=set("repo repos localhost readme dotfiles config configs env args async auth todo url urls json yaml yml toml csv tsv xml html css js ts tsx jsx py rb rs swift md txt log logs png jpg jpeg heic gif svg webp pdf mp3 mp4 mov zip tar gz tgz bz2 xz dmg pkg app src dist lib bin tmp node_modules venv pid pids cpu gpu ram ssd wifi dns ip ipv4 ipv6 tcp udp http https ssl tls ssh sftp vpn lan gb mb kb gib mib ms utf utf8 ascii utc changelog monorepo favicon staging dev prod webpack vite eslint jest pytest vscode xcode homebrew macos mac osx ios iphone icloud airdrop github gitlab bitbucket postgres postgresql mysql sqlite redis mongo mongodb nginx apache aws gcp azure s3 ec2 lambda k8s kubernetes kubectl docker dockerfile makefile gitignore subfolder subfolders subdirectory subdirectories filename filenames timestamp timestamps symlink symlinks uncommitted untracked unstaged unstage unpushed upstream rebase cherry-pick codebase backend frontend username hostname localhost webserver screenshot screenshots clipboard regex dedupe dupes diff diffs commits committed merged whats what's i'm i've don't doesn't isn't aren't didn't it's that's there's let's can't won't who's where's how's gimme wanna gonna pls plz thx".split())
  return v
def known(w):
  w=w.lower().strip("'"); v=vocab()
  if w in v: return True
  for s in("'s","s","es","ed","d","ing","er","ly"):
    if w.endswith(s):
      b=w[:-len(s)]
      if b in v or b+"e" in v or (len(b)>3 and b[-1]==b[-2] and b[:-1] in v) or (b.endswith("i") and b[:-1]+"y" in v): return True
  return False
EXT=r"(?:js|ts|tsx|jsx|mjs|json|ya?ml|toml|csv|tsv|xml|html?|css|scss|py|rb|rs|go|swift|java|kt|c|h|cpp|sh|zsh|md|txt|log|conf|cfg|ini|env|lock|sql|db|sqlite|png|jpe?g|heic|gif|svg|webp|pdf|docx?|xlsx?|pptx?|mp3|mp4|mov|wav|m4a|zip|tar|gz|tgz|bz2|xz|7z|dmg|pkg|iso|app|pem|key|pub|crt|gpg|enc|plist|ipynb|woff2?|ttf|bak|tmp|DS_Store)"
LABEL=r"(?:pass(?:word|wd|phrase|code)?s?|pas+w?o?r?d|pwd?|pw|phrase|secret|token|creds?|credentials?|pin|api[-_ ]?key|apikey|appid|access[-_ ]?key|[\w-]*[_-](?:key|token|secret|pass(?:word)?|pw|auth)|requirepass|masterauth|identified by|otp|seed)"
STOPW=set("for of in on to from with and or but so then than that which who what where when why how is are was be it its my your our the a an this these i you we me us at by as into onto out up down off over under not no if set get show list find make create add remove delete change update rotate reset copy store save file files prompt manager user variable variables env expires expire expired expiration length long characters character strong random new old field fields column policy hash hashes login via please using use now inside contain contains containing".split())
SUBC="git status commit checkout branch merge rebase stash push pull fetch clone switch restore reset install uninstall upgrade update docker compose kubectl brew npm yarn pnpm python python3 pip pip3 node grep find chmod chown mkdir touch tail head curl wget ssh rsync tar unzip cargo make sudo export source clear exit history which open cat less sed awk xargs sort build start stop restart logs images describe apply config remote cherry-pick".split()
def near(a,b):
  """true when a is one edit or one swapped pair away from b"""
  if a==b or abs(len(a)-len(b))>1: return a==b
  if len(a)==len(b):
    d=[i for i in range(len(a)) if a[i]!=b[i]]
    return len(d)==1 or (len(d)==2 and a[d[0]]==b[d[1]] and a[d[1]]==b[d[0]])
  if len(a)>len(b): a,b=b,a
  return any(b[:i]+b[i+1:]==a for i in range(len(b)))
def typo(x): return bool(re.fullmatch(r"[a-z]{2,12}3?",x)) and any(near(x,c) for c in SUBC if len(c)>2)
def spans(t):
  """character ranges to hide"""
  o=[]; add=lambda a,b:o.append((a,b)) if b>a else None
  for m in re.finditer(r"(?<![\w])'([^']+)'|\"([^\"]+)\"",t):   # quoted literals
    g=1 if m[1] is not None else 2; q=m[g]
    if not re.match(r"\s*(?:https?://|\$)",q) and not (len(q.split())>1 and re.match(r"[\w-]+:\s",q)): add(*m.span(g))
  for m in re.finditer(r"(?i)\b"+LABEL+r"\b['\"]?(?:\s*(?:=|:)\s*|\s+(?:(?:is|was|to|=|:|as|its|it's|now|called|should be)\s+)*|['\"]\s*)",t): # words after a label
    p=m.end(); n=0; strong=bool(re.search(r"(?:=|:|\b(?:is|was|to|as)\s)\s*$",m[0]))
    while n<8:
      w=re.compile(r"['\"]?([^\s'\",]+)['\"]?").match(t,p)
      if not w: break
      x=w[1]
      if x.startswith(("$","<","{","~","/","-")): break
      if x.lower() in STOPW and not(strong and n==0 and x.lower() not in STOPW): break
      add(w.start(1),w.end(1)); n+=1; p=w.end()
      if p<len(t) and t[p]==",":break
      while p<len(t) and t[p]==" ":p+=1
  for m in re.finditer(r"(?:^|\s)-u\s+[^\s:]+:([^\s$]+)|(?:^|\s)-p\s?(?!\d{1,5}\b)([^\s$<-][^\s]*)|(?:^|\s)-[UK]\s*\S*?%(\S+)|\b[\w.-]+\s?[:/]\s?(?=\S*[A-Za-z])(?=\S*\d)([^\s/:,.]{6,})(?=[\s,]|$)",t):
    for g in range(1,5):
      if m[g]: add(*m.span(g))
  for m in re.finditer(r"[^\s'\"]+",t):                        # every remaining word
    w=m[0]; a=m.start(); 
    if w.startswith("-") and re.fullmatch(r"-{1,2}[A-Za-z][\w-]*",w): continue
    if re.search(r"(?:^|[=:/\"@])\$[\{\(]?[A-Za-z_]|^<\w[\w -]*>",w): continue
    c=w.strip(",;.?!()[]{}"); a+=w.find(c) if c else 0
    if not c: continue
    if re.match(r"https?://",c):                                 # keep scheme and host, hide the rest
      k=re.match(r"https?://[^/?#\s]*",c); rest=c[k.end():]
      if len(rest)>1:
        e=re.search(r"\."+EXT+r"$",rest); add(a+k.end()+1,a+len(c)-(len(e[0]) if e else 0))
      continue
    if re.fullmatch(r"[A-Za-z0-9+/]{20,}={0,2}",c) and re.search(r"\d",c) and re.search(r"[A-Z]",c) and re.search(r"[a-z]",c): add(a,a+len(c)); continue   # base64, hide whole
    if m.start()==0 and re.fullmatch(r"[a-z]{1,10}",c) and " " in t: continue                # command position
    for q in re.finditer(r"[^/=:@,|]+",c):                       # path and key=value pieces
      x=q[0]; b=a+q.start()
      if re.fullmatch(r"v?\d+(?:\.\d+)*(?:st|nd|rd|th|[kmgt]i?b?|px|s|m|h|d|ms|min|am|pm|x)?%?|\d+x\d+|\d{4}-\d\d(?:-\d\d)?|[*.~^$<>&#+\\%-]+|[a-z]\d",x,re.I): 
        if not re.fullmatch(r"\d{6,}",x): continue
      e=re.fullmatch(r"(.*?)((?:\."+EXT+r")+)",x)
      if e:
        y=e[1]; 
        if not y or y=="*": continue
      else: y=x
      parts=re.findall(r"[A-Za-z']+|\d+|[^A-Za-z'\d]+",y)
      odd=bool(re.search(r"[A-Za-z]\d|\d[A-Za-z]",y)) or bool(re.search(r"[!@#$%^&*+=]",y) and re.search(r"[A-Za-z]",y) and not re.match(r"[*.]",y)) or len(y)>=28
      unk=any(len(p)>2 and p[0].isalpha() and not known(p) for p in parts)
      if known(y) or typo(y): continue
      if odd or unk or re.search(r"[A-Za-z][-_]\d|\d[-_][A-Za-z]",y): add(b,b+len(y))
  o.sort(); r=[]
  for a,b in o:
    if r and a<=r[-1][1]: r[-1]=(r[-1][0],max(b,r[-1][1]))
    else:r.append((a,b))
  return r
def mask(t):
  """returns (masked text, {placeholder: value}); None if the line must be blocked"""
  if BLOCK.search(t): return None,{}
  out=[];p=0;M={};inv={}
  for a,b in spans(t):
    v=t[a:b]
    if v not in inv: inv[v]=f"VALUE_{len(inv)+1}"; M[inv[v]]=v
    out+=[t[p:a],inv[v]];p=b
  return "".join(out)+t[p:],M
def restore(t,M): return re.sub(r"VALUE_\d+",lambda m:M.get(m[0],m[0]),t)
if __name__=="__main__":
  text,values=mask(" ".join(sys.argv[1:]))
  print("BLOCKED: recognized credential, nothing would be sent" if text is None else text)
  for k,v in values.items(): print(f"  {k} = {v}")
