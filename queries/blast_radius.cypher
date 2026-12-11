// Blast radius of a regional disruption: airports within $radius_km of ($lat, $lon); departures from them
// cancelled between $from and $to (UTC localdatetime strings); and the downstream legs each one reaches
// along its tail in 1..4 hops. Always returns exactly one row:
//   airports: [{iata, km}] within the radius; cancelled: [{leg_id, origin, sched_dep_utc, cancel_code,
//   downstream: [{leg_id, hops, origin, dest, sched_dep_utc}]}].
// Note: the downstream walk runs forward from each cancelled leg (no anchor on the far end); this is the
// slow direction measured in docs/relate-issues/ and is bounded by the 1..4 cap and the cancelled-leg filter.
WITH point({latitude: $lat, longitude: $lon}) AS centre
MATCH (a:Airport) WHERE point.distance(a.loc, centre) <= $radius_km * 1000
WITH collect({iata: a.iata, km: round(point.distance(a.loc, centre) / 1000.0)}) AS airports, collect(a) AS near
CALL {
  WITH near
  UNWIND near AS a
  MATCH (c:Leg)-[:FROM]->(a)
  WHERE c.cancelled AND c.sched_dep_utc >= localdatetime($from) AND c.sched_dep_utc < localdatetime($to)
  OPTIONAL MATCH p = (c)-[:NEXT_ON_TAIL*1..4]->(d:Leg)
  WITH c, collect({leg_id: d.id, hops: length(p), origin: d.origin, dest: d.dest, sched_dep_utc: d.sched_dep_utc}) AS ds
  WITH c, [x IN ds WHERE x.leg_id IS NOT NULL] AS downstream
  RETURN collect({leg_id: c.id, origin: c.origin, sched_dep_utc: c.sched_dep_utc,
                  cancel_code: c.cancel_code, downstream: downstream}) AS cancelled
}
RETURN airports, cancelled
