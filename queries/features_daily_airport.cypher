// Scheduled departures and cancellations per (flight date, origin airport), for the event rule (PREREG.md).
// Outcome-level on purpose: the rule chooses disruption days from the cancellations that happened.
// Full label scan, one row per date x origin (about 10k rows a month). No parameters.
MATCH (l:Leg)
RETURN toString(l.date) AS date, l.origin AS origin, count(*) AS legs,
        sum(CASE WHEN l.cancelled THEN 1 ELSE 0 END) AS cancelled
