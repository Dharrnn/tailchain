// FAA hero: a late leg $leg_id, the root leg $root_id of its delay (why v2: OH5376 DCA->GRR on 2026-09-21 traces
// back to OH5626 RDU->DCA, docs/hero-flight.md), and every FAA ground stop or ground delay program at the root's
// destination whose effective window overlaps the root's scheduled departure .. actual (else scheduled) arrival.
// under = the root has UNDER_ADVISORY to it (the BLUEPRINT rule: destination, origin ARTCC in scope, and the
// scheduled departure (GS) or arrival (GDP) inside the window); origin_in_scope shows the scope half of the rule
// alone. waited_during / overlap_min = the root has the descriptive WAITED_DURING to it (GS only: still on the
// ground at its origin while the stop was in force; defined after looking at this case, not used by any
// pre-registered study). One row per such advisory, earliest first; no row if there is none or the root is not
// upstream of the leg.
MATCH p = (l:Leg {id: $leg_id})<-[:NEXT_ON_TAIL*1..6]-(r:Leg {id: $root_id})
WITH l, r, length(p) AS hops
MATCH (r)-[:TO]->(d:Airport)<-[:TARGETS]-(x:Advisory)
WHERE x.action <> 'CNX' AND x.start_utc <= coalesce(r.arr_utc, r.sched_arr_utc) AND x.end_utc >= r.sched_dep_utc
OPTIONAL MATCH (r)-[u:UNDER_ADVISORY]->(x)
OPTIONAL MATCH (r)-[w:WAITED_DURING]->(x)
OPTIONAL MATCH (r)-[:FROM]->(:Airport)-[:IN_ARTCC]->(c:ARTCC)
OPTIONAL MATCH (x)-[s:SCOPES]->(c)
RETURN l.id AS leg, r.id AS root, hops, r.origin AS origin, c.code AS origin_artcc, d.iata AS dest,
        toString(r.sched_dep_utc) AS root_sched_dep_utc, toString(r.dep_utc) AS root_dep_utc,
        toString(r.sched_arr_utc) AS root_sched_arr_utc, r.dep_delay AS root_dep_delay, r.nas_min AS root_nas_min,
        x.id AS advisory, x.type AS type, x.action AS action, toString(x.start_utc) AS start_utc,
        toString(x.end_utc) AS end_utc, toString(x.issued_utc) AS issued_utc, x.reason_category AS reason_category,
        x.reason_text AS reason_text, x.scope_tier AS scope_tier, x.total_delay AS total_delay,
        x.max_delay AS max_delay, x.avg_delay AS avg_delay,
        s IS NOT NULL AS origin_in_scope, u IS NOT NULL AS under, u.basis AS basis,
        w IS NOT NULL AS waited_during, w.overlap_min AS overlap_min
ORDER BY start_utc, advisory
