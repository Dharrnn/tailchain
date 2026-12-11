// Legs dated in [$lo, $hi] (YYYY-MM-DD), every property, for building a day store (graph.build_day_store).
// Offline slice of the month store: the chain context of one day is its neighbouring days.
MATCH (l:Leg)
WHERE l.date >= date($lo) AND l.date <= date($hi)
RETURN l.id AS id, l.date AS date, l.carrier AS carrier, l.flight AS flight, l.tail AS tail,
      l.origin AS origin, l.dest AS dest, l.sched_dep_utc AS sched_dep_utc, l.sched_arr_utc AS sched_arr_utc,
      l.dep_utc AS dep_utc, l.arr_utc AS arr_utc, l.dep_delay AS dep_delay, l.arr_delay AS arr_delay,
      l.cancelled AS cancelled, l.cancel_code AS cancel_code, l.diverted AS diverted,
      l.late_aircraft_min AS late_aircraft_min, l.carrier_min AS carrier_min, l.weather_min AS weather_min,
      l.nas_min AS nas_min, l.security_min AS security_min
