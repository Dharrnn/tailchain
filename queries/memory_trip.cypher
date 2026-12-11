// Your own graph (a private store: `tailchain mcp --memory DIR`, `tailchain claim`, the page's "Your trips",
// web/lib/trips.mjs): add leg $leg {leg_id, flight, date} to trip $trip, creating either on first use. A LegRef points
// into the public store by leg id: Relate cannot query across two stores, so the app joins them by id.
MERGE (t:Trip {id: $trip})
ON CREATE SET t.name = $name, t.created_at = toString(datetime())
MERGE (l:LegRef {leg_id: $leg.leg_id})
SET l.flight = $leg.flight, l.date = $leg.date
WITH t, l
OPTIONAL MATCH (t)-[i:INCLUDES]->()
WITH t, l, count(i) AS n
MERGE (t)-[r:INCLUDES]->(l)
ON CREATE SET r.seq = n + 1
RETURN t.id AS trip, t.name AS name, l.leg_id AS leg_id, r.seq AS seq
