// Knock-on triage seeds of a live replay: legs updated in commits ($c, $s] (l.seq is stamped by tailchain replay)
// that are now cancelled, or late by $late minutes or more on their latest known time (arrival if landed, else
// departure), each with the legs its aircraft flies next (hops 1..6, in order): the scheduled turn into each
// (gap_min) and what is known of it so far. live.knock_on applies graph.attribute's slack rule to `downstream`.
// One round trip per poll. The seed scan is a label scan (fine on a day store, ~60k legs); the walk runs forward
// from the seed, which is bound first (not the slow far-end-anchored form).
MATCH (l:Leg)
WHERE l.seq > $c AND l.seq <= $s
  AND (l.cancelled OR coalesce(l.arr_delay, l.dep_delay) >= $late)
OPTIONAL MATCH p = (l)-[:NEXT_ON_TAIL*1..6]->(d:Leg)
WITH l, p, d ORDER BY length(p)
WITH l, [x IN collect(CASE WHEN p IS NULL THEN null ELSE {
        hops: length(p), leg_id: d.id, carrier: d.carrier, flight: d.flight, origin: d.origin, dest: d.dest,
        sched_dep_utc: toString(d.sched_dep_utc), gap_min: last(relationships(p)).gap_min,
        dep_delay: d.dep_delay, arr_delay: d.arr_delay, cancelled: d.cancelled} END) WHERE x IS NOT NULL] AS downstream
RETURN l.id AS leg_id, l.carrier AS carrier, l.flight AS flight, l.origin AS origin, l.dest AS dest,
        toString(l.sched_dep_utc) AS sched_dep_utc, l.dep_delay AS dep_delay, l.arr_delay AS arr_delay,
        l.cancelled AS cancelled, l.cancel_code AS cancel_code, downstream
ORDER BY leg_id
