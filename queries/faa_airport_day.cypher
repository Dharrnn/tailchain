// For an airport-day: the FAA ground stops and ground delay programs targeting $airport with UTC date $date
// (new programs and revisions; cancellations are not programs), and the legs under each by the BLUEPRINT rule
// (UNDER_ADVISORY) with their delay: how many, how many cancelled, BTS NAS minutes on them, and the mean
// arrival delay of those that arrived. One row per advisory, earliest first. An association by the published
// rule, not a measured cause: BTS does not say which program delayed a leg.
MATCH (a:Airport {iata: $airport})<-[:TARGETS]-(x:Advisory)
WHERE x.date = date($date) AND x.action <> 'CNX'
OPTIONAL MATCH (x)<-[:UNDER_ADVISORY]-(l:Leg)
WITH x, collect(l) AS legs
WITH x, legs, [l IN legs WHERE l.arr_delay IS NOT NULL] AS arrived
RETURN x.id AS advisory, x.type AS type, x.action AS action, toString(x.start_utc) AS start_utc,
        toString(x.end_utc) AS end_utc, x.reason_category AS reason_category, x.reason_text AS reason_text,
        x.scope_tier AS scope_tier, x.program_rate AS program_rate, x.max_delay AS max_delay, x.avg_delay AS avg_delay,
        size(legs) AS legs_under, size([l IN legs WHERE l.cancelled]) AS cancelled,
        size([l IN legs WHERE l.nas_min > 0]) AS legs_with_nas_min,
        reduce(s = 0, l IN legs | s + coalesce(l.nas_min, 0)) AS nas_min,
        CASE WHEN size(arrived) = 0 THEN null
             ELSE round(toFloat(reduce(s = 0, l IN arrived | s + l.arr_delay)) / size(arrived), 1) END AS mean_arr_delay
ORDER BY start_utc, advisory
