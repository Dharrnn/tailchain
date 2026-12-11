// Tail-swap what-if (web/lib/whatif.mjs, tailchain/whatif.py): one aircraft's rotation from the leg $leg_id through the
// local date $last (the swap date + 1 day). hop -1: the leg that brought the aircraft in (its NEXT_ON_TAIL predecessor,
// if any); hop 0: $leg_id itself; hop 1..: the legs after it with Leg.date <= $last. bank: the hub bank it departs in.
MATCH (d:Leg {id: $leg_id})
MATCH (u:Leg)-[:NEXT_ON_TAIL]->(d)
OPTIONAL MATCH (u)-[:DEPARTS_IN]->(b:Bank)
RETURN -1 AS hop, u.id AS id, u.carrier AS carrier, u.tail AS tail, u.origin AS origin, u.dest AS dest,
      toString(u.date) AS date, toString(u.sched_dep_utc) AS sched_dep_utc, toString(u.sched_arr_utc) AS sched_arr_utc,
      toString(u.dep_utc) AS dep_utc, toString(u.arr_utc) AS arr_utc, u.dep_delay AS dep_delay, u.arr_delay AS
      arr_delay,
      u.cancelled AS cancelled, b.id AS bank
UNION ALL
MATCH (d:Leg {id: $leg_id})
MATCH p = (d)-[:NEXT_ON_TAIL*0..40]->(x:Leg)
WHERE all(n IN nodes(p)[1..] WHERE n.date <= date($last))
OPTIONAL MATCH (x)-[:DEPARTS_IN]->(b:Bank)
RETURN length(p) AS hop, x.id AS id, x.carrier AS carrier, x.tail AS tail, x.origin AS origin, x.dest AS dest,
      toString(x.date) AS date, toString(x.sched_dep_utc) AS sched_dep_utc, toString(x.sched_arr_utc) AS sched_arr_utc,
      toString(x.dep_utc) AS dep_utc, toString(x.arr_utc) AS arr_utc, x.dep_delay AS dep_delay, x.arr_delay AS
      arr_delay,
      x.cancelled AS cancelled, b.id AS bank
ORDER BY hop
