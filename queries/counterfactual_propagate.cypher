// One propagation step of the carry rule (tailchain/counterfactual.py), run on the in-memory what-if store inside its
// transaction. For every NEXT_ON_TAIL edge u -> l: what u's current arrival delay passes on is
// max(0, max(0, u.arr) - max(0, gap_min - l.mt)) (the walk's carry rule; a cancelled or diverted u passes 0);
// l moves by (passed now - l.p0) and is never earlier than on time (or than its observed early value):
// arr = max(arr0 + delta, min(arr0, 0)), the same for dep. Returns how many legs changed (0 = fixed point).
MATCH (u:Leg)-[r:NEXT_ON_TAIL]->(l:Leg)
WITH l, CASE WHEN u.cancelled OR u.arr IS NULL OR u.arr < 0 THEN 0 ELSE u.arr END AS late,
     CASE WHEN r.gap_min - l.mt > 0 THEN r.gap_min - l.mt ELSE 0 END AS slack
WITH l, (CASE WHEN late - slack > 0 THEN late - slack ELSE 0 END) - l.p0 AS delta
WITH l, CASE WHEN l.arr0 IS NULL THEN null
             WHEN l.arr0 + delta > (CASE WHEN l.arr0 < 0 THEN l.arr0 ELSE 0 END) THEN l.arr0 + delta
             ELSE (CASE WHEN l.arr0 < 0 THEN l.arr0 ELSE 0 END) END AS arr_new,
        CASE WHEN l.dep0 IS NULL THEN null
             WHEN l.dep0 + delta > (CASE WHEN l.dep0 < 0 THEN l.dep0 ELSE 0 END) THEN l.dep0 + delta
             ELSE (CASE WHEN l.dep0 < 0 THEN l.dep0 ELSE 0 END) END AS dep_new
WHERE coalesce(l.arr, -99999) <> coalesce(arr_new, -99999) OR coalesce(l.dep, -99999) <> coalesce(dep_new, -99999)
SET l.arr = arr_new, l.dep = dep_new
RETURN count(l) AS changed
