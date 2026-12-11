// Web-only: disruption events (named centre and radius) drawn as rings on the replay map.
MATCH (e:Event)
RETURN e.id AS id, e.name AS name, e.kind AS kind,
      toString(e.start_utc) AS start_utc, toString(e.end_utc) AS end_utc,
      e.center.latitude AS lat, e.center.longitude AS lon, e.radius_km AS radius_km
ORDER BY start_utc
