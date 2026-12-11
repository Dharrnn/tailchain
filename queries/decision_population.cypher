// The legs TailChain decides (tailchain/decisions.py): every leg that arrived >= 15 min late (BTS D15) or was
// cancelled, the legs why_late answers controllable, not_controllable or untraceable.
MATCH (l:Leg)
WHERE l.cancelled OR l.arr_delay >= 15
RETURN l.id AS leg_id
ORDER BY leg_id
