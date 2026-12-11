// Your trips: the private store's operations (spec 11 §3, graph 03 §6), on any RelateDb: the trips worker hands it
// the OPFS store `opfs://tailchain-trips` (or an in-memory one), the Node tests an in-memory one. Every write is one
// transaction (begin … commit, rollback on error), so it lands whole or not at all. The shared statements
// (memory_trip, memory_record, claim_extras) come from queries/ as `texts`; the ones below are this store's own.
// No DOM, no fetch.

export const BY = 'me';                      // the Decision id is why:<leg id>@me
export const DEFAULT_TRIP = 'My trip';
export const STATEMENTS = ['memory_trip', 'memory_record', 'claim_extras'];
export const DECISION_FILES = ['queries/why_late.cypher', 'queries/why_root_qpp.cypher'];
// tailchain/decisions.py METHOD, verbatim (every Decision carries it; a Node test pins it to demo.decision_meta.method)
export const METHOD = 'why_late: slack-aware root (graph.attribute, why v2, PREREG A2.8), the root cross-checked by bts-codes-v1 '
  + 'and by the Cypher 25 quantified path pattern';
// The leg columns a Decision's CHAIN keeps (why_late.cypher's, BTS's own minutes among them): tailchain/memory.py
export const CHAIN_KEYS = ['tail', 'origin', 'dest', 'sched_dep_utc', 'sched_arr_utc', 'dep_delay', 'arr_delay', 'cancelled',
  'cancel_code', 'late_aircraft_min', 'carrier_min', 'weather_min', 'nas_min', 'security_min'];

export const decisionId = (legId, by = BY) => `why:${legId}@${by}`;

// memory_record.cypher's parameters from an answer (res: why(), d: decisionChain()) and the root leg's root_waits rows:
// tailchain/memory.py params(), line for line. The CHAIN goes to every leg the walk read (res.path, hops 0..6), not
// only the verdict path (d.chain).
export function recordParams({ res, d }, waits, { by = BY, trip = null, queryHash }) {
  const root = d.root ?? {};
  const leg = res.leg_id;
  return {
    id: decisionId(leg, by), leg, verdict: d.decision, cause: root.cause ?? null, root_leg_id: root.leg_id ?? null,
    hops: root.hops_back ?? null, method: METHOD, query_hash: queryHash, by, trip,
    chain: res.path.map((h) => ({ hops: h.hops, leg: { leg_id: h.leg_id, flight: `${h.carrier}${h.flight}`, date: h.leg_id.slice(0, 10),
      ...Object.fromEntries(CHAIN_KEYS.map((k) => [k, h[k] ?? null])) } })),
    cites: (waits ?? []).map((w) => ({ overlap_min: w.overlap_min,
      ref: Object.fromEntries(Object.entries(w).filter(([k]) => k !== 'overlap_min')) })),
  };
}
// The LegRef memory_trip adds to the trip.
export const legRef = (res) => {
  const a = res.path[0];
  return { leg_id: res.leg_id, flight: `${a.carrier}${a.flight}`, date: res.leg_id.slice(0, 10) };
};

// ---- this store's own statements --------------------------------------------------------------------------------------
export const TRIPS = `MATCH (t:Trip)
OPTIONAL MATCH (t)-[i:INCLUDES]->(l:LegRef)
WITH t, i, l ORDER BY i.seq
WITH t, [x IN collect({leg_id: l.leg_id, flight: l.flight, date: l.date, seq: i.seq}) WHERE x.leg_id IS NOT NULL] AS legs
OPTIONAL MATCH (t)-[:HAS_DECISION]->(d:Decision)-[:ABOUT]->(a:LegRef)
WITH t, legs, d, a ORDER BY d.seq
RETURN t.id AS id, t.name AS name, t.created_at AS created_at, legs,
       [x IN collect({decision_id: d.id, leg_id: a.leg_id, verdict: d.verdict, cause: d.cause, root_leg_id: d.root_leg_id,
                      hops: d.hops, by: d.by, seq: d.seq, at: d.at}) WHERE x.decision_id IS NOT NULL] AS decisions
ORDER BY created_at, id`;
export const COMMITS = "OPTIONAL MATCH (m:Meta {key: 'commits'}) RETURN coalesce(m.n, 0) AS n";
const ORPHANS = 'MATCH (n) WHERE (n:LegRef OR n:AdvisoryRef OR n:Query OR n:Commitment) AND NOT (n)--() DELETE n';
const UNDO = 'MATCH (d:Decision {id: $id}) DETACH DELETE d RETURN count(*) AS deleted';
const BUMP = "MATCH (m:Meta {key: 'commits'}) SET m.n = m.n + 1 RETURN m.n AS n";
const UNDO_INCLUDES = 'MATCH (:Trip {id: $trip})-[i:INCLUDES]->(:LegRef {leg_id: $leg}) DELETE i';
const UNDO_TRIP = 'MATCH (t:Trip {id: $trip}) WHERE NOT (t)-[:INCLUDES]->() AND NOT (t)-[:HAS_DECISION]->() DETACH DELETE t';
const BEFORE = `OPTIONAL MATCH (t:Trip {id: $trip})
OPTIONAL MATCH (t)-[i:INCLUDES]->(:LegRef {leg_id: $leg})
OPTIONAL MATCH (d:Decision {id: $id})
RETURN count(DISTINCT t) AS trips, count(DISTINCT i) AS included, count(DISTINCT d) AS decisions`;
export const DUMP_NODES = 'MATCH (a) RETURN elementId(a) AS k, labels(a) AS labels, properties(a) AS props';
export const DUMP_RELS = 'MATCH (a)-[r]->(b) RETURN elementId(a) AS a, type(r) AS type, properties(r) AS props, elementId(b) AS b';
export const LABELS = 'MATCH (n) RETURN labels(n)[0] AS label, count(*) AS n ORDER BY label';

export function run(db, text, params) {
  const env = JSON.parse(db.execute(text, params == null ? null : JSON.stringify(params)));
  if (env.error) throw new Error(env.error);
  return env.rows ?? [];
}
// One transaction: all of fn's statements commit together, or none do.
export function tx(db, fn) {
  const t0 = performance.now();
  db.begin();
  let out;
  try {
    out = fn();
    db.commit();
  } catch (err) {
    try { db.rollback(); } catch { /* the engine rolled back already */ }
    throw err;
  }
  return { out, ms: Math.round((performance.now() - t0) * 100) / 100 };
}

export function listTrips(db) {
  return { trips: run(db, TRIPS), commits: run(db, COMMITS)[0]?.n ?? 0 };
}

// "Add to my trips": the flight's LegRef in the trip (memory_trip) and its Decision with the chain, the root and the
// FAA programs (memory_record), in one transaction. A flight already decided in this store is not written again.
// Returns what Undo needs to take exactly this write back.
export function addFlight(db, texts, { trip, name, leg, params }) {
  const before = run(db, BEFORE, { trip, leg: leg.leg_id, id: params.id })[0];
  if (before.decisions) return { already: true, decision_id: params.id };
  const { out, ms } = tx(db, () => {
    const added = run(db, texts.memory_trip, { trip, name, leg })[0];
    const rec = run(db, texts.memory_record, { ...params, trip })[0];
    return { added, rec };
  });
  return { row: { ...out.added, ...out.rec }, ms, seq: out.rec.seq,
    undo: { decision_id: params.id, trip, leg_id: leg.leg_id, seq: out.rec.seq, tripNew: !before.trips, includeNew: !before.included } };
}

// Undo the last write: the Decision (detached), the INCLUDES and the Trip when that write created them, then every
// LegRef, AdvisoryRef, Query or Commitment left unlinked, in one transaction. Only the latest commit can be undone.
// The undo is a commit of its own, so it bumps the counter too: the count is every commit the store has taken, and a
// seq number is never reused.
export function undoLast(db, last) {
  if (!last) throw new Error('Nothing to undo.');
  const now = run(db, COMMITS)[0]?.n ?? 0;
  const dec = run(db, 'MATCH (d:Decision {id: $id}) RETURN d.seq AS seq', { id: last.decision_id })[0];
  if (!dec || dec.seq !== last.seq || now !== last.seq) throw new Error('Only the last write can be undone, and something was written after it.');
  const { out, ms } = tx(db, () => {
    const deleted = run(db, UNDO, { id: last.decision_id })[0]?.deleted ?? 0;
    if (last.includeNew) run(db, UNDO_INCLUDES, { trip: last.trip, leg: last.leg_id });
    if (last.tripNew) run(db, UNDO_TRIP, { trip: last.trip });
    run(db, ORPHANS);
    const seq = run(db, BUMP)[0]?.n ?? null;
    return { deleted, seq };
  });
  return { deleted: out.deleted, seq: out.seq, ms };
}

// The claim for one flight of a trip: add the statements' Query nodes and the US DOT Commitment to the trip
// (claim_extras, one transaction), then read the store back for claim.mjs selectFlight.
export function exportDump(db, texts, { trip, queries }) {
  const { ms } = tx(db, () => run(db, texts.claim_extras, { trip, queries }));
  return { nodes: run(db, DUMP_NODES), rels: run(db, DUMP_RELS), ms };
}

export const labelCounts = (db) => Object.fromEntries(run(db, LABELS).map((r) => [r.label, r.n]));
