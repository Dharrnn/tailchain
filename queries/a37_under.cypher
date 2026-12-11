// PREREG A3.7: UNDER_ADVISORY links (never WAITED_DURING) of legs dated in [$lo, $hi], and each leg's ARR_WEATHER
// flight category (the destination's scheduled-arrival hour; null without a link). Offline scan of a month store.
MATCH (l:Leg)
WHERE l.date >= date($lo) AND l.date <= date($hi)
OPTIONAL MATCH (l)-[:UNDER_ADVISORY]->(a:Advisory)
OPTIONAL MATCH (l)-[:ARR_WEATHER]->(w:WeatherHour)
RETURN l.id AS id, collect(DISTINCT a.id) AS advisories, w.flight_cat AS arr_cat
