// Graph view: airport $id's air route traffic control centre (IN_ARTCC).
MATCH (a:Airport {iata: $id})-[:IN_ARTCC]->(c:ARTCC)
RETURN c {.*} AS artcc
