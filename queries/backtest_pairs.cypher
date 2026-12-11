// Backtest of the carry rule (tailchain/backtest.py): every leg with an inbound on the same aircraft (NEXT_ON_TAIL),
// the leg's outcome (BTS dep_delay; null when cancelled) and what the inbound alone says before the leg departs.
MATCH (u:Leg)-[r:NEXT_ON_TAIL]->(l:Leg)
RETURN l.id AS leg_id, toString(l.date) AS date, l.carrier AS carrier, l.origin AS origin,
      toString(u.sched_arr_utc) AS in_sched_arr_utc, toString(l.sched_dep_utc) AS sched_dep_utc,
      u.arr_delay AS in_arr_delay, u.cancelled AS in_cancelled, l.dep_delay AS dep_delay, l.cancelled AS cancelled
ORDER BY leg_id
