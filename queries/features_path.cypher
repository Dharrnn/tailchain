// Upstream path of one anchor leg, with the fields needed to decide what was known at t (features.known_at):
// same walk as why_late.cypher (reverse from the anchor, up to $max_hops). Anchored on Leg(id).
// Params: $id, $max_hops (<= 6). Returns the upstream legs (hops 1..n) ordered by hops.
MATCH (l:Leg {id: $id})
OPTIONAL MATCH p = (l)<-[:NEXT_ON_TAIL*1..6]-(u:Leg)
WHERE length(p) <= $max_hops
WITH collect({hops: length(p), u: u, gap: relationships(p)[-1].gap_min}) AS raw
UNWIND [x IN raw WHERE x.u IS NOT NULL] AS x
RETURN x.hops AS hops, x.u.id AS leg_id, x.u.origin AS origin, x.u.dest AS dest, x.gap AS turn_gap_min,
        x.u.sched_dep_utc AS sched_dep_utc, x.u.sched_arr_utc AS sched_arr_utc,
        x.u.dep_utc AS dep_utc, x.u.arr_utc AS arr_utc, x.u.dep_delay AS dep_delay,
        x.u.arr_delay AS arr_delay, x.u.cancelled AS cancelled
ORDER BY hops
