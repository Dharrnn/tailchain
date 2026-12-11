// Legs scheduled to depart in [$from, $to): the candidate set for `at-risk`. Cancelled legs are NOT excluded: a
// cancellation two hours ahead is not known at the prediction time (excluding them leaked the future; fixed).
// Params: $from, $to (UTC localdatetime strings). Full label scan on sched_dep_utc (offline-sized windows, one hour).
MATCH (l:Leg)
WHERE l.sched_dep_utc >= localdatetime($from) AND l.sched_dep_utc < localdatetime($to)
RETURN l.id AS id, l.origin AS origin, l.dest AS dest, l.carrier AS carrier, l.sched_dep_utc AS sched_dep_utc
ORDER BY sched_dep_utc, id
