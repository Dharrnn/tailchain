// NEXT_ON_TAIL links whose both legs fall in [$lo, $hi], for building a day store (graph.build_day_store).
MATCH (a:Leg)-[r:NEXT_ON_TAIL]->(b:Leg)
WHERE a.date >= date($lo) AND a.date <= date($hi) AND b.date >= date($lo) AND b.date <= date($hi)
RETURN a.id AS a, b.id AS b, r.gap_min AS gap
