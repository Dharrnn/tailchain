// Legs by id ($ids), with the scheduled times and delays a drawing needs (the what-if's two rotations).
UNWIND $ids AS id
MATCH (l:Leg {id: id})
RETURN l.id AS leg_id, l.carrier AS carrier, l.flight AS flight, l.tail AS tail, l.origin AS origin, l.dest AS dest,
      l.sched_dep_utc AS sched_dep_utc, l.sched_arr_utc AS sched_arr_utc, l.dep_delay AS dep_delay, l.arr_delay AS arr_delay,
      l.cancelled AS cancelled
