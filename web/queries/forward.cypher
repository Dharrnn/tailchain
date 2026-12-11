// The aircraft's next legs after $id along NEXT_ON_TAIL, 1..6 hops forward (at most $max_hops), nearest first:
// what the delay could reach. With the scheduled and actual times, so the page can replay what was known at an
// instant and compare the carried minutes with what happened. Anchored on Leg id; the forward walk is fast since
// Relate 1.6.0 (docs/relate-1.6-notes.md).
MATCH (l:Leg {id: $id})
MATCH p = (l)-[:NEXT_ON_TAIL*1..6]->(d:Leg)
WHERE length(p) <= $max_hops
RETURN length(p) AS hops,
      d.id AS leg_id,
      d.tail AS tail,
      d.carrier AS carrier,
      d.flight AS flight,
      d.origin AS origin,
      d.dest AS dest,
      d.sched_dep_utc AS sched_dep_utc,
      d.sched_arr_utc AS sched_arr_utc,
      d.dep_delay AS dep_delay,
      d.arr_delay AS arr_delay,
      d.cancelled AS cancelled,
      d.cancel_code AS cancel_code,
      d.late_aircraft_min AS late_aircraft_min,
      d.carrier_min AS carrier_min,
      d.weather_min AS weather_min,
      d.nas_min AS nas_min,
      d.security_min AS security_min
ORDER BY hops
