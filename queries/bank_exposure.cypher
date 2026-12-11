// Bank exposure of one late feeder: the hub bank the arriving leg $leg_id can feed (ARRIVES_IN), and every
// departure in that bank (DEPARTS_IN) scheduled to leave before the feeder's actual arrival + 30 min (all of them
// if the feeder never arrived): the onward flights a passenger connecting from the feeder would miss if they left
// on time. One row per exposed departure, earliest first. A bank is a possible-connection structure (BLUEPRINT
// "Hub banks"); BTS has no passenger data, so "exposed" means a connection was impossible, not that one was missed.
MATCH (f:Leg {id: $leg_id})-[:ARRIVES_IN]->(b:Bank)-[:AT_HUB]->(hub:Airport)
MATCH (f)-[:MARKETED_BY]->(m:Carrier)
MATCH (b)<-[:DEPARTS_IN]-(d:Leg)-[:OPERATED_BY]->(op:Carrier)
WHERE f.arr_utc IS NULL OR d.sched_dep_utc < f.arr_utc + duration({minutes: 30})
RETURN b.id AS bank, hub.iata AS hub, m.code AS sold_as, f.carrier AS feeder_operator, f.arr_delay AS feeder_arr_delay,
        toString(f.arr_utc) AS feeder_in_utc, d.id AS departure, op.code AS operator, d.dest AS to,
        toString(d.sched_dep_utc) AS sched_dep_utc, d.dep_delay AS dep_delay, d.cancelled AS cancelled
ORDER BY sched_dep_utc, departure
