// Why a leg has no Decision (the precedents tool's in-band error): is the leg in the store, was it late, and does the
// store hold any Decision at all (tailchain decisions writes them).
OPTIONAL MATCH (l:Leg {id: $id})
WITH l
OPTIONAL MATCH (d:Decision)
WITH l, d LIMIT 1
RETURN l IS NOT NULL AS leg, l.arr_delay AS arr_delay, l.cancelled AS cancelled, d IS NOT NULL AS decisions
