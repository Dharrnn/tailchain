"""`tailchain ontology apply`: ontology/tailchain.yaml on a COPY of a store (design notes 03-graph-model.md §7).

Relate 1.6's ontology preview (`relate.connect(path, preview="ontology")`): `db.ontology.set` stores the document,
`db.ontology.apply` turns it into graph-type constraints. Enforced: keys, must_exist, property types, relationship
endpoint labels and relationship property types. Descriptive only (stored, never enforced): descriptions, aliases,
references, patterns, one_of lists.

Never applied to a committed store: the command refuses bundles/, stores/2026-09.rl and stores/days/.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

import relate

ROOT = Path(__file__).resolve().parent.parent
YAML = ROOT / "ontology" / "tailchain.yaml"
RELATE = ROOT / "tools" / "relate"
DEFAULT_FROM = ROOT / "bundles" / "demo.rl"

FAR_END = "MATCH (u:Leg)-[:NEXT_ON_TAIL]->(l:Leg {id: $id}) RETURN count(u) AS n"
UNWIND_FAR_END = "UNWIND $ids AS i MATCH (u:Leg)-[:NEXT_ON_TAIL]->(l:Leg {id: i}) RETURN count(u) AS n"
ANCHORED = "UNWIND $ids AS i MATCH (l:Leg {id: i}) MATCH (u:Leg)-[:NEXT_ON_TAIL]->(l) RETURN count(u) AS n"
PROBES = (("inline_far_end", FAR_END), ("unwind_inline_far_end", UNWIND_FAR_END), ("anchored", ANCHORED))


class OntologyError(Exception):
    """A refused or failed ontology apply."""


def document_id(path: Path = YAML) -> str:
    m = re.search(r"^id:\s*(\S+)", path.read_text(encoding="utf-8"), re.M)
    if not m:
        raise OntologyError(f"{path}: no top-level id")
    return m.group(1)


def refuse_committed(path: Path) -> None:
    p = Path(path).resolve()
    guarded = [ROOT / "bundles", ROOT / "stores" / "days"]
    if p == (ROOT / "stores" / "2026-09.rl").resolve() or any(g.resolve() in p.parents or p == g.resolve() for g in guarded):
        raise OntologyError(f"refusing {path}: the ontology is applied to a copy, never to a committed store")


def make_copy(src: Path, dest: Path) -> None:
    """tools/relate clone: reads the source, never writes it."""
    refuse_committed(dest)
    if Path(dest).exists():
        raise OntologyError(f"{dest} exists; pass a new path (the copy must start from the untouched source)")
    Path(dest).parent.mkdir(parents=True, exist_ok=True)
    r = subprocess.run([str(RELATE), "clone", str(src), str(dest)], capture_output=True, text=True)
    if r.returncode != 0:
        raise OntologyError(f"relate clone failed: {r.stderr.strip() or r.stdout.strip()}")


def _rows(conn, query, params=None):
    cur = conn.cursor()
    cur.execute(query, params or {})
    return [r.to_dict() for r in cur.fetchall()]


def db_hits(node: dict) -> int:
    return ((node.get("actual") or {}).get("db_hits") or 0) + sum(db_hits(c) for c in node.get("children", []))


def operators(node: dict) -> list[str]:
    return [node["operator"]] + [o for c in node.get("children", []) for o in operators(c)]


def profile(conn, query: str, params: dict) -> dict:
    """PROFILE one statement: wall ms (engine elapsed), total db hits over the plan, operators."""
    cur = conn.cursor()
    cur.execute("PROFILE " + query, params)
    cur.fetchall()
    s = cur.consume()
    root = s.plan["root"]
    return {"ms": round(s.elapsed_ms, 3), "db_hits": db_hits(root), "operators": operators(root)}


def probe_params(conn) -> dict:
    """A leg that has a predecessor (far-end), and 20 of them (the UNWIND probes)."""
    ids = [r["id"] for r in _rows(conn, "MATCH (u:Leg)-[:NEXT_ON_TAIL]->(l:Leg) RETURN l.id AS id ORDER BY id LIMIT 20")]
    return {"id": ids[0], "ids": ids}


def conform(conn) -> dict:
    """Make the copy's values the types the document declares. Our bundle stores Leg.flight as a string and WeatherHour
    visibility partly as INTEGER; the document says INTEGER and FLOAT. Only the copy is touched."""
    done = {}
    t = _rows(conn, "MATCH (l:Leg) WHERE valueType(l.flight) STARTS WITH 'STRING' RETURN count(l) AS n")[0]["n"]
    if t:
        _rows(conn, "MATCH (l:Leg) WHERE valueType(l.flight) STARTS WITH 'STRING' SET l.flight = toInteger(l.flight)")
        done["Leg.flight STRING -> INTEGER"] = t
    t = _rows(conn, "MATCH (w:WeatherHour) WHERE valueType(w.vis_sm) STARTS WITH 'INTEGER' RETURN count(w) AS n")[0]["n"]
    if t:
        _rows(conn, "MATCH (w:WeatherHour) WHERE valueType(w.vis_sm) STARTS WITH 'INTEGER' SET w.vis_sm = toFloat(w.vis_sm)")
        done["WeatherHour.vis_sm INTEGER -> FLOAT"] = t
    return done


def drop_leg_id_indexes(conn) -> list[str]:
    """The demo bundle already carries a Leg(id) index from its import; the plan 'before' of the spec has none. Drop
    it on the copy so the before/after pair measures what the ontology's key index buys."""
    dropped = []
    for r in _rows(conn, "SHOW INDEXES YIELD name, type, labelsOrTypes, properties "
                         "WHERE type = 'RANGE' AND labelsOrTypes = ['Leg'] AND properties = ['id'] RETURN name"):
        _rows(conn, f"DROP INDEX {r['name']}")
        dropped.append(r["name"])
    return dropped


def apply(store: Path, source: Path | None = None, *, yaml_path: Path = YAML) -> dict:
    """Apply the ontology to the copy at `store` (cloned from `source` when it does not exist yet)."""
    store = Path(store)
    refuse_committed(store)
    if source is not None:
        make_copy(Path(source), store)
    elif not store.exists():
        raise OntologyError(f"{store}: no such store")
    conn = relate.connect(str(store), preview="ontology")
    try:
        t_apply = time.perf_counter()
        conformed = conform(conn)
        params = probe_params(conn)
        before_asis = {n: profile(conn, q, params) for n, q in PROBES}
        dropped = drop_leg_id_indexes(conn)
        before = {n: profile(conn, q, params) for n, q in PROBES}
        _rows(conn, "CALL db.ontology.set($d)", {"d": yaml_path.read_text(encoding="utf-8")})
        applied = _rows(conn, "CALL db.ontology.apply() YIELD ontology, constraintsCreated, constraintsDropped, skipped "
                              "RETURN *")[0]
        ms = (time.perf_counter() - t_apply) * 1000
        after = {n: profile(conn, q, params) for n, q in PROBES}
        constraints = Counter({r["type"]: r["n"] for r in _rows(
            conn, "SHOW CONSTRAINTS YIELD type RETURN type, count(*) AS n")})
        indexes = _rows(conn, "SHOW INDEXES YIELD name RETURN count(*) AS n")[0]["n"]
        skipped = applied["skipped"]
        refused = leg_without_id_refused(conn)
    finally:
        conn.close()
    return {"id": document_id(yaml_path), "store": str(store), "ms": round(ms), "constraints_created": applied["constraintsCreated"],
            "constraints": dict(constraints.most_common()), "constraints_total": sum(constraints.values()),
            "descriptive_parts": len(skipped),
            "skipped_by_kind": dict(Counter(s["kind"] for s in skipped)), "indexes": indexes,
            "plans": {n: {"before": before[n], "after": after[n], "before_as_imported": before_asis[n]} for n, _ in PROBES},
            "conformed": conformed, "dropped_indexes": dropped, "leg_without_id_refused": refused}


def leg_without_id_refused(conn) -> bool:
    """True when the copy refuses a Leg with no id (the key constraint)."""
    conn.autocommit = False
    try:
        _rows(conn, "CREATE (:Leg {date: date('2026-09-21'), carrier: 'XX', cancelled: false})")
        conn.commit()
        return False
    except relate.IntegrityError:
        return True
    finally:
        try:
            conn.rollback()
        except Exception:
            pass
        conn.autocommit = True


def report_lines(r: dict) -> list[str]:
    counts = ", ".join(f"{k} {v}" for k, v in r["constraints"].items())
    lines = [f"{r['store']}: applied '{r['id']}' in {r['ms']} ms: {r['constraints_total']} constraints {{{counts}}}, "
             f"{r['descriptive_parts']} descriptive parts stored, not enforced"]
    for name, p in r["plans"].items():
        lines.append(f"{name}: {p['before']['ms']} ms / {p['before']['db_hits']} db hits -> "
                     f"{p['after']['ms']} ms / {p['after']['db_hits']} db hits")
    return lines


def main_apply(args) -> int:
    try:
        r = apply(Path(args.store), Path(args.src))
    except OntologyError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    print("\n".join(report_lines(r)))
    if r["conformed"]:
        print("conformed copy values to the document's types: " + json.dumps(r["conformed"]))
    if args.web:
        out = {"what": "the ontology applied to a copy", "source": str(args.src), "source_sha256": _sha(YAML),
               "command": f"tailchain ontology apply --from {args.src} --store {args.store}",
               "counts": {"constraints": r["constraints"], "descriptive_parts": r["descriptive_parts"],
                          "indexes": r["indexes"]}, "plans": r["plans"], "document": YAML.read_text(encoding="utf-8")}
        Path(args.web).write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    return 0


def _sha(p: Path) -> str:
    import hashlib
    return hashlib.sha256(p.read_bytes()).hexdigest()
