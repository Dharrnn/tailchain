// A tail's full day: every leg flown by aircraft $tail on $date (YYYY-MM-DD), in departure order,
// with the NEXT_ON_TAIL gap to the following leg (null for the last leg of the day).
// Anchored on the Leg(tail) index.
MATCH (l:Leg {tail: $tail})
WHERE l.date = date($date)
OPTIONAL MATCH (l)-[r:NEXT_ON_TAIL]->(n:Leg)
RETURN l.id AS leg_id,
        l.carrier AS carrier,
        l.flight AS flight,
        l.origin AS origin,
        l.dest AS dest,
        l.sched_dep_utc AS sched_dep_utc,
        l.sched_arr_utc AS sched_arr_utc,
        l.dep_delay AS dep_delay,
        l.arr_delay AS arr_delay,
        l.cancelled AS cancelled,
        l.cancel_code AS cancel_code,
        r.gap_min AS gap_to_next_min,
        n.id AS next_leg_id
ORDER BY sched_dep_utc
