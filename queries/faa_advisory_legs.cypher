// The legs under one FAA advisory $advisory_id (UNDER_ADVISORY, the BLUEPRINT rule) and the downstream chain of
// each along its tail, 1..4 hops (NEXT_ON_TAIL), with the downstream legs' departure delay and BTS late-aircraft
// minutes. One row per leg under the advisory, by scheduled departure. The downstream walk runs forward from each
// leg (the slow direction, docs/relate-issues/), bounded by the 1..4 cap and the legs of one advisory.
MATCH (x:Advisory {id: $advisory_id})-[u:UNDER_ADVISORY]->(l:Leg)
OPTIONAL MATCH p = (l)-[:NEXT_ON_TAIL*1..4]->(d:Leg)
WITH u, l, collect(CASE WHEN d IS NULL THEN null ELSE {leg_id: d.id, hops: length(p), origin: d.origin, dest: d.dest,
        sched_dep_utc: toString(d.sched_dep_utc), dep_delay: d.dep_delay, late_aircraft_min: d.late_aircraft_min,
        cancelled: d.cancelled} END) AS downstream
RETURN l.id AS leg_id, u.basis AS basis, l.origin AS origin, toString(l.sched_dep_utc) AS sched_dep_utc,
        toString(l.sched_arr_utc) AS sched_arr_utc, l.dep_delay AS dep_delay, l.arr_delay AS arr_delay,
        l.nas_min AS nas_min, l.cancelled AS cancelled, downstream
ORDER BY sched_dep_utc, leg_id
