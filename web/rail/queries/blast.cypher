// Downstream reach of job $id: every later job of its resource(s), 1..6 moves forward along NEXT_ON_RESOURCE,
// and whether this job's delay reached it under the same carry rule as root_cause.cypher: every move on the way
// passes >= $threshold min (passed = delay_min - max(0, slack_min), the earlier job not cancelled). passed_in is
// the minutes the carry rule passes into that job and knock_min the same capped at its own delay (as
// cascade_multiplier.cypher; both null unless reached). A cancelled job reaches nothing by delays;
// its downstream list is the exposure (those jobs lost their resource). One row per found job.
// Params: $id, $threshold.
CYPHER 25
MATCH (l:Job {id: $id})
OPTIONAL MATCH p = (l)-[:NEXT_ON_RESOURCE*1..6]->(d:Job)
WITH l, p, d,
     p IS NOT NULL AND all(i IN range(0, coalesce(length(p), 1) - 1)
          WHERE NOT nodes(p)[i].cancelled
            AND nodes(p)[i].delay_min - CASE WHEN relationships(p)[i].slack_min > 0 THEN relationships(p)[i].slack_min
                                             ELSE 0 END >= $threshold) AS reached
WITH l, p, d, reached,
     CASE WHEN reached THEN nodes(p)[length(p) - 1].delay_min
                         - CASE WHEN last(relationships(p)).slack_min > 0 THEN last(relationships(p)).slack_min
                                ELSE 0 END END AS passed_in
ORDER BY length(p), d.sched_start, d.id
WITH l, collect(CASE WHEN d IS NOT NULL THEN {id: d.id, label: d.label, hops: length(p), sched_start: d.sched_start,
                      delay_min: d.delay_min, cancelled: d.cancelled, reached: reached, passed_in: passed_in,
                      knock_min: CASE WHEN NOT reached THEN null
                                      WHEN d.cancelled OR d.delay_min IS NULL OR passed_in < d.delay_min THEN passed_in
                                      ELSE d.delay_min END} END)
     AS downstream
RETURN l.id AS id, l.label AS label, l.delay_min AS delay_min, l.cancelled AS cancelled, downstream,
      size([x IN downstream WHERE x.reached]) AS reached,
      reduce(s = 0, x IN downstream | s + coalesce(x.knock_min, 0)) AS knock_on_min
