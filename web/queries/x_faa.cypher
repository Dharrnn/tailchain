// Graph view: FAA ground stops and delay programs linked to leg $id, by the relationships the store has: UNDER_ADVISORY
// (the published rule) and WAITED_DURING {overlap_min} (in force while the plane waited to leave). Only what is stored.
MATCH (l:Leg {id: $id})-[r:UNDER_ADVISORY|WAITED_DURING]->(x:Advisory)
RETURN type(r) AS rel, r.overlap_min AS overlap_min, r.basis AS basis, x {.*} AS advisory
ORDER BY rel
