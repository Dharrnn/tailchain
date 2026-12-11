// Graph view: the aircraft that flew leg $id (FLOWN_BY).
MATCH (l:Leg {id: $id})-[:FLOWN_BY]->(a:Aircraft)
RETURN a {.*} AS aircraft
