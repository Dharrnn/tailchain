// Airport pairs within $radius_km (great-circle distance via point.distance), each airport with itself.
// Neighbourhood for the event-centre rule (PREREG.md): centre = origin with the most excess cancellations
// among the airports in its neighbourhood. Params: $radius_km. A cartesian over ~350 airports, once per run.
MATCH (a:Airport), (b:Airport)
WHERE point.distance(a.loc, b.loc) <= $radius_km * 1000
RETURN a.iata AS origin, b.iata AS near
