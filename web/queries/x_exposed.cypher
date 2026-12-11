// Graph view: the departures of the bank leg $id lands into (ARRIVES_IN, then DEPARTS_IN back) that were due out before
// it landed plus 30 min: the connections it made impossible ("exposed"; BTS has no passenger data).
MATCH (f:Leg {id: $id})-[:ARRIVES_IN]->(b:Bank)<-[:DEPARTS_IN]-(d:Leg)
WHERE f.arr_utc IS NULL OR d.sched_dep_utc < f.arr_utc + duration({minutes: 30})
RETURN b.id AS bank, d {.id, .carrier, .flight, .origin, .dest, .sched_dep_utc, .dep_delay, .cancelled} AS leg
ORDER BY d.sched_dep_utc, d.id
