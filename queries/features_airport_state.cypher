// Airport state at t (PREREG amendment 2, A2.2) by direct counts over FROM / TO: the check of features.AirportState.
// One row per key. Params: $groups = [{a: IATA, keys: [{tb, car, sdep}]}] (tb = t rounded down to 5 min, ISO;
// car = carrier or null; sdep = the anchor's scheduled departure or null), $d0 / $d1 (FlightDate bounds of the legs
// read; they must cover every window), $reveal_min (0 = PREREG rule, 60 = R1). Windows are (tb - 120 min, tb], and
// (tb - 360 min, tb] for the 6-hour cancelled share. Anchored on Airport(iata); one FROM and one TO expansion per
// airport.
UNWIND $groups AS g
MATCH (ap:Airport {iata: g.a})
OPTIONAL MATCH (ap)<-[:FROM]-(x:Leg) WHERE x.date >= date($d0) AND x.date <= date($d1)
WITH g, ap, collect(x) AS deps
OPTIONAL MATCH (ap)<-[:TO]-(y:Leg) WHERE y.date >= date($d0) AND y.date <= date($d1)
WITH g, deps, collect(y) AS arrs
UNWIND g.keys AS k
WITH g.a AS airport, k, localdatetime(k.tb) AS tb, deps, arrs, duration({minutes: $reveal_min}) AS rv
WITH airport, k, tb, rv, deps, arrs, tb - duration({minutes: 120}) AS lo
WITH airport, k, tb, rv, deps,
        [x IN deps WHERE x.sched_dep_utc > lo AND x.sched_dep_utc <= tb] AS w,
        [x IN deps WHERE x.sched_dep_utc > tb - duration({minutes: 360}) AND x.sched_dep_utc <= tb] AS w6,
        [x IN deps WHERE NOT x.cancelled AND x.dep_utc IS NOT NULL AND x.dep_utc > lo AND x.dep_utc <= tb] AS act,
        [y IN arrs WHERE y.arr_utc IS NOT NULL AND y.arr_delay IS NOT NULL AND y.arr_utc > lo AND y.arr_utc <= tb] AS land,
        [y IN arrs WHERE y.sched_arr_utc > lo AND y.sched_arr_utc <= tb] AS sa
WITH airport, k, tb, rv, deps, w, w6, act, land, sa,
        [x IN w WHERE NOT (x.cancelled AND x.sched_dep_utc + rv <= tb)
                  AND (x.cancelled OR x.dep_utc IS NULL OR x.dep_utc > tb)] AS ovd
RETURN airport, k.tb AS tb, k.car AS car, k.sdep AS sdep,
        size(w) AS n_sched,
        size([x IN w WHERE x.cancelled AND x.sched_dep_utc + rv <= tb]) AS n_cxl,
        size(ovd) AS n_ovd,
        reduce(s = 0, x IN ovd | s + duration.inSeconds(x.sched_dep_utc, tb).seconds / 60) AS ovd_sum,
        size(act) AS n_dep,
        reduce(s = 0, x IN act | s + coalesce(x.dep_delay, 0)) AS sdel,
        size([x IN act WHERE coalesce(x.dep_delay, 0) >= 30]) AS n30,
        size(land) AS n_arr,
        reduce(s = 0, y IN land | s + y.arr_delay) AS adel,
        size([y IN land WHERE y.arr_delay >= 60]) AS n60,
        size(sa) AS n_sarr,
        size([y IN sa WHERE y.cancelled AND y.sched_dep_utc + rv <= tb]) AS sarr_cxl,
        size([y IN sa WHERE NOT (y.cancelled AND y.sched_dep_utc + rv <= tb)
                        AND (y.cancelled OR y.arr_utc IS NULL OR y.arr_utc > tb)]) AS sarr_open,
        size(w6) AS n6,
        size([x IN w6 WHERE x.cancelled AND x.sched_dep_utc + rv <= tb]) AS c6,
        size([x IN w WHERE x.carrier = k.car]) AS car_n,
        size([x IN w WHERE x.carrier = k.car AND x.cancelled AND x.sched_dep_utc + rv <= tb]) AS car_c,
        CASE WHEN k.sdep IS NULL THEN null
             ELSE size([x IN deps WHERE x.sched_dep_utc >= localdatetime(k.sdep) - duration({minutes: 30})
                        AND x.sched_dep_utc <= localdatetime(k.sdep) + duration({minutes: 30})]) END AS bank
