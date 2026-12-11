// The FAA ground stops and delay programs leg $id waited during (WAITED_DURING {overlap_min}: in force while the plane
// waited to leave; an association by the published rule, not a measured cause), with their published text. A Decision
// written to your own graph cites these for its root leg (memory_record.cypher: the record_decision tool, web/lib/
// trips.mjs).
MATCH (:Leg {id: $id})-[w:WAITED_DURING]->(x:Advisory)
RETURN x.id AS id, x.type AS type, x.ctl_element AS ctl_element, toString(x.start_utc) AS start_utc,
      toString(x.end_utc) AS end_utc, x.reason_category AS reason_category, x.reason_text AS reason_text,
      w.overlap_min AS overlap_min
ORDER BY id
