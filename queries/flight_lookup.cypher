// Carrier + flight number + date to Leg ids (one flight number can have several origins).
// Params: $carrier (IATA, e.g. 'AA'), $flight (flight number, e.g. '1234'), $date (YYYY-MM-DD).
// Leg ids are <date>:<carrier>:<flight>:<origin>. A STARTS WITH prefix on Leg(id) took ~380 ms on
// stores/2026-09.rl (consistent over repeated runs; not reproduced on a small synthetic store),
// so the origin is enumerated from Airport(iata) and each candidate id is an exact Leg(id) seek (~1 ms).
MATCH (a:Airport)
WITH collect(a.iata) AS origins
UNWIND origins AS o
MATCH (l:Leg {id: $date + ':' + $carrier + ':' + $flight + ':' + o})
RETURN l.id AS leg_id,
        l.origin AS origin,
        l.dest AS dest,
        l.sched_dep_utc AS sched_dep_utc,
        l.dep_delay AS dep_delay,
        l.arr_delay AS arr_delay,
        l.cancelled AS cancelled,
        l.cancel_code AS cancel_code,
        l.tail AS tail
ORDER BY sched_dep_utc
