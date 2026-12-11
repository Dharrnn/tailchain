// Legs dated in [$lo, $hi] (YYYY-MM-DD) with the fields the late-aircraft re-attribution needs (graph.reattribution,
// PREREG A2.9). Offline scan of a month store, read a few days at a time (a whole month is too large one value).
MATCH (l:Leg)
WHERE l.date >= date($lo) AND l.date <= date($hi)
RETURN l.id AS id, l.tail AS tail, l.origin AS origin, l.dest AS dest,
      l.sched_dep_utc AS sched_dep_utc, l.sched_arr_utc AS sched_arr_utc,
      l.cancelled AS cancelled, l.diverted AS diverted, l.arr_delay AS arr_delay,
      l.late_aircraft_min AS late_aircraft_min, l.carrier_min AS carrier_min, l.weather_min AS weather_min,
      l.nas_min AS nas_min, l.security_min AS security_min
