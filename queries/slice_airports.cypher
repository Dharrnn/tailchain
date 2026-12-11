// Every airport with its coordinates, for building a day store (graph.build_day_store). Full scan, offline.
MATCH (a:Airport)
RETURN a.iata AS iata, a.name AS name, a.state AS state, a.tz AS tz,
      a.loc.latitude AS lat, a.loc.longitude AS lon
