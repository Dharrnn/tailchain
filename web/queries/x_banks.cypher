// Graph view: the hub banks leg $id departs in or lands into (DEPARTS_IN, ARRIVES_IN).
MATCH (l:Leg {id: $id})-[r:DEPARTS_IN|ARRIVES_IN]->(b:Bank)
RETURN type(r) AS rel, b {.*} AS bank
ORDER BY rel
