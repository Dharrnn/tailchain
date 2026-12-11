// PREREG A3.7: every Advisory in a month store with its departure scope (SCOPES ARTCC codes and airport codes).
MATCH (a:Advisory)
OPTIONAL MATCH (a)-[:SCOPES]->(z:ARTCC)
OPTIONAL MATCH (a)-[:SCOPES]->(p:Airport)
RETURN a.id AS id, a.type AS type, a.action AS action, a.ctl_element AS ctl, a.start_utc AS start_utc,
        a.end_utc AS end_utc, a.reason_category AS reason, collect(DISTINCT z.code) AS artccs,
        collect(DISTINCT p.iata) AS airports
