// The hub bank each leg in $ids lands into (ARRIVES_IN), with every departure of that bank (DEPARTS_IN) and the ones
// scheduled to leave before the leg's actual arrival + 30 min (bank_exposure.cypher's rule: all of them if it never
// arrived). "Exposed" means a connection was impossible, not that one was missed: BTS has no passenger data.
UNWIND $ids AS id
MATCH (f:Leg {id: id})-[:ARRIVES_IN]->(b:Bank)-[:AT_HUB]->(hub:Airport)
MATCH (b)-[:BANK_OF]->(c:Carrier)
MATCH (b)<-[:DEPARTS_IN]-(d:Leg)
WITH f, b, hub, c, d ORDER BY d.sched_dep_utc, d.id
WITH f, b, hub, c, collect(d) AS deps
WITH f, b, hub, c, deps, [d IN deps WHERE f.arr_utc IS NULL OR d.sched_dep_utc < f.arr_utc + duration({minutes: 30})] AS gone
RETURN f.id AS leg_id, b.id AS bank, c.code AS carrier, c.name AS carrier_name, hub.iata AS hub,
      toString(b.dep_first_utc) AS first_utc, toString(b.dep_last_utc) AS last_utc, toString(f.arr_utc) AS in_utc,
      size(deps) AS departures, size(gone) AS exposed,
      [d IN gone | d.carrier + toString(d.flight) + ' to ' + d.dest] AS exposed_flights
