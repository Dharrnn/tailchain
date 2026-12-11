// Graph view: where advisory $id applies: the airport it targets (TARGETS) and the centres in its departure scope (SCOPES).
MATCH (x:Advisory {id: $id})-[r:TARGETS|SCOPES]->(n)
WHERE n:Airport OR n:ARTCC
RETURN type(r) AS rel, labels(n)[0] AS label, n {.*} AS node
ORDER BY rel DESC, label, coalesce(n.code, n.iata)
