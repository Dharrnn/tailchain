// Graph view: leg $id itself, every property as stored.
MATCH (l:Leg {id: $id})
RETURN l {.*} AS leg
