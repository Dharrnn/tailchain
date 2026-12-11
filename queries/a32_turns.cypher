// PREREG A3.2 fragile turns: every NEXT_ON_TAIL turn u -> l whose outbound l is dated in [$lo, $hi] (YYYY-MM-DD),
// both legs flown (not cancelled, not diverted) with both arrival delays known. Offline scan of a month store.
MATCH (u:Leg)-[r:NEXT_ON_TAIL]->(l:Leg)
WHERE l.date >= date($lo) AND l.date <= date($hi)
  AND u.cancelled = false AND u.diverted = false AND l.cancelled = false AND l.diverted = false
  AND u.arr_delay IS NOT NULL AND l.arr_delay IS NOT NULL
RETURN l.id AS id, l.carrier AS carrier, l.origin AS origin, l.sched_dep_utc AS sched_dep_utc, r.gap_min AS gap,
        u.arr_delay AS in_delay, l.arr_delay AS arr_delay, coalesce(l.late_aircraft_min, 0) AS la
