// Marketing (codeshare) carrier + flight number + date to Leg ids: the number on the ticket (AA5376) for a leg
// another carrier operates (OH5376). Same columns as flight_lookup, plus operating = operating carrier + flight, and both carriers' names.
// Params: $carrier (marketing IATA, e.g. 'AA'), $flight (integer, e.g. 5376), $date (YYYY-MM-DD).
// Anchors on the Carrier node, then its MARKETED_BY edges with the flight number, then the date.
MATCH (c:Carrier {code: $carrier})<-[m:MARKETED_BY {flight: $flight}]-(l:Leg)
WHERE l.date = date($date)
OPTIONAL MATCH (l)-[:OPERATED_BY]->(oc:Carrier)
RETURN l.id AS leg_id,
        l.origin AS origin,
        l.dest AS dest,
        l.sched_dep_utc AS sched_dep_utc,
        l.dep_delay AS dep_delay,
        l.arr_delay AS arr_delay,
        l.cancelled AS cancelled,
        l.cancel_code AS cancel_code,
        l.tail AS tail,
        l.carrier + toString(l.flight) AS operating,
        c.name AS marketing_name,
        oc.name AS operating_name
ORDER BY sched_dep_utc
