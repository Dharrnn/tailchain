// Exploratory, not pre-registered: the trivial baseline for the live alerts (tailchain.live.baseline). Every leg dated
// $day whose inbound on the same aircraft (NEXT_ON_TAIL) arrived >= $late min late ('late inbound', its arrival delay
// as the carried minutes, no turn slack) or was cancelled ('inbound cancelled'). The flag is known when that inbound
// lands (a cancellation: at its scheduled departure), the same point-in-time rule as the replay.
MATCH (u:Leg)-[:NEXT_ON_TAIL]->(l:Leg)
WHERE l.date = date($day) AND (u.cancelled OR u.arr_delay >= $late)
RETURN l.id AS leg_id,
        CASE WHEN u.cancelled THEN 'inbound cancelled' ELSE 'late inbound' END AS reason,
        CASE WHEN u.cancelled THEN null ELSE u.arr_delay END AS carried_min,
        toString(CASE WHEN u.cancelled THEN u.sched_dep_utc ELSE u.arr_utc END) AS known_at,
        toString(l.sched_dep_utc) AS sched_dep_utc
ORDER BY leg_id
