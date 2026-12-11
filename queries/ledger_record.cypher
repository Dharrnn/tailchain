// Write one Judgment (the Judgment Ledger, tailchain/ledger.py): agent $by's verdict on Decision $decision_id, id
// judgment:<decision id>@<by>#<seq>, seq the agent's revision number on that Decision (1, 2, ...). MERGE with ON CREATE
// only: a Judgment is never updated, so a retried write changes nothing. ON the Decision, CITES_LEG {role} each leg the
// agent relied on, SUPERSEDES its own previous Judgment ($prev_id), and releases the agent's lease. commit is the
// ledger's commit counter. ledger.record checks the lease and the legs first, in the same write transaction.
MATCH (m:Meta {key: 'ledger'})
SET m.n = m.n + 1
WITH m
MATCH (d:Decision {id: $decision_id})
MERGE (j:Judgment {id: $id})
ON CREATE SET j.by = $by, j.model = $model, j.verdict = $verdict, j.confidence = $confidence, j.rationale = $rationale,
              j.evidence_cypher = $evidence_cypher, j.at = $now, j.seq = $seq, j.commit = m.n,
              j.decision_id = $decision_id
MERGE (j)-[:ON]->(d)
WITH j
CALL (j) {
  UNWIND $legs AS x
  MATCH (l:Leg {id: x.leg_id})
  MERGE (j)-[:CITES_LEG {role: x.role}]->(l)
  RETURN count(*) AS cited
}
CALL (j) {
  OPTIONAL MATCH (p:Judgment {id: $prev_id})
  FOREACH (y IN CASE WHEN p IS NULL THEN [] ELSE [p] END | MERGE (j)-[:SUPERSEDES]->(y))
  RETURN count(*) AS prev
}
CALL (j) {
  OPTIONAL MATCH (c:Claim {id: $claim_id}) WHERE c.released_at IS NULL
  FOREACH (y IN CASE WHEN c IS NULL THEN [] ELSE [c] END | SET y.released_at = $now, y.judgment = j.id)
  RETURN count(*) AS released
}
RETURN j.id AS judgment_id, j.seq AS seq, j.commit AS commit, j.at AS at
