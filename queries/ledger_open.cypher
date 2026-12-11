// The Judgment Ledger (tailchain/ledger.py): the Decisions agent $by may claim next. Open = TailChain flagged it
// needs_judgment (its two root rules disagree, or the data cannot tell), it is on the ledger's docket when the ledger
// has one (Meta.docket, set by `tailchain ledger init --sample`), $by has not judged it and holds no live lease on it
// (ledger.claim resumes those first), and the distinct agents who judged it plus the live leases other agents hold on
// it ($now < until, not released) number fewer than the ledger's quorum. Oldest first (the asked leg's scheduled
// departure, then id). Runs inside the claim's write transaction.
MATCH (m:Meta {key: 'ledger'})
MATCH (d:Decision {needs_judgment: true})
WHERE (m.docket IS NULL OR d.id IN m.docket)
  AND NOT EXISTS { (d)<-[:ON]-(:Judgment {by: $by}) }
  AND NOT EXISTS { MATCH (d)<-[:ON]-(own:Claim {by: $by}) WHERE own.until > $now AND own.released_at IS NULL }
WITH m, d,
     COUNT { MATCH (d)<-[:ON]-(j:Judgment) RETURN DISTINCT j.by } AS judges,
     COUNT { MATCH (d)<-[:ON]-(c:Claim) WHERE c.by <> $by AND c.until > $now AND c.released_at IS NULL RETURN c } AS held
WHERE judges + held < m.quorum
RETURN d.id AS decision_id, judges, held
ORDER BY d.at, d.id
LIMIT $limit
