// Why was job $id late, and was it controllable? TailChain's why v2 rule (PREREG A2.8) and its decision
// (tailchain/mcp.py decision_chain), written once for any domain. One row per found job.
// The walk: back along NEXT_ON_RESOURCE while each earlier job passes >= $threshold min on, passed =
// delay_min - max(0, slack_min); the root is the deepest job reached (6 moves at most). Then, in order:
//   'cancelled_inbound' the job where the walk stops departed and arrived >= $threshold late with >= $threshold
//                       inherited minutes, and its own inbound was cancelled: the cancellation is the root;
//   'cancelled_upstream' no root yet and the asked job is cancelled or >= $heavy late: the nearest cancelled
//                       earlier job, if every job between passes > 0 min on and it was scheduled to start at most
//                       $window min before the asked job;
//   'self'              the asked job itself, if late, not >= $threshold inherited, and its cause is known.
// The root's cause: a cancelled root's cancel_cause, else its largest non-inherited CAUSE (minutes, then rank);
// 'unknown' when there is none, or it is < $threshold while inherited minutes are >= $threshold.
// decision: not_yet_known ($as_of before the job ended: then nothing else is returned) | not_late | untraceable (no root, or the root's cause class
// is not controllable / not_controllable) | controllable | not_controllable.
// Params: $id, $threshold, $heavy, $window (minutes), $as_of (ISO UTC string or null).
CYPHER 25
MATCH (l:Job {id: $id})
// with $as_of, nothing about the job is known before it ended (a cancellation: before its scheduled start)
WITH l, CASE WHEN $as_of IS NULL THEN true
             WHEN l.cancelled THEN l.sched_start <= localdatetime($as_of)
             ELSE coalesce(l.end <= localdatetime($as_of), false) END AS known
WITH l, known, known AND (l.cancelled OR l.delay_min >= $threshold) AS late
OPTIONAL CALL (l, late) {
  MATCH p = (l) ((b:Job)<-[r:NEXT_ON_RESOURCE]-(a:Job)
                 WHERE NOT a.cancelled
                   AND a.delay_min - CASE WHEN r.slack_min > 0 THEN r.slack_min ELSE 0 END >= $threshold){1,6} (u:Job)
  WHERE late
  RETURN u AS w, nodes(p) AS wp
  ORDER BY length(p) DESC, u.id
  LIMIT 1
}
OPTIONAL CALL (w, wp) {
  MATCH (w)<-[:NEXT_ON_RESOURCE]-(n:Job)
  WHERE size(wp) <= 6 AND n.cancelled AND w.start_delay_min >= $threshold AND w.delay_min >= $threshold
    AND reduce(s = 0, m IN COLLECT { MATCH (w)-[c:CAUSE]->(:CauseClass {class: 'inherited'}) RETURN c.minutes }
               | s + m) >= $threshold
  RETURN n AS cn
  ORDER BY n.id
  LIMIT 1
}
OPTIONAL CALL (l, w) {
  MATCH p = (l) ((b:Job)<-[r:NEXT_ON_RESOURCE]-(a:Job)
                 WHERE NOT a.cancelled
                   AND a.delay_min - CASE WHEN r.slack_min > 0 THEN r.slack_min ELSE 0 END > 0){0,5}
                (x:Job)<-[:NEXT_ON_RESOURCE]-(c:Job)
  WHERE w IS NULL AND (l.cancelled OR l.delay_min >= $heavy) AND c.cancelled
  WITH c, p ORDER BY length(p), c.id LIMIT 1
  WITH c, p WHERE duration.inSeconds(c.sched_start, l.sched_start).seconds / 60 <= $window
  RETURN c AS cu, nodes(p) + [c] AS cup
}
WITH l, known, late, CASE WHEN cn IS NOT NULL THEN cn WHEN w IS NOT NULL THEN w WHEN cu IS NOT NULL THEN cu
                          WHEN late THEN l END AS x,
     CASE WHEN cn IS NOT NULL THEN wp + [cn] WHEN w IS NOT NULL THEN wp WHEN cu IS NOT NULL THEN cup
          ELSE [l] END AS chain,
     CASE WHEN cn IS NOT NULL THEN 'cancelled_inbound' WHEN w IS NOT NULL THEN 'walk'
          WHEN cu IS NOT NULL THEN 'cancelled_upstream' WHEN late THEN 'self' END AS rule
OPTIONAL CALL (x) {
  MATCH (x)-[c:CAUSE]->(k:CauseClass)
  WHERE k.class <> 'inherited' AND NOT x.cancelled
  RETURN k AS top, c.minutes AS top_min
  ORDER BY c.minutes DESC, k.rank, k.code
  LIMIT 1
}
OPTIONAL MATCH (cc:CauseClass {code: x.cancel_cause}) WHERE x.cancelled
WITH l, known, late, x, chain, rule, CASE WHEN x.cancelled THEN cc ELSE top END AS k, top_min,
     reduce(s = 0, m IN COLLECT { MATCH (x)-[c:CAUSE]->(:CauseClass {class: 'inherited'}) RETURN c.minutes }
            | s + m) AS inherited
WITH l, known, late, x, chain, rule, inherited, top_min,
     CASE WHEN k IS NULL OR (NOT x.cancelled AND top_min < $threshold AND inherited >= $threshold) THEN null
          ELSE k END AS k
// the asked job is its own root only if nothing upstream explains it and its own cause is known
WITH l, known, late, chain, top_min, k, inherited,
     CASE WHEN rule = 'self' AND (k IS NULL OR (NOT l.cancelled AND inherited >= $threshold)) THEN null ELSE x END AS root,
     CASE WHEN rule = 'self' AND (k IS NULL OR (NOT l.cancelled AND inherited >= $threshold)) THEN null ELSE rule END AS rule
RETURN l.id AS id, l.label AS label, CASE WHEN known THEN l.delay_min END AS delay_min,
      CASE WHEN known THEN l.cancelled END AS cancelled,
      CASE
        WHEN NOT known THEN 'not_yet_known'
        WHEN NOT late OR late IS NULL THEN 'not_late'
        WHEN root IS NULL THEN 'untraceable'
        WHEN k.class IN ['controllable', 'not_controllable'] THEN k.class
        ELSE 'untraceable'
      END AS decision,
      CASE WHEN late AND root IS NOT NULL THEN root.id END AS root_id,
      CASE WHEN late AND root IS NOT NULL THEN size(chain) - 1 END AS hops,
      CASE WHEN late THEN rule END AS rule,
      CASE WHEN late AND root IS NOT NULL THEN k.code END AS cause_code,
      CASE WHEN late AND root IS NOT NULL THEN k.label END AS cause_label,
      CASE WHEN late AND root IS NOT NULL THEN coalesce(k.class, 'unknown') END AS cause_class,
      CASE WHEN late AND root IS NOT NULL AND NOT root.cancelled THEN top_min END AS cause_minutes,
      [j IN CASE WHEN known THEN chain ELSE [] END
      | {id: j.id, label: j.label, delay_min: j.delay_min, cancelled: j.cancelled}] AS chain
