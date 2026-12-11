// Path back along the aircraft's tail from one leg (the anchor). Returns the anchor (hops 0) and every
// upstream leg (hops 1..6) ordered by hops, with the fields the slack-aware root needs (graph.attribute):
// observed arrival delay, scheduled arrival and departure for turn slack, cancellation, BTS delay causes.
// Anchored on Leg id; the walk runs in the reverse direction from the anchor (fast; see BLUEPRINT).
// Params: $id (Leg id, e.g. 2026-09-21:AA:1234:PHL), $max_hops (int, <= 6).
MATCH (l:Leg {id: $id})
OPTIONAL MATCH p = (l)<-[:NEXT_ON_TAIL*1..6]-(u:Leg)
WHERE length(p) <= $max_hops
WITH l, collect({hops: length(p), u: u}) AS raw
WITH l, [x IN raw WHERE x.u IS NOT NULL] AS ups
UNWIND ([{hops: 0, u: l}] + ups) AS row
WITH row.hops AS hops, row.u AS u
RETURN hops,
      u.id AS leg_id,
      u.tail AS tail,
      u.carrier AS carrier,
      u.flight AS flight,
      u.origin AS origin,
      u.dest AS dest,
      u.sched_dep_utc AS sched_dep_utc,
      u.sched_arr_utc AS sched_arr_utc,
      u.dep_delay AS dep_delay,
      u.arr_delay AS arr_delay,
      u.cancelled AS cancelled,
      u.cancel_code AS cancel_code,
      u.late_aircraft_min AS late_aircraft_min,
      u.carrier_min AS carrier_min,
      u.weather_min AS weather_min,
      u.nas_min AS nas_min,
      u.security_min AS security_min
ORDER BY hops
