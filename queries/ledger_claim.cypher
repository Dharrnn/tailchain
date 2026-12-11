// Take a lease on Decision $decision_id for agent $by until $until (the Judgment Ledger, tailchain/ledger.py): one
// Claim per (decision, agent), id claim:<decision id>@<by>, ON the Decision. Taking it again after it expired renews
// it (taken counts the takes). Bumps the ledger's commit counter. Runs in the same write transaction that found the
// Decision open (ledger_open.cypher), and Relate lets one writer hold the store at a time, so two agents never lease
// the same slot.
MATCH (m:Meta {key: 'ledger'})
SET m.n = m.n + 1
WITH m
MATCH (d:Decision {id: $decision_id})
MERGE (c:Claim {id: $claim_id})
ON CREATE SET c.taken = 0
SET c.by = $by, c.until = $until, c.at = $now, c.released_at = null, c.taken = c.taken + 1, c.commit = m.n
MERGE (c)-[:ON]->(d)
RETURN c.id AS claim_id, c.by AS by, c.until AS until, c.commit AS commit
