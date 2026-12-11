// The store's schema as the triples it holds: each (from label)-[type]->(to label) and how many relationships, for
// the schema drawing under the hood (the page's own Meta marker is left out). Relate's CALL db.schema.visualization()
// returns the same pairs without counts.
MATCH (a)-[r]->(b) WHERE NOT a:Meta AND NOT b:Meta
RETURN labels(a)[0] AS from_label, type(r) AS type, labels(b)[0] AS to_label, count(*) AS n
ORDER BY from_label, type, to_label
