// Graph view: who operated leg $id and who sold it (OPERATED_BY, MARKETED_BY {flight}).
MATCH (l:Leg {id: $id})-[r:OPERATED_BY|MARKETED_BY]->(c:Carrier)
RETURN type(r) AS rel, r.flight AS flight, c {.*} AS carrier
ORDER BY rel DESC
