// Has this happened before, and what was decided? The Decisions written before the one about leg $id (an earlier
// asked departure), by what they share with it: its root airport (root_airport), an FAA ground stop it cites
// (advisory) or its aircraft (tail). Decisions are derived nodes (tailchain/decisions.py), not BTS source data.
// The precedents tool (tailchain/mcp.py, web/lib/agenttools.mjs) counts and cuts these rows.
MATCH (:Leg {id: $id})<-[:ABOUT]-(d:Decision)
CALL (d) {
  MATCH (d)-[:ROOTED_AT]->(:Leg)-[:FROM]->(a:Airport)
  MATCH (a)<-[:FROM]-(:Leg)<-[:ROOTED_AT]-(p:Decision) // its own clause: a Decision with the same root counts too
  WHERE p.at < d.at
  RETURN 'root_airport' AS by, a.iata AS key, p
  UNION ALL
  MATCH (d)-[:CITES]->(x:Advisory)<-[:CITES]-(p:Decision)
  WHERE p.at < d.at
  RETURN 'advisory' AS by, x.id AS key, p
  UNION ALL
  MATCH (d)-[:ABOUT]->(l:Leg)
  MATCH (:Leg {tail: l.tail})<-[:ABOUT]-(p:Decision)
  WHERE p.at < d.at
  RETURN 'tail' AS by, l.tail AS key, p
}
MATCH (p)-[:ABOUT]->(pl:Leg)
OPTIONAL MATCH (p)-[:ROOTED_AT]->(pr:Leg)
RETURN by, key, p.id AS decision_id, pl.id AS leg_id, p.verdict AS verdict, p.cause AS cause, pr.id AS root_leg_id,
      pr.origin AS root_airport, p.hops AS hops_back, toString(p.at) AS at
ORDER BY by, key, at DESC, decision_id
