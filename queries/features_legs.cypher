// Legs of one flight date with the fields needed to rebuild the tail chain in plain Python (a self-join of legs on
// tail and time, no NEXT_ON_TAIL edges), and the labels. Param: $day (YYYY-MM-DD). Anchored on the date property:
// a whole month in one statement exceeds the 256 MB single-value limit, so features.load_month loops over days.
MATCH (l:Leg) WHERE l.date = date($day)
RETURN l.id AS id, toString(l.date) AS date, l.carrier AS carrier, l.tail AS tail, l.origin AS origin,
        l.dest AS dest, l.sched_dep_utc AS sched_dep_utc, l.sched_arr_utc AS sched_arr_utc,
        l.dep_utc AS dep_utc, l.arr_utc AS arr_utc, l.dep_delay AS dep_delay, l.arr_delay AS arr_delay,
        l.cancelled AS cancelled, l.late_aircraft_min AS late_aircraft_min
