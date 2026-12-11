// Tail-swap what-if swap points on a local date: legs (not cancelled) whose inbound on the same aircraft (NEXT_ON_TAIL)
// arrived >= 15 min late. tailchain/whatif.py keeps those where the carry rule passes >= 15 min on.
MATCH (u:Leg)-[:NEXT_ON_TAIL]->(l:Leg)
WHERE l.date = date($date) AND NOT l.cancelled AND u.arr_delay >= 15
RETURN l.id AS leg_id, l.carrier AS carrier, l.origin AS origin, toString(l.sched_dep_utc) AS sched_dep_utc,
      u.arr_delay AS in_arr_delay, toString(u.sched_arr_utc) AS in_sched_arr_utc
ORDER BY leg_id
