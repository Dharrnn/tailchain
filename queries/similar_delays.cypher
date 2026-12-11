// Delays like the one about leg $id: read its Decision's fingerprint (tailchain/similar.py), vector SEARCH the $n
// nearest Decisions (cosine, Cypher 25 SEARCH on decision_fp; $n is k + 1 because the nearest is the Decision itself),
// then for each its leg, root airport, cause, verdict and hops back. precedent: it was decided earlier (at) than $id's.
// Decisions are derived nodes and fingerprints are a derived property (not exported); no row: no Decision for $id,
// or a store without fingerprints.
CYPHER 25
MATCH (ql:Leg {id: $id})<-[:ABOUT]-(q:Decision)
MATCH (d:Decision)
SEARCH d IN (VECTOR INDEX decision_fp FOR q.fp LIMIT $n) SCORE AS score
WHERE d <> q
MATCH (d)-[:ABOUT]->(l:Leg)
OPTIONAL MATCH (d)-[:ROOTED_AT]->(r:Leg)
RETURN l.id AS leg_id, l.carrier + toString(l.flight) AS flight, l.origin AS origin, l.dest AS dest,
       l.arr_delay AS arr_delay, d.verdict AS verdict, d.cause AS cause, d.hops AS hops_back,
       r.origin AS root_airport, r.id AS root_leg_id, d.root_cause_min AS root_cause_min,
       d.at < q.at AS precedent, toString(d.at) AS at, score,
       ql.carrier + toString(ql.flight) AS q_flight, ql.origin AS q_origin, ql.dest AS q_dest,
       ql.arr_delay AS q_delay, q.verdict AS q_verdict, q.cause AS q_cause, q.hops AS q_hops
ORDER BY score DESC, leg_id
LIMIT $k
