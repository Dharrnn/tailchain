// Tail-swap what-if: aircraft that could fly $leg_id instead of its own, late aircraft. Same operating carrier and the
// same FAA AircraftModel (OF_MODEL), on the ground at the leg's origin when it is due out: their last leg before it
// (cin, FLOWN_BY) arrived there (actual gate-in) no later than its scheduled departure and at most 12 h before, and
// their next leg (NEXT_ON_TAIL) is scheduled to leave after it, or there is none. The minimum turn on both rotations
// is checked by the caller (feasible() in whatif.mjs / whatif.py) with the carrier x airport table.
MATCH (d:Leg {id: $leg_id})-[:FLOWN_BY]->(own:Aircraft)-[:OF_MODEL]->(m:AircraftModel)
MATCH (m)<-[:OF_MODEL]-(c:Aircraft)<-[:FLOWN_BY]-(cin:Leg)
WHERE c <> own AND cin.dest = d.origin AND cin.carrier = d.carrier AND cin.arr_utc IS NOT NULL
  AND cin.arr_utc <= d.sched_dep_utc AND cin.arr_utc >= d.sched_dep_utc - duration({hours: 12})
OPTIONAL MATCH (cin)-[:NEXT_ON_TAIL]->(c1:Leg)
WITH d, m, own, c, cin, c1
WHERE (c1 IS NOT NULL AND c1.sched_dep_utc > d.sched_dep_utc)
  OR (c1 IS NULL AND NOT EXISTS { MATCH (c)<-[:FLOWN_BY]-(o:Leg) WHERE o.sched_dep_utc > cin.sched_dep_utc })
RETURN own.tail AS late_tail, m.code AS model_code, m.model AS model, c.tail AS tail, cin.id AS inbound,
      toString(cin.arr_utc) AS on_ground_from_utc, c1.id AS next_leg,
      c1.carrier AS next_carrier, toString(c1.sched_dep_utc) AS next_sched_dep_utc
ORDER BY tail
