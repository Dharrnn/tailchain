// NEXT_ON_TAIL links whose upstream leg is dated in [$lo, $hi] (YYYY-MM-DD), for graph.reattribution (PREREG A2.9).
MATCH (a:Leg)-[:NEXT_ON_TAIL]->(b:Leg)
WHERE a.date >= date($lo) AND a.date <= date($hi)
RETURN a.id AS a, b.id AS b
