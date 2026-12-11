// Centre of an airport by IATA code, for `blast` (point lookup, anchored on Airport(iata)).
// Params: $iata. Returns zero or one row.
MATCH (a:Airport {iata: $iata})
RETURN a.iata AS iata, a.name AS name, a.loc.latitude AS lat, a.loc.longitude AS lon
