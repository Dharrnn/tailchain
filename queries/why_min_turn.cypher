// Actual turns of BTS-coded late-aircraft pairs, for the learned minimum turn of why v2 (PREREG A2.8 (b);
// graph.learn_min_turn): outbound x coded late aircraft >= 15 min, its inbound u (NEXT_ON_TAIL) arrived >= 15 min
// late, neither cancelled. The turn is x's actual departure minus u's actual arrival, at x's origin, for x's carrier.
// Params: $lo, $hi (YYYY-MM-DD, outbound dates). Full scan on purpose: an offline calibration run.
MATCH (u:Leg)-[:NEXT_ON_TAIL]->(x:Leg)
WHERE x.date >= date($lo) AND x.date <= date($hi) AND NOT x.cancelled AND NOT u.cancelled
  AND x.late_aircraft_min >= 15 AND u.arr_delay >= 15 AND x.dep_utc IS NOT NULL AND u.arr_utc IS NOT NULL
RETURN x.carrier AS carrier, x.origin AS airport, u.arr_utc AS arr_utc, x.dep_utc AS dep_utc
