// A claim file's context, added to trip $trip in your own graph just before it is exported (web/lib/trips.mjs,
// `tailchain claim`): the statements behind each verdict with their SHA-256 ($queries: [{file, sha256, text}]), and the
// US DOT commitment with its source. It says when the commitment applies; it does not say anything is owed.
MATCH (t:Trip {id: $trip})
MERGE (c:Commitment {id: 'us-dot-meal-3h'})
SET c.text = 'The ten largest US airlines commit to providing a meal or a meal voucher when a delay the airline controls keeps a passenger waiting 3 hours or more.',
    c.applies_when = "Only when the delay is the airline's own (TailChain's verdict: controllable) and the wait runs 3 hours or more. Not for air traffic (NAS), weather or security delays. This file says whose delay it was. It does not say anything is owed.",
    c.source = 'US DOT, Airline Customer Service Dashboard',
    c.url = 'https://www.transportation.gov/airconsumer/airline-customer-service-dashboard/meal-or-meal-cashvoucher-when-flight-delay-results',
    c.updated = '2025-09-11'
MERGE (t)-[:COMMITMENT]->(c)
WITH t
OPTIONAL MATCH (t)-[:HAS_DECISION]->(d:Decision)
WITH t, collect(d) AS ds
UNWIND $queries AS q
MERGE (x:Query {file: q.file})
SET x.sha256 = q.sha256, x.text = q.text
FOREACH (d IN ds | MERGE (d)-[:COMPUTED_BY]->(x))
RETURN t.id AS trip, size(ds) AS decisions, count(x) AS queries
