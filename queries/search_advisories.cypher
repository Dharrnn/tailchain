// Full-text search over the FAA ground stops and delay programs, then the graph: for each matching advisory, the
// flights that waited while it was in force (WAITED_DURING) or departed under it (UNDER_ADVISORY), and TailChain's
// verdicts on the late ones that trace back to a flight that waited (Decision CITES). One Cypher 25 statement.
// Programs that touched flights rank first (a cancellation notice or a zero-length stop matches words but no flights).
// Params: $q (words, e.g. 'thunderstorms chicago'; Lucene syntax, e.g. 'thunder*'), $limit (advisories, e.g. 5).
CYPHER 25
MATCH (x:Advisory)
SEARCH x IN (FULLTEXT INDEX advisory_text FOR $q LIMIT $limit) SCORE AS score
OPTIONAL MATCH (x)<-[w:WAITED_DURING]-(waited:Leg)
WITH x, score, count(DISTINCT waited) AS waited, sum(w.overlap_min) AS waited_min
OPTIONAL MATCH (x)<-[:UNDER_ADVISORY]-(under:Leg)
WITH x, score, waited, waited_min, count(DISTINCT under) AS under
OPTIONAL MATCH (x)<-[:CITES]-(d:Decision)
RETURN x.id AS advisory, x.type AS type, x.ctl_element AS airport, x.reason_text AS reason,
       toString(x.start_utc) AS start_utc, toString(x.end_utc) AS end_utc, score,
       waited, coalesce(waited_min, 0) AS waited_min, under,
       count(d) AS decisions_citing,
       sum(CASE WHEN d.verdict = 'not_controllable' THEN 1 ELSE 0 END) AS not_controllable,
       sum(CASE WHEN d.verdict = 'controllable' THEN 1 ELSE 0 END) AS controllable
ORDER BY CASE WHEN waited + under > 0 THEN 0 ELSE 1 END, score DESC, advisory
