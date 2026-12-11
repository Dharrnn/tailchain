// The weather at leg $id's departure hour: its origin's IEM ASOS WeatherHour of the scheduled departure (DEP_WEATHER;
// no row if that hour has no observation).
MATCH (:Leg {id: $id})-[:DEP_WEATHER]->(w:WeatherHour)
RETURN toString(w.hour_utc) AS hour_utc, w.flight_cat AS flight_cat, w.vis_sm AS vis_sm, w.ceiling_ft AS ceiling_ft,
      w.wind_kt AS wind_kt, w.gust_kt AS gust_kt, w.wx AS wx
