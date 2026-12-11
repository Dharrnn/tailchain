// The Decision TailChain wrote about leg $id (tailchain/decisions.py: derived, not BTS source data): its verdict, where
// the delay started (ROOTED_AT), the legs it passed through (VIA, hops back from $id) and the FAA ground stops in force
// while the root leg waited (CITES). No row: the leg is not late, or the store holds no decisions.
MATCH (l:Leg {id: $id})<-[:ABOUT]-(d:Decision)
OPTIONAL MATCH (d)-[:ROOTED_AT]->(r:Leg)
OPTIONAL MATCH (d)-[v:VIA]->(u:Leg)
WITH l, d, r, v, u ORDER BY v.hops
WITH l, d, r, [x IN collect({leg_id: u.id, hops: v.hops}) WHERE x.leg_id IS NOT NULL] AS via
OPTIONAL MATCH (d)-[c:CITES]->(x:Advisory)
WITH l, d, r, via, c, x ORDER BY x.id
RETURN d.id AS decision_id, l.tail AS tail, d.verdict AS verdict, d.cause AS cause, d.root_cause_min AS root_cause_min,
        d.hops AS hops_back, d.span_min AS span_min, d.confidence AS confidence, d.needs_judgment AS needs_judgment,
        d.rules_agree AS rules_agree, d.qpp_agrees AS qpp_agrees, d.end AS end, toString(d.at) AS at,
        r.id AS root_leg_id, r.origin AS root_airport, via,
        [y IN collect({advisory: x.id, overlap_min: c.overlap_min}) WHERE y.advisory IS NOT NULL] AS cites,
        d.method AS method, d.queries AS queries, d.query_hash AS query_hash, toString(d.computed_at) AS computed_at,
        d.derived AS derived
