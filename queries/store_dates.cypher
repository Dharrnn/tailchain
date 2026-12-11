// First and last leg date in the store, for the coverage guard (graph.require_date): a date outside this
// range answers "store X covers A..B; no data for D" instead of an empty result. One label scan, run only
// when a command's answer is empty, then cached on the connection (measured in graph.store_dates).
MATCH (l:Leg)
RETURN toString(min(l.date)) AS first, toString(max(l.date)) AS last
