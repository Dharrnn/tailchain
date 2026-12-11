// The aircraft flying leg $id (FLOWN_BY), its FAA registry model (OF_MODEL), the operating carrier and the carrier
// the leg was sold as (MARKETED_BY). One row; the registry fields are null for a tail the registry does not match.
MATCH (l:Leg {id: $id})
OPTIONAL MATCH (l)-[:FLOWN_BY]->(a:Aircraft)
OPTIONAL MATCH (a)-[:OF_MODEL]->(m:AircraftModel)
OPTIONAL MATCH (l)-[:OPERATED_BY]->(o:Carrier)
OPTIONAL MATCH (l)-[:MARKETED_BY]->(s:Carrier)
RETURN l.tail AS tail, a.year_mfr AS year_mfr, m.mfr AS mfr, m.model AS model, m.code AS model_code,
      o.name AS operator, s.code AS sold_as, s.name AS sold_as_name
LIMIT 1
