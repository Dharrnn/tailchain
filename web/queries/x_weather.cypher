// Graph view: the weather hour at each end of leg $id (DEP_WEATHER at the departure hour, ARR_WEATHER at the arrival hour).
MATCH (l:Leg {id: $id})-[r:DEP_WEATHER|ARR_WEATHER]->(w:WeatherHour)
RETURN type(r) AS rel, w {.*} AS hour
ORDER BY rel DESC
