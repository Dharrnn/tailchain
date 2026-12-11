// Web-only: every airport with coordinates, for the replay map and the blast airport picker.
MATCH (a:Airport)
RETURN a.iata AS iata, a.name AS name, a.state AS state,
      a.tz AS tz, a.loc.latitude AS lat, a.loc.longitude AS lon
ORDER BY iata
