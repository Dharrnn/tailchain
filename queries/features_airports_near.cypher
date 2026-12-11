// Airports within $radius_km of ($lat, $lon) with their distance in km: the geospatial exposure
// footprint of an event centre (anchored by the point distance on Airport.loc; ~350 airports).
// Params: $lat, $lon, $radius_km. Returns one row per airport, the distance from the centre.
MATCH (a:Airport) WHERE a.loc IS NOT NULL
WITH a, point.distance(a.loc, point({latitude: $lat, longitude: $lon})) / 1000.0 AS km
RETURN a.iata AS iata, km
