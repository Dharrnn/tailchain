// Live replay heartbeat: the one (:Replay) node the writer (tailchain replay) updates in every commit.
// seq: commit number; sim_until: simulated UTC time the store is complete up to; wall_ms: writer's wall clock
// (epoch ms) just before that commit; done: true on the last commit. No rows until the replay store is prepared.
MATCH (r:Replay)
RETURN r.day AS day, r.seq AS seq, toString(r.sim_until) AS sim_until, r.wall_ms AS wall_ms, r.done AS done,
       r.step_min AS step_min, toString(r.start) AS start, toString(r.end) AS end
