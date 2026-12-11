// FAA ATCSCC ground stops and ground delay programs (:Advisory, NEW or REVISION) at the airport leg $id was bound for
// (TARGETS its destination) whose effective window overlaps the time the plane waited to leave: its scheduled
// departure .. actual departure (dep_utc; the scheduled departure if it has none). With the origin's ARTCC and
// whether the advisory's departure scope names it. An association by time and place, not a measured cause: BTS
// does not say which program delayed a leg. A store without advisories returns no row.
MATCH (r:Leg {id: $id})-[:TO]->(d:Airport)<-[:TARGETS]-(x:Advisory)
WHERE x.action <> 'CNX' AND x.start_utc <= coalesce(r.dep_utc, r.sched_dep_utc) AND x.end_utc >= r.sched_dep_utc
OPTIONAL MATCH (r)-[:FROM]->(:Airport)-[:IN_ARTCC]->(c:ARTCC)
OPTIONAL MATCH (x)-[s:SCOPES]->(c)
RETURN x.id AS advisory, x.num AS num, x.type AS type, x.action AS action, d.iata AS airport,
      toString(x.start_utc) AS start_utc, toString(x.end_utc) AS end_utc, x.reason_category AS reason,
      c.code AS origin_artcc, c.name AS origin_artcc_name, s IS NOT NULL AS origin_in_scope,
      toString(r.sched_dep_utc) AS sched_dep_utc, toString(r.dep_utc) AS dep_utc
ORDER BY start_utc, advisory
