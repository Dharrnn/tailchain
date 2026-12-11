// Legs BTS codes as late aircraft (late_aircraft_min >= 15, not cancelled), for the root-attribution analysis
// (graph.root_attribution). Full label scan on purpose: an offline analysis run.
MATCH (l:Leg)
WHERE l.late_aircraft_min >= 15 AND NOT l.cancelled
RETURN l.id AS leg_id, l.late_aircraft_min AS late_aircraft_min
