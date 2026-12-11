// Counterfactual "what if the root had left on time?" (tailchain/counterfactual.py): the aircraft's rotation from the
// root leg $leg_id forward through the local date $last (the root's date + 1 day). hop 0: the root itself; hop 1..: the
// legs after it with Leg.date <= $last, each with gap_min of the NEXT_ON_TAIL edge that brought the aircraft to it
// (scheduled arrival to scheduled departure, minutes; null for the root's own row).
MATCH (d:Leg {id: $leg_id})
MATCH p = (d)-[:NEXT_ON_TAIL*0..40]->(x:Leg)
WHERE all(n IN nodes(p)[1..] WHERE n.date <= date($last))
RETURN length(p) AS hop, x.id AS id, x.carrier AS carrier, x.tail AS tail, x.origin AS origin, x.dest AS dest,
      toString(x.date) AS date, toString(x.sched_dep_utc) AS sched_dep_utc, toString(x.sched_arr_utc) AS sched_arr_utc,
      x.dep_delay AS dep_delay, x.arr_delay AS arr_delay, x.cancelled AS cancelled,
      CASE WHEN length(p) = 0 THEN null ELSE last(relationships(p)).gap_min END AS gap_min
ORDER BY hop
