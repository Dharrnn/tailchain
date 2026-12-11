// Write why_late's answer for leg $leg into your own graph, as one statement in one transaction (the record_decision
// tool; web/lib/trips.mjs): a Decision $id (why:<leg id>@<writer>) ABOUT the leg, ROOTED_AT where the delay began,
// CHAIN {hops} to each leg the walk read (with BTS's own minutes), CITES {overlap_min} each FAA program in force while
// the root leg waited, and HAS_DECISION from trip $trip when it is given and exists. MERGE: asking again updates the
// Decision rather than adding one. Every write bumps the store's commit counter, so seq numbers the commits in order:
// Relate lets one writer at a time hold a store, so two agents' writes serialise, each all or nothing.
MERGE (m:Meta {key: 'commits'})
ON CREATE SET m.n = 0
SET m.n = m.n + 1
MERGE (d:Decision {id: $id})
WITH m, d
OPTIONAL MATCH (d)-[old:CHAIN|ROOTED_AT|CITES]->()
DELETE old
WITH DISTINCT m, d
SET d.verdict = $verdict, d.cause = $cause, d.root_leg_id = $root_leg_id, d.hops = $hops, d.method = $method,
      d.query_hash = $query_hash, d.by = $by, d.source = 'live', d.at = toString(datetime()), d.seq = m.n
MERGE (a:LegRef {leg_id: $leg})
MERGE (d)-[:ABOUT]->(a)
FOREACH (h IN $chain | MERGE (l:LegRef {leg_id: h.leg.leg_id}) SET l += h.leg MERGE (d)-[c:CHAIN]->(l) SET c.hops = h.hops)
FOREACH (x IN $cites | MERGE (r:AdvisoryRef {id: x.ref.id}) SET r += x.ref MERGE (d)-[c:CITES]->(r) SET c.overlap_min = x.overlap_min)
WITH d
OPTIONAL MATCH (r:LegRef {leg_id: $root_leg_id})
FOREACH (x IN CASE WHEN r IS NULL THEN [] ELSE [r] END | MERGE (d)-[:ROOTED_AT]->(x))
WITH d
OPTIONAL MATCH (t:Trip {id: $trip})
FOREACH (x IN CASE WHEN t IS NULL THEN [] ELSE [t] END | MERGE (x)-[:HAS_DECISION]->(d))
RETURN d.id AS decision_id, d.seq AS seq, d.at AS at
