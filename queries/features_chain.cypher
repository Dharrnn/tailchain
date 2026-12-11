// Point-in-time upstream chain features for a batch of anchor legs (one row per anchor).
// Prediction time t = anchor sched_dep_utc - 120 min. An upstream leg's status is read only if it is known at t:
//   a cancellation, once its scheduled departure <= t; a landed arrival delay, if arr_utc <= t;
//   an airborne departure delay, if dep_utc <= t (and not landed). Nothing else from upstream legs is read.
// Chain: up to 6 hops back along NEXT_ON_TAIL (reverse direction from the anchor, as in why_late.cypher).
// Propagation (max-plus, from the furthest hop inwards): carry = max(0, max(delay_h, carry) - max(0, turn_h - min_turn)),
// where turn_h is the scheduled turn between hop h and the leg below it; the final carry is the delay that reaches the anchor.
// Params: $ids (anchor leg ids), $min_turn (minutes, 50), $footprint (IATA list of event-affected airports, may be empty), $lead_min (prediction lead, 120 in the primary run), $max_hops (1..6, 6 in the primary run), $reveal_min
// (0 = PREREG rule; 60 = amendment-2 R1: a cancellation is known only at sched_dep + 60 min, before that it looks
// overdue). Amendment 1 adds $lead_min and $max_hops (defaults reproduce the primary run) and returns the chain's
// airports. The anchor's distance from the centre is looked up by the caller (features_airports_near), not here:
// a FROM expansion in this statement made it 300x slower on the store.
// Amendment 2 (PREREG A2.1) adds the status of each hop at t: CXL (cancellation known), ARR (landed), AIR (airborne),
// OVD (not cancelled as far as is known, scheduled to have left, not departed; lower bound t - sched_dep),
// DUE (the rest), and returns the raw (unscaled) g2 fields; features.x_g2_new scales them. Mirror: features.python_chain.
UNWIND $ids AS aid
MATCH (l:Leg {id: aid})
WITH l, l.sched_dep_utc - duration({minutes: $lead_min}) AS t
OPTIONAL MATCH p = (l)<-[:NEXT_ON_TAIL*1..6]-(u:Leg)
WHERE length(p) <= $max_hops
WITH l, t, collect(p) AS paths
WITH l, t, [p IN paths | {h: length(p), u: nodes(p)[-1], tb: relationships(p)[-1].gap_min}] AS raw
WITH l, t, size(raw) AS k, raw
WITH l, t, k, [h IN range(1, k) | [x IN raw WHERE x.h = h][0]] AS byh
WITH l, t, k, [x IN byh | {
  org: x.u.origin, dst: x.u.dest, tb: x.tb,
  cxl: x.u.cancelled AND x.u.sched_dep_utc + duration({minutes: $reveal_min}) <= t,
  d: CASE WHEN x.u.cancelled THEN null
          WHEN x.u.arr_utc IS NOT NULL AND x.u.arr_utc <= t THEN x.u.arr_delay
          WHEN x.u.dep_utc IS NOT NULL AND x.u.dep_utc <= t THEN x.u.dep_delay
          ELSE null END,
  st: CASE WHEN x.u.cancelled AND x.u.sched_dep_utc + duration({minutes: $reveal_min}) <= t THEN 'CXL'
           WHEN NOT x.u.cancelled AND x.u.arr_utc IS NOT NULL AND x.u.arr_utc <= t THEN 'ARR'
           WHEN NOT x.u.cancelled AND x.u.dep_utc IS NOT NULL AND x.u.dep_utc <= t THEN 'AIR'
           WHEN x.u.sched_dep_utc <= t THEN 'OVD'
           ELSE 'DUE' END,
  lb: duration.inSeconds(x.u.sched_dep_utc, t).seconds / 60,
  sarr: duration.inSeconds(t, x.u.sched_arr_utc).seconds / 60
}] AS hops
WITH l, k, hops, [e IN hops | e + {dz: CASE WHEN e.d IS NULL OR e.d < 0 THEN 0 ELSE e.d END,
                                   s: CASE WHEN e.tb - $min_turn > 0 THEN e.tb - $min_turn ELSE 0 END,
                                   fl: e.st IN ['ARR', 'AIR']}] AS els0
WITH l, k, hops, [e IN els0 | e + {est: CASE WHEN e.fl THEN e.d WHEN e.st = 'OVD' THEN e.lb ELSE 0 END}] AS els
WITH l, k, hops, els,
     head([i IN range(0, k - 1) WHERE els[i].st = 'CXL'] + [k]) AS e0,
     head([i IN range(0, k - 1) WHERE els[i].st <> 'CXL'] + [k]) AS run
WITH l, k, hops, els, e0, run,
     reduce(c = 0, e IN reverse(els[1..e0]) |
       CASE WHEN (CASE WHEN e.fl THEN e.est WHEN e.est > c THEN e.est ELSE c END) > e.s
            THEN (CASE WHEN e.fl THEN e.est WHEN e.est > c THEN e.est ELSE c END) - e.s ELSE 0 END) AS c1
WITH l, k, hops, els, e0, run, c1,
     CASE WHEN e0 = 0 THEN 0
          WHEN (CASE WHEN els[0].fl THEN els[0].est WHEN els[0].est > c1 THEN els[0].est ELSE c1 END) > els[0].s
          THEN (CASE WHEN els[0].fl THEN els[0].est WHEN els[0].est > c1 THEN els[0].est ELSE c1 END) - els[0].s
          ELSE 0 END AS carry2
RETURN l.id AS id, l.origin AS origin,
       [e IN els | e.org] + [e IN els | e.dst] AS airports,
       k AS hops_upstream,
       CASE WHEN k > 0 THEN 1 ELSE 0 END AS has_prev,
       CASE WHEN k > 0 AND (els[0].cxl OR els[0].d IS NOT NULL) THEN 1 ELSE 0 END AS prev_known,
       CASE WHEN k > 0 AND els[0].cxl THEN 1 ELSE 0 END AS prev_cancel_known,
       CASE WHEN k > 0 THEN els[0].dz ELSE 0 END AS prev_delay_pos,
       CASE WHEN k > 0 THEN els[0].tb ELSE 0 END AS gap_1,
       size([e IN els WHERE e.cxl OR e.d IS NOT NULL]) AS n_known,
       size([e IN els WHERE e.cxl]) AS n_cancel_known,
       reduce(s = 0, e IN els | s + e.dz) AS cum_delay_known,
       size([e IN els WHERE e.org IN $footprint OR e.dst IN $footprint]) AS footprint_hops,
       reduce(c = 0, e IN reverse(els) | CASE WHEN (CASE WHEN e.dz > c THEN e.dz ELSE c END) > e.s
            THEN (CASE WHEN e.dz > c THEN e.dz ELSE c END) - e.s ELSE 0 END) AS incoming_after_slack,
       CASE WHEN k > 0 AND els[0].st = 'CXL' THEN 1 ELSE 0 END AS st1_cxl,
       CASE WHEN k > 0 AND els[0].st = 'ARR' THEN 1 ELSE 0 END AS st1_arr,
       CASE WHEN k > 0 AND els[0].st = 'AIR' THEN 1 ELSE 0 END AS st1_air,
       CASE WHEN k > 0 AND els[0].st = 'OVD' THEN 1 ELSE 0 END AS st1_ovd,
       CASE WHEN k > 0 AND els[0].st = 'DUE' THEN 1 ELSE 0 END AS st1_due,
       CASE WHEN k > 0 AND els[0].st = 'OVD' THEN els[0].lb ELSE 0 END AS ovd1,
       run AS cxrun,
       CASE WHEN run > 0 AND els[run - 1].org <> l.origin THEN 1 ELSE 0 END AS oop,
       CASE WHEN run > 0 AND els[run - 1].org = l.origin THEN 1 ELSE 0 END AS inpos,
       size([e IN els WHERE e.fl AND e.d >= 15]) AS n_late,
       size([e IN els WHERE e.fl AND e.d < 15]) AS n_ontime,
       size([e IN els WHERE e.st = 'OVD']) AS n_ovd,
       size([e IN els WHERE e.st = 'DUE']) AS n_due,
       carry2,
       CASE WHEN k > 0 AND els[0].st <> 'CXL'
            THEN (CASE WHEN els[0].fl THEN els[0].est WHEN els[0].est > c1 THEN els[0].est ELSE c1 END) - (els[0].tb - $min_turn)
            ELSE 0 END AS proj,
       reduce(m = 0, e IN els | CASE WHEN e.est > m THEN e.est ELSE m END) AS maxest,
       CASE WHEN k > 0 THEN els[0].sarr ELSE 0 END AS sarr1_rel,
       CASE WHEN k > 0 THEN els[0].org ELSE null END AS h1_org
