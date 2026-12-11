// Regional-feeder contagion into a marketing carrier's banks: at hub $hub on $date, each $carrier bank that a
// feeder operated by another carrier (a regional sold as $carrier, via MARKETED_BY) reached >= 15 min late, with
// the bank's own-metal departures (OPERATED_BY) that left >= 15 min late and the next leg each of those
// aircraft flew (NEXT_ON_TAIL) with its arrival delay. Six relationship types in one walk:
// Leg-ARRIVES_IN->Bank-AT_HUB/BANK_OF->, Bank<-DEPARTS_IN-Leg-OPERATED_BY->Carrier, Leg-NEXT_ON_TAIL->Leg.
// Descriptive rows, not a causal estimate.
MATCH (:Airport {iata: $hub})<-[:AT_HUB]-(b:Bank)-[:BANK_OF]->(c:Carrier {code: $carrier})
WHERE b.date = date($date)
MATCH (f:Leg)-[:ARRIVES_IN]->(b)
WHERE f.carrier <> c.code AND f.arr_delay >= 15
WITH b, c, count(DISTINCT f) AS late_regional_feeders
OPTIONAL MATCH (b)<-[:DEPARTS_IN]-(d:Leg)-[:OPERATED_BY]->(c)
WHERE d.dep_delay >= 15
OPTIONAL MATCH (d)-[:NEXT_ON_TAIL]->(n:Leg)
RETURN b.id AS bank, toString(b.dep_first_utc) AS dep_first_utc, b.departures AS departures, late_regional_feeders,
        collect({departure: d.id, dep_delay: d.dep_delay, next: n.id, next_arr_delay: n.arr_delay}) AS late_own_metal
ORDER BY bank
