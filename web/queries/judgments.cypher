// The Judgment Ledger on the Decision TailChain wrote about leg $id (tailchain/ledger.py, loaded from
// data/ledger.json.gz): each agent's Judgment ON it, with its verdict, confidence and rationale, the legs it CITES_LEG
// {role} (root, chain or context; hops back from $id along NEXT_ON_TAIL when the leg is on the walk), whether a later
// Judgment by the same agent SUPERSEDES it, and TailChain's own verdict to compare. No rows: no agent judged it.
MATCH (l:Leg {id: $id})<-[:ABOUT]-(d:Decision)<-[:ON]-(j:Judgment)
OPTIONAL MATCH (j)-[c:CITES_LEG]->(x:Leg)
OPTIONAL MATCH p = (x)-[:NEXT_ON_TAIL*0..6]->(l)
WITH d, j, c, x, min(length(p)) AS hops
ORDER BY hops DESC, x.id
WITH d, j, [y IN collect({leg_id: x.id, role: c.role, hops_back: hops, carrier: x.carrier, flight: x.flight,
                          origin: x.origin, dest: x.dest, arr_delay: x.arr_delay}) WHERE y.leg_id IS NOT NULL] AS legs
RETURN j.id AS judgment_id, j.by AS by, j.model AS model, j.verdict AS verdict, j.confidence AS confidence,
       j.rationale AS rationale, j.at AS at, j.seq AS seq, j.commit AS commit,
       NOT EXISTS { (:Judgment)-[:SUPERSEDES]->(j) } AS current, legs,
       d.id AS decision_id, d.verdict AS tailchain_verdict, d.cause AS tailchain_cause
ORDER BY j.commit
