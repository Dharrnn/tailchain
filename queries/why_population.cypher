// Late legs (observed arrival delay >= 15, not cancelled) with BTS's own delay-cause minutes, for the
// why-accuracy check (graph.why_accuracy). Full label scan on purpose: an offline accuracy run.
MATCH (l:Leg)
WHERE l.arr_delay >= 15 AND NOT l.cancelled
RETURN l.id AS leg_id, l.sched_dep_utc AS sched_dep_utc, l.late_aircraft_min AS late_aircraft_min
