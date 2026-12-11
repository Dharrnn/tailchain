// Every Judgment in the ledger (tailchain/ledger.py) with the Decision it judges and TailChain's own verdict on it, the
// leg it cites as the root (CITES_LEG {role: 'root'}), every leg it cites, and whether a later Judgment by the same
// agent supersedes it (current = not superseded). Optional $leg_id narrows it to the Decision about one leg.
MATCH (j:Judgment)-[:ON]->(d:Decision)-[:ABOUT]->(l:Leg)
WHERE $leg_id IS NULL OR l.id = $leg_id
OPTIONAL MATCH (j)-[r:CITES_LEG]->(cl:Leg)
WITH j, d, l, collect({leg_id: cl.id, role: r.role}) AS raw
OPTIONAL MATCH (j)-[:SUPERSEDES]->(p:Judgment)
RETURN j.id AS judgment_id, j.by AS by, j.model AS model, j.verdict AS verdict, j.confidence AS confidence,
       j.rationale AS rationale, j.evidence_cypher AS evidence_cypher, j.at AS at, j.seq AS seq, j.commit AS commit,
       NOT EXISTS { (:Judgment)-[:SUPERSEDES]->(j) } AS current, p.id AS supersedes,
       [x IN raw WHERE x.leg_id IS NOT NULL] AS legs,
       d.id AS decision_id, l.id AS leg_id, d.verdict AS tailchain_verdict, d.cause AS tailchain_cause,
       d.confidence AS tailchain_confidence, d.rules_agree AS rules_agree, d.end AS end
ORDER BY d.id, j.seq, j.commit
