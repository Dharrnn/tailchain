// Graph view: the aircraft's previous flight (NEXT_ON_TAIL into leg $id), with the scheduled turn.
MATCH (l:Leg {id: $id})<-[t:NEXT_ON_TAIL]-(p:Leg)
RETURN p {.*} AS leg, t.gap_min AS gap_min
