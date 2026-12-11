// The answer's graph card: what each leg in $ids links to, one row per relationship. The aircraft that flew it
// (FLOWN_BY), its airports (FROM, TO), the hub banks it leaves in or lands into (DEPARTS_IN, ARRIVES_IN), and the FAA
// ground stops and delay programs linked to it (UNDER_ADVISORY, WAITED_DURING {overlap_min}). Only what is stored.
UNWIND $ids AS id
MATCH (l:Leg {id: id})
CALL (l) {
  MATCH (l)-[r:FLOWN_BY]->(a:Aircraft)
  RETURN type(r) AS rel, a.tail AS key, null AS overlap_min, a {.tail, .year_mfr, .model} AS node
  UNION ALL
  MATCH (l)-[r:FROM|TO]->(a:Airport)
  RETURN type(r) AS rel, a.iata AS key, null AS overlap_min, a {.iata, .name} AS node
  UNION ALL
  MATCH (l)-[r:DEPARTS_IN|ARRIVES_IN]->(b:Bank)
  RETURN type(r) AS rel, b.id AS key, null AS overlap_min,
         b {.id, .carrier, .airport, .seq, dep_first_utc: toString(b.dep_first_utc), dep_last_utc: toString(b.dep_last_utc)} AS node
  UNION ALL
  MATCH (l)-[r:UNDER_ADVISORY|WAITED_DURING]->(x:Advisory)
  RETURN type(r) AS rel, x.id AS key, r.overlap_min AS overlap_min,
         x {.id, .num, .type, .ctl_element, .reason_category, start_utc: toString(x.start_utc), end_utc: toString(x.end_utc)} AS node
}
RETURN l.id AS leg_id, rel, key, overlap_min, node
ORDER BY leg_id, rel, key
