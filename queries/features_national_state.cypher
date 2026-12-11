// National and carrier-national cancelled share at t (PREREG amendment 2, A2.2): the check of
// features.AirportState.national. One row per key. Params: $keys = [{tb, car}] (tb = t rounded down to 5 min, ISO),
// $d0 / $d1 (FlightDate bounds covering every window), $reveal_min. Window (tb - 120 min, tb]. A label scan on the
// date range, collected once, then one filter per key (used on the 2,000-leg parity sample, not in the backtest).
MATCH (x:Leg) WHERE x.date >= date($d0) AND x.date <= date($d1)
WITH collect(x) AS legs
UNWIND $keys AS k
WITH k, legs, localdatetime(k.tb) AS tb, duration({minutes: $reveal_min}) AS rv
WITH k, tb, rv, [x IN legs WHERE x.sched_dep_utc > tb - duration({minutes: 120}) AND x.sched_dep_utc <= tb] AS w
RETURN k.tb AS tb, k.car AS car, size(w) AS na,
        size([x IN w WHERE x.cancelled AND x.sched_dep_utc + rv <= tb]) AS nc,
        size([x IN w WHERE x.carrier = k.car]) AS ca,
        size([x IN w WHERE x.carrier = k.car AND x.cancelled AND x.sched_dep_utc + rv <= tb]) AS cc
