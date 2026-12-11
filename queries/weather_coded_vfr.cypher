// Weather-coded legs that flew in VFR at both ends: legs dated $date with BTS weather delay >= 15 min whose
// scheduled departure hour at the origin and arrival hour at the destination were both VFR (IEM METAR, worst of
// the hour; BLUEPRINT "Hourly airport weather"), with the other carriers' departures that shared the same origin
// WeatherHour node and how many of them left on time (dep_delay < 15). A per-leg lookup (top 20 by weather
// minutes), not a rate. BTS "weather" is extreme weather, which may sit en route or later in the day.
MATCH (l:Leg)
WHERE l.date = date($date) AND l.weather_min >= 15
MATCH (l)-[:DEP_WEATHER]->(wd:WeatherHour {flight_cat: 'VFR'}), (l)-[:ARR_WEATHER]->(wa:WeatherHour {flight_cat: 'VFR'})
OPTIONAL MATCH (wd)<-[:DEP_WEATHER]-(o:Leg)
WHERE o.carrier <> l.carrier
WITH l, wd, wa, count(o) AS others, sum(CASE WHEN o.dep_delay < 15 THEN 1 ELSE 0 END) AS others_on_time
RETURN l.id AS leg, l.weather_min AS weather_min, l.dep_delay AS dep_delay, wd.id AS dep_hour, wd.wx AS dep_wx,
      wa.id AS arr_hour, wa.wx AS arr_wx, others, others_on_time
ORDER BY weather_min DESC, leg
LIMIT 20
