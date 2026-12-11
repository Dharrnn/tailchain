// Cascade multiplier of a whole store, by the origin's cause class. An origin is a job >= $threshold late whose
// delay no inbound passes on (no earlier job of its resource passes >= $threshold min into it): its delay started
// there. From each origin, the carry rule of root_cause.cypher runs forward 1..6 moves while every move passes
// >= $threshold min; each job reached gets knock-on minutes = the minutes passed into it, capped at its own delay.
// multiplier = (origin minutes + knock-on minutes) / origin minutes: how many minutes of lateness on the resource's
// jobs each minute that started at an origin became. Descriptive accounting along the sequence, not causation.
// cause_class: the origin's largest non-inherited cause, as root_cause.cypher picks it; 'uncoded' when none.
// Params: $threshold.
CYPHER 25
MATCH (o:Job)
WHERE NOT o.cancelled AND o.delay_min >= $threshold
  AND NOT EXISTS { MATCH (o)<-[r:NEXT_ON_RESOURCE]-(a:Job)
                   WHERE NOT a.cancelled
                     AND a.delay_min - CASE WHEN r.slack_min > 0 THEN r.slack_min ELSE 0 END >= $threshold }
CALL (o) {
  OPTIONAL MATCH (o)-[c:CAUSE]->(k:CauseClass) WHERE k.class <> 'inherited'
  WITH k ORDER BY c.minutes DESC, k.rank, k.code LIMIT 1
  RETURN coalesce(k.class, 'uncoded') AS cause_class
}
CALL (o) {
  OPTIONAL MATCH p = (o) ((a:Job)-[r:NEXT_ON_RESOURCE]->(b:Job)
                          WHERE NOT a.cancelled
                            AND a.delay_min - CASE WHEN r.slack_min > 0 THEN r.slack_min ELSE 0 END >= $threshold){1,6}
                         (d:Job)
  WITH d, nodes(p)[length(p) - 1].delay_min
          - CASE WHEN last(relationships(p)).slack_min > 0 THEN last(relationships(p)).slack_min ELSE 0 END AS passed
  WITH d, max(CASE WHEN d.cancelled OR d.delay_min IS NULL OR passed < d.delay_min THEN passed
                   ELSE d.delay_min END) AS knock
  RETURN count(d) AS reached, coalesce(sum(knock), 0) AS knock_on
}
WITH cause_class, count(o) AS origins, sum(o.delay_min) AS origin_min, sum(reached) AS reached,
     sum(knock_on) AS knock_on_min
RETURN cause_class, origins, origin_min, reached, knock_on_min,
      round(toFloat(origin_min + knock_on_min) / origin_min, 3) AS multiplier
ORDER BY origins DESC
