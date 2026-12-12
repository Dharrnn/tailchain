"""Item A: import's id range index vs a far-end node. Usage: repro_a_farend_index.py [N=400000] [workdir]"""
import json, subprocess, sys, os, re, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
TMP = os.path.join(tempfile.gettempdir(), "relate-repro")
N = int(sys.argv[1]) if len(sys.argv) > 1 else 400000
W = sys.argv[2] if len(sys.argv) > 2 else TMP + "/perf"
R = ROOT + "/tools/relate"
HERE = os.path.dirname(os.path.abspath(__file__))
os.makedirs(W, exist_ok=True)
nodes, rels = f"{W}/a{N}-nodes.csv", f"{W}/a{N}-rels.csv"
if not os.path.exists(nodes):
    subprocess.run([sys.executable, f"{HERE}/gen.py", str(N), f"{W}/a{N}"], check=True)
stores = {}
for name, extra in (("plain", []), ("graphtype", ["--graph-type"])):
    p = f"{W}/a{N}-{name}"
    if not os.path.exists(p):
        subprocess.run([R, "import", "-d", p, *extra, "--nodes", f"Leg={nodes}", "--relationships", f"NEXT={rels}"],
                       check=True, capture_output=True)
    stores[name] = p
T = N * 3 // 4 + 1  # id whose predecessor exists (not a chain start)
assert T % 40 != 0
Q = {
 "far-end single pattern": f"MATCH (a:Leg)-[:NEXT]->(b:Leg {{leg_id:{T}}}) RETURN a.leg_id",
 "far-end varlength":      f"MATCH (a:Leg)-[:NEXT*1..3]->(b:Leg {{leg_id:{T}}}) RETURN a.leg_id",
 "anchored own MATCH":     f"MATCH (b:Leg {{leg_id:{T}}}) MATCH (a:Leg)-[:NEXT]->(b) RETURN a.leg_id",
 "near-end (id on start)": f"MATCH (a:Leg {{leg_id:{T}}})-[:NEXT]->(b:Leg) RETURN b.leg_id",
}
def profile(store, q):
    out = subprocess.run([R, "-d", store, "--json", "PROFILE " + q], capture_output=True, text=True, check=True).stdout
    j = json.loads(out)
    s = j["plan"]["args"]["string-representation"]
    lines = s.splitlines()
    hdr = [x.strip() for x in next(l for l in lines if l.startswith("| Operator")).strip("|").split("|")]
    ih, it = len(hdr) - hdr.index("Db Hits"), len(hdr) - hdr.index("Total (ms)")  # index from the right: tree bars add cells on the left
    ops, hits, ms = [], 0, 0.0
    for line in lines:
        if line.startswith("|") and not line.startswith("| Operator"):
            c = [x.strip() for x in line.strip("|").split("|")]
            op = re.search(r"\+ (\w+)", line).group(1)
            ops.append(op)
            if c[-ih].isdigit(): hits += int(c[-ih])
            if op == "ProduceResults": ms = float(c[-it])
    return dict(rows=len(j["data"]), db_hits=hits, wall_ms=ms, ops=ops)
print(f"N={N} target leg_id={T}")
res = {}
for qn, q in Q.items():
    for sn, sp in stores.items():
        r = profile(sp, q); res[(qn, sn)] = r
        print(f"{qn:26} {sn:9} rows={r['rows']} db_hits={r['db_hits']:>9} ms={r['wall_ms']:.2f}  {' > '.join(r['ops'])}")
