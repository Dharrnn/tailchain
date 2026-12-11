// Every airport with its coordinates, for the event-centre rule and the map. No parameters.
MATCH (a:Airport)
RETURN a.iata AS iata, a.loc.latitude AS lat, a.loc.longitude AS lon
