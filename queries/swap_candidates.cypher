// Same-model tail-swap candidates for a late leg: aircraft of the same FAA make and model (Aircraft-OF_MODEL->
// AircraftModel) flown by the same operating carrier that were on the ground at the leg's origin when it was due
// out: their last arrival there (FLOWN_BY, actual gate-in) at least 30 min before $leg_id's scheduled departure, and
// their next leg (NEXT_ON_TAIL) not due out until at least 60 min after it (or no next leg). Candidates on paper
// only: BTS has no crew, maintenance or gate data, and the registry model is a current snapshot.
MATCH (l:Leg {id: $leg_id})-[:FLOWN_BY]->(own:Aircraft)-[:OF_MODEL]->(m:AircraftModel)
MATCH (m)<-[:OF_MODEL]-(a:Aircraft)<-[:FLOWN_BY]-(inb:Leg)
WHERE a <> own AND inb.dest = l.origin AND inb.carrier = l.carrier AND inb.arr_utc IS NOT NULL
  AND inb.arr_utc <= l.sched_dep_utc - duration({minutes: 30})
  AND inb.arr_utc >= l.sched_dep_utc - duration({hours: 12})
OPTIONAL MATCH (inb)-[:NEXT_ON_TAIL]->(nxt:Leg)
WITH l, m, a, inb, nxt
WHERE nxt IS NULL OR nxt.sched_dep_utc >= l.sched_dep_utc + duration({minutes: 60})
RETURN l.id AS late_leg, l.dep_delay AS late_leg_dep_delay, m.model AS model, a.tail AS candidate,
      a.year_mfr AS year_mfr, inb.id AS landed_on, toString(inb.arr_utc) AS on_ground_from_utc,
      nxt.id AS next_leg, toString(nxt.sched_dep_utc) AS next_due_utc
ORDER BY on_ground_from_utc DESC, candidate
LIMIT 20
