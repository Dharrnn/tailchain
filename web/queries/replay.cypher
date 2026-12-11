// Web-only: every leg on one operating date, for the event replay. Airports are looked up
// client-side from the airports query (no per-leg expansion: that took 3.7 s on the demo).
// The page filters by the slider time: a cancellation is known at scheduled departure,
// a delay at actual departure (the same point-in-time rule as the Python side).
// Params: $date (YYYY-MM-DD)
MATCH (l:Leg)
WHERE l.date = date($date)
RETURN l.id AS leg_id, l.tail AS tail, l.carrier AS carrier, l.flight AS flight,
      l.origin AS origin, l.dest AS dest,
      toString(l.sched_dep_utc) AS sched_dep_utc,
      toString(l.dep_utc) AS dep_utc,
      l.cancelled AS cancelled, l.cancel_code AS cancel_code,
      l.dep_delay AS dep_delay, l.arr_delay AS arr_delay
