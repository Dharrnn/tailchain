"""What US DOT's Airline Customer Service Dashboard lists for a controllable delay (data/dot_commitments.json).

Quotes DOT's table for the airline that sold the flight; never says what a passenger is owed."""
from __future__ import annotations

import json
from functools import lru_cache

from tailchain import graph

MARKETED = """MATCH (l:Leg {id: $id})-[m:MARKETED_BY]->(c:Carrier) RETURN c.code AS code, m.flight AS flight"""


@lru_cache(maxsize=1)
def table():
    return json.loads((graph.ROOT / "data" / "dot_commitments.json").read_text())


def for_answer(db, ans):
    """The dashboard's commitments for a controllable answer, or None."""
    if ans.get("decision") != "controllable" or not ans.get("path"):
        return None
    anchor = ans["path"][0]
    rows = graph.run_text(db, MARKETED, {"id": anchor["leg_id"]})
    seller = rows[0]["code"] if rows else anchor["carrier"]
    t = table()
    c = t["carriers"].get(seller)
    wait = anchor.get("dep_delay")
    out = {"source": t["source"], "page_last_updated": t["page_last_updated"], "sold_by": seller,
           "operated_by": anchor["carrier"], "wait_min": wait, "listed": c is not None}
    if c is None:
        out["note"] = f"DOT's dashboard lists no commitments for {seller}."
        return out
    out["airline"] = c["name"]
    out["commits"] = [t["commitments"][k] for k, v in c.items() if k != "name" and v]
    out["does_not_commit"] = [t["commitments"][k] for k, v in c.items() if k != "name" and not v]
    out["wait_3h_or_more"] = wait is not None and wait >= 180
    if seller != anchor["carrier"]:
        out["note"] = (f"{c['name']} sold this flight; another airline ({anchor['carrier']}) operated it. DOT's dashboard "
                       "does not say on that page whether the commitments cover partner-operated flights.")
    return out
