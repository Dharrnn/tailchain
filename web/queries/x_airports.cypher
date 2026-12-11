// Graph view: leg $id's airports (FROM, TO).
MATCH (l:Leg {id: $id})-[r:FROM|TO]->(a:Airport)
RETURN type(r) AS rel, a {.iata, .name, .state, .tz} AS airport
ORDER BY rel
