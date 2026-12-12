"""Item B: read-only open time vs store size. Usage: repro_b_readonly_open.py [workdir]"""
import os, subprocess, sys, time, statistics, relate, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
TMP = os.path.join(tempfile.gettempdir(), "relate-repro")
W = sys.argv[1] if len(sys.argv) > 1 else TMP + "/perf"
R = ROOT + "/tools/relate"; HERE = os.path.dirname(os.path.abspath(__file__))
def du(p): return sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(p) for f in fs)
for n in (50000, 200000, 400000):
    s = f"{W}/b{n}"
    if not os.path.exists(s):
        subprocess.run([sys.executable, f"{HERE}/gen.py", str(n), f"{W}/b{n}"], check=True)
        subprocess.run([R, "import", "-d", s, "--nodes", f"Leg={W}/b{n}-nodes.csv", "--relationships", f"NEXT={W}/b{n}-rels.csv"], check=True, capture_output=True)
    op, q, tot = [], [], []
    for _ in range(3):
        t0 = time.perf_counter(); c = relate.connect(s, read_only=True); t1 = time.perf_counter()
        c.cursor().execute("RETURN 1").fetchall(); t2 = time.perf_counter()
        c.cursor().execute("MATCH (n:Leg) RETURN count(n)").fetchall(); t3 = time.perf_counter(); c.close()
        op.append(t1 - t0); q.append(t2 - t1); tot.append(t3 - t2)
    print(f"nodes={n:>6} store={du(s)/1e6:6.1f}MB open_median={statistics.median(op):.3f}s (runs {[round(x,3) for x in op]}) "
          f"RETURN1={statistics.median(q)*1000:.1f}ms count(n)={statistics.median(tot)*1000:.1f}ms")
