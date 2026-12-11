// "You asked about this before": the Decisions in your own graph about leg $id (memory_record.cypher), latest commit
// first. The precedents tool lists them ahead of the public store's batch Decisions.
MATCH (:LegRef {leg_id: $id})<-[:ABOUT]-(d:Decision)
OPTIONAL MATCH (t:Trip)-[:HAS_DECISION]->(d)
RETURN d.id AS decision_id, d.verdict AS verdict, d.cause AS cause, d.root_leg_id AS root_leg_id, d.hops AS hops_back,
      d.by AS by, d.at AS at, d.seq AS seq, t.id AS trip
ORDER BY seq DESC
