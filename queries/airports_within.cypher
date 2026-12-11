// Airports within $radius_km of ($lat, $lon), nearest first: the region of worst_root when it is given as a centre
// and a radius (tailchain/origins.py). Params: $lat, $lon, $radius_km.
MATCH (a:Airport) WHERE a.loc IS NOT NULL
WITH a, point.distance(a.loc, point({latitude: $lat, longitude: $lon})) / 1000.0 AS km
WHERE km <= $radius_km
RETURN a.iata AS iata, round(km) AS km
ORDER BY km, iata
