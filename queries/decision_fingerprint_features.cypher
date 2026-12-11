// What tailchain/similar.py needs to compute each Decision's delay fingerprint: the late (or cancelled) leg it is
// about, the root leg it found (own-cause minutes, scheduled gap after the aircraft's previous leg) and how many FAA
// programs it cites. One row per Decision; Decision.hops and Decision.verdict are read straight off the node.
MATCH (d:Decision)-[:ABOUT]->(l:Leg)
OPTIONAL MATCH (d)-[:ROOTED_AT]->(r:Leg)
OPTIONAL MATCH (r)<-[:NEXT_ON_TAIL]-(p:Leg)
OPTIONAL MATCH (d)-[c:CITES]->(:Advisory)
WITH d, l, r, p, count(c) AS cites
RETURN d.id AS id, d.verdict AS verdict, d.hops AS hops, l.arr_delay AS arr_delay, l.cancelled AS cancelled,
       toString(l.sched_dep_utc) AS sched_dep_utc,
       r.carrier_min AS carrier_min, r.nas_min AS nas_min, r.weather_min AS weather_min, r.security_min AS security_min,
       toString(r.sched_dep_utc) AS root_dep, toString(p.sched_arr_utc) AS prev_arr, cites
