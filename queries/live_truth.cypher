// What really happened to every leg of a store (read from the un-replayed day store), for scoring live alerts
// (live.score): departure delay and cancellation, with the leg date for the base rate.
MATCH (l:Leg)
RETURN l.id AS leg_id, toString(l.date) AS date, l.dep_delay AS dep_delay, l.cancelled AS cancelled
