// PREREG A3.7: each airport's ARTCC (FAA NASR IN_ARTCC).
MATCH (p:Airport)-[:IN_ARTCC]->(z:ARTCC)
RETURN p.iata AS airport, z.code AS artcc
