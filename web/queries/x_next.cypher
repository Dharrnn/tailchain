// Graph view: the aircraft's next flight (NEXT_ON_TAIL out of leg $id), with the scheduled turn.
MATCH (l:Leg {id: $id})-[t:NEXT_ON_TAIL]->(n:Leg)
RETURN n {.*} AS leg, t.gap_min AS gap_min
