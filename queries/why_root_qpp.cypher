// Own-delay root of a late leg in one Cypher 25 statement: the why v2 walk of graph.attribute (PREREG A2.8) as a
// quantified path pattern. Back from the anchor along NEXT_ON_TAIL (reverse direction) while each inbound aircraft
// passes >= $threshold min on: arrival delay minus the turn slack, slack = gap_min - the minimum turn of the leg it
// feeds (carrier x origin, else carrier, else global; graph.min_turn_params). The root is the deepest hop reached.
// Upstream-cancellation roots are not covered (graph.attribute names those); no row = no own-delay root.
// The anchor is sought in its own MATCH: inside the longer pattern Relate 1.5.0 does not use the id index on
// imported stores. Params: $id, $max_hops (<= 6), $threshold (15), $mt_ca, $mt_carrier (maps), $mt_global.
CYPHER 25
MATCH (l:Leg {id: $id})
WHERE NOT l.cancelled AND l.arr_delay >= $threshold
MATCH p = (l) ((b:Leg)<-[r:NEXT_ON_TAIL]-(a:Leg)
              WHERE NOT a.cancelled
                AND a.arr_delay - CASE WHEN r.gap_min > coalesce($mt_ca[b.carrier + ':' + b.origin], $mt_carrier[b.carrier], $mt_global)
                                       THEN r.gap_min - coalesce($mt_ca[b.carrier + ':' + b.origin], $mt_carrier[b.carrier], $mt_global)
                                       ELSE 0 END >= $threshold){1,6} (root:Leg)
WHERE length(p) <= $max_hops
RETURN root.id AS root_leg_id, length(p) AS hops
ORDER BY hops DESC
LIMIT 1
