// Late-aircraft departures of one airport-day: legs from $iata dated $date (scheduled local date), not cancelled,
// with BTS late_aircraft_min >= 15. The population of origins_at / worst_root (tailchain/origins.py), whose roots
// are then traced one by one with why_late.cypher. Anchored on Airport(iata); params: $iata, $date (YYYY-MM-DD).
MATCH (a:Airport {iata: $iata})<-[:FROM]-(l:Leg)
WHERE l.date = date($date) AND NOT l.cancelled AND l.late_aircraft_min >= 15
RETURN l.id AS leg_id, l.tail AS tail, l.late_aircraft_min AS late_aircraft_min
ORDER BY leg_id
