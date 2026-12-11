// Graph view: aircraft $id's FAA model (OF_MODEL), and how many other aircraft in the store share it.
MATCH (a:Aircraft {tail: $id})-[:OF_MODEL]->(m:AircraftModel)
OPTIONAL MATCH (m)<-[:OF_MODEL]-(o:Aircraft) WHERE o <> a
RETURN m {.*} AS model, count(o) AS others
