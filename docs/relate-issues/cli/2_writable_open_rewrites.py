"""Item 2: writable connect()+close() with nothing executed; does the file change?"""
import hashlib, os, shutil, relate, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
TMP = os.path.join(tempfile.gettempdir(), "relate-repro")
S = TMP + "/cli"
SRC = ROOT + "/bundles/ledger-demo.rl"


def h(p):
    return (os.path.getsize(p), hashlib.sha256(open(p, "rb").read()).hexdigest()[:16]) if os.path.isfile(p) else ("dir", None)


def trial(label, p, **kw):
    b = h(p); c = relate.connect(p, **kw); c.close(); a = h(p)
    print(f"{label}: before={b} after={a} CHANGED={b != a}")


os.makedirs(S, exist_ok=True)
p = f"{S}/copy_w.rl";  shutil.copy(SRC, p);  trial("copy writable    ", p); trial("copy writable x2 ", p)
p = f"{S}/copy_ro.rl"; shutil.copy(SRC, p);  trial("copy read_only   ", p, read_only=True)
p = f"{S}/fresh.rl"
if os.path.isdir(p): shutil.rmtree(p)
elif os.path.exists(p): os.remove(p)
c = relate.connect(p); c.close(); print("fresh created:", h(p))
trial("fresh reopen writable ", p); trial("fresh reopen writable2", p)
trial("fresh reopen read_only", p, read_only=True)

# Extra: every committed bundle (copied) -- the original report was bundles/demo.rl (written by an older Relate?)
import glob
for src in sorted(glob.glob(ROOT + "/bundles/*.rl")):
    p = f"{S}/x_{os.path.basename(src)}"; shutil.copy(src, p); trial("bundle copy writable " + os.path.basename(src), p)
