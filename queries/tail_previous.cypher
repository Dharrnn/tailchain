// The latest leg on the anchor's tail scheduled to depart before it, linked or not (NEXT_ON_TAIL needs the
// station to match; this does not). Used only to say why a trace ended with no_link.
// Anchored on Leg id, then the Leg(tail) index. Params: $id (Leg id).
MATCH (l:Leg {id: $id})
MATCH (p:Leg {tail: l.tail})
WHERE p.sched_dep_utc < l.sched_dep_utc AND p.id <> l.id
RETURN p.id AS leg_id, p.carrier AS carrier, p.flight AS flight, p.origin AS origin, p.dest AS dest,
       toString(p.sched_arr_utc) AS sched_arr_utc, toString(p.sched_dep_utc) AS sched_dep_utc
ORDER BY p.sched_dep_utc DESC
LIMIT 1
