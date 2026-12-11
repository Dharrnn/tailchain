// The browser store's loader (spec 08 §4): schema, the bulk CREATE statements (verbatim), the phased plan, and the
// per-query readiness rules. No DOM: shared by the worker and the Node tests.

export const STORE_VERSION = 7; // bump whenever the loader changes what it stores (7: the Judgment Ledger, data/ledger.json.gz)
export const storeKey = (meta) => `${STORE_VERSION}:${meta.version}`;

export const SCHEMA = [
  "CREATE INDEX leg_id IF NOT EXISTS FOR (l:Leg) ON (l.id)",
  "CREATE INDEX leg_tail IF NOT EXISTS FOR (l:Leg) ON (l.tail)",
  "CREATE INDEX airport_iata IF NOT EXISTS FOR (a:Airport) ON (a.iata)",
  "CREATE POINT INDEX airport_loc IF NOT EXISTS FOR (a:Airport) ON (a.loc)",
  "CREATE INDEX aircraft_tail IF NOT EXISTS FOR (a:Aircraft) ON (a.tail)",
  "CREATE INDEX carrier_code IF NOT EXISTS FOR (c:Carrier) ON (c.code)",
  "CREATE INDEX aircraft_model_code IF NOT EXISTS FOR (m:AircraftModel) ON (m.code)",
  "CREATE INDEX bank_id IF NOT EXISTS FOR (b:Bank) ON (b.id)",
  "CREATE INDEX weather_hour_id IF NOT EXISTS FOR (w:WeatherHour) ON (w.id)",
  "CREATE INDEX advisory_id IF NOT EXISTS FOR (x:Advisory) ON (x.id)",
  "CREATE INDEX artcc_code IF NOT EXISTS FOR (c:ARTCC) ON (c.code)",
  "CREATE INDEX decision_id IF NOT EXISTS FOR (d:Decision) ON (d.id)",
  "CREATE INDEX judgment_id IF NOT EXISTS FOR (j:Judgment) ON (j.id)",
];
const LEG_COLS = ['id', 'date', 'carrier', 'flight', 'tail', 'origin', 'dest', 'sched_dep_utc', 'sched_arr_utc',
  'dep_utc', 'arr_utc', 'dep_delay', 'arr_delay', 'cancelled', 'cancel_code', 'diverted',
  'late_aircraft_min', 'carrier_min', 'weather_min', 'nas_min', 'security_min'];
const LOAD_AIRPORTS = `UNWIND $rows AS r
CREATE (:Airport {iata: r.iata, name: r.name, state: r.state, tz: r.tz,
                  loc: point({latitude: r.lat, longitude: r.lon})})`;
const LOAD_LEGS = `UNWIND $rows AS r
MATCH (o:Airport {iata: r[5]}), (d:Airport {iata: r[6]})
CREATE (l:Leg {id: r[0], date: date(r[1]), carrier: r[2], flight: r[3], tail: r[4], origin: r[5], dest: r[6],
               sched_dep_utc: localdatetime(r[7]), sched_arr_utc: localdatetime(r[8]),
               dep_utc: CASE WHEN r[9] IS NULL THEN null ELSE localdatetime(r[9]) END,
               arr_utc: CASE WHEN r[10] IS NULL THEN null ELSE localdatetime(r[10]) END,
               dep_delay: r[11], arr_delay: r[12], cancelled: r[13], cancel_code: r[14], diverted: r[15],
               late_aircraft_min: r[16], carrier_min: r[17], weather_min: r[18], nas_min: r[19], security_min: r[20]})
CREATE (l)-[:FROM]->(o)
CREATE (l)-[:TO]->(d)`;
const LOAD_NEXT = `UNWIND $rows AS r
MATCH (a:Leg {id: r[0]}), (b:Leg {id: r[1]})
CREATE (a)-[:NEXT_ON_TAIL {gap_min: r[2]}]->(b)`;

const LOAD_CARRIERS = `UNWIND $rows AS r CREATE (:Carrier {code: r[0], name: r[1]})`;
const LOAD_MODELS = `UNWIND $rows AS r
CREATE (:AircraftModel {code: r[0], mfr: r[1], model: r[2], type_aircraft: r[3], type_engine: r[4], engines: r[5], seats: r[6]})`;
const LOAD_AIRCRAFT = `UNWIND $rows AS r
CREATE (a:Aircraft {tail: r[0], year_mfr: r[1], model: r[2], model_code: r[3]})
WITH a, r WHERE r[3] IS NOT NULL
MATCH (m:AircraftModel {code: r[3]})
CREATE (a)-[:OF_MODEL]->(m)`;
const LOAD_FLOWN_OPERATED = `UNWIND $rows AS r
MATCH (l:Leg {id: r[0]}), (c:Carrier {code: r[1]})
CREATE (l)-[:OPERATED_BY]->(c)
WITH l, r WHERE r[2] IS NOT NULL
MATCH (a:Aircraft {tail: r[2]})
CREATE (l)-[:FLOWN_BY]->(a)`;
const LOAD_MARKETED = `UNWIND $rows AS r
MATCH (l:Leg {id: r[0]}), (c:Carrier {code: r[1]})
CREATE (l)-[:MARKETED_BY {flight: r[2]}]->(c)`;
const LOAD_BANKS = `UNWIND $rows AS r
MATCH (a:Airport {iata: r[2]}), (c:Carrier {code: r[1]})
CREATE (b:Bank {id: r[0], carrier: r[1], airport: r[2], date: date(r[3]), seq: r[4],
                dep_first_utc: localdatetime(r[5]), dep_last_utc: localdatetime(r[6]), departures: r[7], arrivals: r[8]})
CREATE (b)-[:AT_HUB]->(a)
CREATE (b)-[:BANK_OF]->(c)`;
const LOAD_WEATHER = `UNWIND $rows AS r
MATCH (a:Airport {iata: r[1]})
CREATE (a)-[:HAS_WEATHER]->(:WeatherHour {id: r[0], airport: r[1], hour_utc: localdatetime(r[2]), obs: r[3],
        vis_sm: toFloat(r[4]), ceiling_ft: r[5], wind_kt: r[6], gust_kt: r[7], wx: r[8], flight_cat: r[9]})`;
const linkLoader = (rel, label) => `UNWIND $rows AS r
MATCH (l:Leg {id: r[0]}), (x:${label} {id: r[1]})
CREATE (l)-[:${rel}]->(x)`;

const LOAD_ARTCCS = `UNWIND $rows AS r CREATE (:ARTCC {code: r[0], name: r[1]})`;
const LOAD_ADVISORIES = `UNWIND $rows AS r
CREATE (:Advisory {id: r[0], num: r[1], date: date(r[2]), type: r[3], action: r[4], ctl_element: r[5],
                   start_utc: localdatetime(r[6]), end_utc: localdatetime(r[7]), planned_end_utc: localdatetime(r[8]),
                   issued_utc: localdatetime(r[9]), reason_category: r[10], reason_text: r[11], total_delay: r[12],
                   max_delay: r[13], avg_delay: r[14], program_rate: r[15], scope_raw: r[16], scope_tier: r[17],
                   scope_nm: r[18], scope_parsed: r[19]})`;
const pairLoader = (rel, from, fkey, to, tkey, prop = '') => `UNWIND $rows AS r
MATCH (x:${from} {${fkey}: r[0]}), (y:${to} {${tkey}: r[1]})
CREATE (x)-[:${rel}${prop}]->(y)`;
const FAA_STATIC = [
  ['in_artcc', pairLoader('IN_ARTCC', 'Airport', 'iata', 'ARTCC', 'code')],
  ['targets', pairLoader('TARGETS', 'Advisory', 'id', 'Airport', 'iata')],
  ['scopes_artcc', pairLoader('SCOPES', 'Advisory', 'id', 'ARTCC', 'code')],
  ['scopes_airport', pairLoader('SCOPES', 'Advisory', 'id', 'Airport', 'iata')],
  ['revises', pairLoader('REVISES', 'Advisory', 'id', 'Advisory', 'id')],
  ['cancels', pairLoader('CANCELS', 'Advisory', 'id', 'Advisory', 'id')],
];
const FAA_LEG = [
  ['under_advisory', pairLoader('UNDER_ADVISORY', 'Leg', 'id', 'Advisory', 'id', ' {basis: r[2]}')],
  ['waited_during', pairLoader('WAITED_DURING', 'Leg', 'id', 'Advisory', 'id', ' {overlap_min: r[2]}')],
];

const LOAD_DECISIONS = `UNWIND $rows AS r
MATCH (l:Leg {id: r[0]})
CREATE (d:Decision {id: 'why:' + r[0], verdict: r[1], cause: r[2], root_cause_min: r[3], hops: r[4], span_min: r[5],
                    confidence: r[6], needs_judgment: r[7], rules_agree: r[8], qpp_agrees: r[9], end: r[10],
                    at: l.sched_dep_utc, method: $method, queries: $queries, query_hash: $query_hash,
                    computed_at: date($computed_at), derived: true})
CREATE (d)-[:ABOUT]->(l)`;
const decisionLink = (rel, label, prop = '') => `UNWIND $rows AS r
MATCH (d:Decision {id: 'why:' + r[0]}), (x:${label} {id: r[1]})
CREATE (d)-[:${rel}${prop}]->(x)`;

const LOAD_EVENTS = `UNWIND $rows AS r
CREATE (:Event {id: r.id, name: r.name, kind: r.kind,
                start_utc: localdatetime(r.start_utc), end_utc: localdatetime(r.end_utc),
                center: point({latitude: r.lat, longitude: r.lon}), radius_km: r.radius_km})`;

export function legRows(legs) {
  const at = Array.isArray(legs) ? null : LEG_COLS.map((c) => legs.cols.indexOf(c));
  const rows = at ? legs.rows.map((r) => at.map((i) => (i < 0 ? null : r[i]))) : legs.map((l) => LEG_COLS.map((c) => l[c] ?? null));
  for (const r of rows) { r[13] = Boolean(r[13]); r[15] = Boolean(r[15]); }
  return rows;
}

export class EngineError extends Error {}

export function run(db, statement, params) {
  const env = JSON.parse(db.execute(statement, params == null ? null : JSON.stringify(params)));
  if (env.error) throw new EngineError(env.error);
  return env;
}

// Rows as plain objects; `ms` is the engine's own elapsed_ms.
export function query(db, text, params) {
  const env = run(db, text, params ?? {});
  return { rows: env.rows ?? [], ms: env.elapsed_ms, columns: env.columns ?? [] };
}

export const PRIORITY = { legs: ['2026-09-21:OH:5376:DCA', '2026-09-20:DL:1018:FLL'], swap: '2026-09-21:OH:5376:DCA' };
export const CORE_NAMES = ['Leg', 'Airport', 'Event', 'Meta', 'NEXT_ON_TAIL', 'FROM', 'TO'];

const arr = (v) => (Array.isArray(v) ? v : []);
const dayLabel = (d) => `${+d.slice(8, 10)} Sep`;

// The phased plan (08 §4): phase 0 'hero' = the first priority leg's day + every leg of the priority legs' aircraft
// + every leg of every aircraft of the swap leg's FAA model; then one phase per remaining day, the other priority
// legs' days first, then nearest the hero's day first. Each leg is in exactly one phase.
export function planLoad(demo) {
  const rows = legRows(demo.legs);
  const byId = new Map(rows.map((r) => [r[0], r]));
  const tails = new Map();
  for (const r of rows) if (r[4]) (tails.get(r[4]) ?? tails.set(r[4], []).get(r[4])).push(r[0]);
  const prio = PRIORITY.legs.filter((id) => byId.has(id));
  const heroDay = prio.length ? byId.get(prio[0])[1] : (demo.meta?.dates?.[0] ?? rows[0]?.[1]);
  const heroTails = new Set(prio.map((id) => byId.get(id)[4]).filter(Boolean));
  const swap = byId.get(PRIORITY.swap);
  if (swap?.[4]) {
    const modelOf = new Map(arr(demo.aircraft).map((a) => [a[0], a[3]]));
    const model = modelOf.get(swap[4]);
    if (model != null) for (const a of arr(demo.aircraft)) if (a[3] === model) heroTails.add(a[0]);
  }
  const phaseOf = new Map();
  for (const r of rows) if (r[1] === heroDay || heroTails.has(r[4])) phaseOf.set(r[0], 0);
  const days = [...new Set(rows.map((r) => r[1]))].sort();
  const dist = (d) => Math.abs(Date.parse(d) - Date.parse(heroDay));
  const prioDays = [...new Set(prio.slice(1).map((id) => byId.get(id)[1]))].filter((d) => d !== heroDay);
  const rest = days.filter((d) => d !== heroDay && !prioDays.includes(d)).sort((a, b) => dist(a) - dist(b) || (a < b ? -1 : 1));
  const order = [...prioDays, ...rest];
  const phases = [{ name: 'hero', label: `${dayLabel(heroDay)} and the story's aircraft`, days: [heroDay], legs: [] }];
  order.forEach((d) => phases.push({ name: d, label: dayLabel(d), days: [d], legs: [] }));
  for (const r of rows) {
    if (!phaseOf.has(r[0])) phaseOf.set(r[0], 1 + order.indexOf(r[1]));
    phases[phaseOf.get(r[0])].legs.push(r);
  }
  return { rows, phases, phaseOf, heroDay };
}

const each = (db, rows, statement, batch, params) => {
  if (rows === null) return run(db, statement);
  for (let i = 0; i < (rows?.length ?? 0); i += batch) run(db, statement, { ...params, rows: rows.slice(i, i + batch) });
};

// Step lists: [label, count, fn] so the worker can report progress between steps and yield between them.
// Phase 0 builds the schema and every node that is not a leg; each phase loads its legs and what links to them.
export function phaseSteps(demo, plan, i, batch = 5000) {
  const steps = [];
  const add = (rows, statement, params, b = batch) => {
    if (rows === undefined || rows === null) return;
    for (let k = 0; k < rows.length; k += b) {
      const slice = rows.slice(k, k + b);
      steps.push({ n: slice.length, k: statement.slice(0, 60), fn: (db) => run(db, statement, { ...params, rows: slice }) });
    }
  };
  const ph = plan.phases[i];
  const mine = new Set(ph.legs.map((r) => r[0]));
  const loaded = (id) => { const p = plan.phaseOf.get(id); return p != null && p <= i; };
  const linksOf = (key) => arr(demo[key]).filter((r) => mine.has(r[0]));
  if (i === 0) {
    for (const s of SCHEMA) steps.push({ n: 0, fn: (db) => run(db, s) });
    add(arr(demo.airports), LOAD_AIRPORTS);
    add(arr(demo.carriers), LOAD_CARRIERS);
    add(arr(demo.models), LOAD_MODELS);
    add(arr(demo.aircraft), LOAD_AIRCRAFT);
    add(arr(demo.artccs), LOAD_ARTCCS);
    add(arr(demo.advisories), LOAD_ADVISORIES);
    for (const [key, st] of FAA_STATIC) add(arr(demo[key]), st);
  }
  add(ph.legs, LOAD_LEGS, undefined, i === 0 ? batch : 1000);
  add(arr(demo.next).filter((r) => (mine.has(r[0]) || mine.has(r[1])) && loaded(r[0]) && loaded(r[1])), LOAD_NEXT);
  if (arr(demo.carriers).length) add(ph.legs.map((r) => [r[0], r[2], r[4]]), LOAD_FLOWN_OPERATED);
  add(linksOf('marketed'), LOAD_MARKETED);
  for (const [key, st] of FAA_LEG) add(linksOf(key), st);
  // banks and weather hours load with the first phase whose legs link to them; leftovers with the last
  const last = i === plan.phases.length - 1;
  const firstUse = (keys) => {
    const first = new Map();
    for (const key of keys) for (const [leg, x] of arr(demo[key])) {
      const p = plan.phaseOf.get(leg);
      if (p != null && (!first.has(x) || p < first.get(x))) first.set(x, p);
    }
    return first;
  };
  plan.bankFirst ??= firstUse(['departs_in', 'arrives_in']);
  add(arr(demo.banks).filter((b) => (plan.bankFirst.get(b[0]) ?? (last ? i : -1)) === i), LOAD_BANKS);
  add(linksOf('departs_in'), linkLoader('DEPARTS_IN', 'Bank'));
  add(linksOf('arrives_in'), linkLoader('ARRIVES_IN', 'Bank'));
  if (i === 0) add(arr(demo.events), LOAD_EVENTS);
  return steps;
}

// The weather hours (no answer on the first screen reads them) load after the last day, before the Decisions.
// A deviation from 08 §4's per-phase weather; queries that read them wait for the whole graph (WAIT_FULL).
export const WAIT_FULL = new Set(['weather', 'x_weather']);
export function decisionSteps(demo, batch = 5000) {
  const steps = [];
  const add = (rows, statement, params) => {
    for (let k = 0; k < arr(rows).length; k += batch) {
      const slice = rows.slice(k, k + batch);
      steps.push({ n: slice.length, k: statement.slice(0, 60), fn: (db) => run(db, statement, { ...params, rows: slice }) });
    }
  };
  add(demo.weather, LOAD_WEATHER);
  add(demo.dep_weather, linkLoader('DEP_WEATHER', 'WeatherHour'));
  add(demo.arr_weather, linkLoader('ARR_WEATHER', 'WeatherHour'));
  if (arr(demo.decisions).length && demo.decision_meta) {
    add(demo.decisions, LOAD_DECISIONS, demo.decision_meta);
    add(demo.rooted_at, decisionLink('ROOTED_AT', 'Leg'));
    add(demo.via, decisionLink('VIA', 'Leg', ' {hops: r[2]}'));
    add(demo.cites, decisionLink('CITES', 'Advisory', ' {overlap_min: r[2]}'));
  }
  return steps;
}

// The Judgment Ledger (tailchain/ledger.py, exported by web/export/export_ledger.py): agents' Judgments ON TailChain's
// Decisions, CITES_LEG {role} the legs they relied on, SUPERSEDES an agent's earlier one, and the ledger's Meta node.
// Loaded after the Decisions they point at, in the same build, so a kept store holds them too.
const LOAD_JUDGMENTS = `UNWIND $rows AS r
MATCH (d:Decision {id: r.decision_id})
CREATE (j:Judgment {id: r.id, by: r.by, model: r.model, verdict: r.verdict, confidence: r.confidence, rationale: r.rationale,
                    evidence_cypher: r.evidence_cypher, at: r.at, seq: r.seq, commit: r.commit, decision_id: r.decision_id})
CREATE (j)-[:ON]->(d)`;
const LOAD_CITES_LEG = `UNWIND $rows AS r
MATCH (j:Judgment {id: r[0]}), (l:Leg {id: r[1]})
CREATE (j)-[:CITES_LEG {role: r[2]}]->(l)`;
const LOAD_SUPERSEDES = pairLoader('SUPERSEDES', 'Judgment', 'id', 'Judgment', 'id');
const LOAD_LEDGER_META = `CREATE (:Meta {key: 'ledger', n: $n, quorum: $quorum, docket: $docket, source: $source, created_at: $created_at,
  version: $version, agents: $agents, model: $model, cost_usd: $cost_usd})`;
export function ledgerSteps(ledger) {
  if (!ledger?.judgments?.length) return [];
  const l = ledger.ledger ?? {};
  const s = ledger.summary ?? {};
  return [
    { n: ledger.judgments.length, k: 'judgments', fn: (db) => run(db, LOAD_JUDGMENTS, { rows: ledger.judgments }) },
    { n: arr(ledger.cites).length, k: 'cites_leg', fn: (db) => run(db, LOAD_CITES_LEG, { rows: arr(ledger.cites) }) },
    { n: arr(ledger.supersedes).length, k: 'supersedes', fn: (db) => run(db, LOAD_SUPERSEDES, { rows: arr(ledger.supersedes) }) },
    { n: 1, k: 'ledger meta', fn: (db) => run(db, LOAD_LEDGER_META, { n: l.n ?? null, quorum: l.quorum ?? null, docket: l.docket ?? [],
      source: l.source ?? null, created_at: l.created_at ?? null, version: ledger.version ?? null, agents: s.agents ?? [],
      model: s.model ?? null, cost_usd: s.cost_usd ?? null }) },
  ];
}
// What a build checks before its completion marker: the Judgments it was given are all in the store.
export const LEDGER_COUNT = "MATCH (j:Judgment)-[:ON]->(:Decision) RETURN count(j) AS n";

export const META_CREATE = `CREATE (:Meta {key: 'demo', version: $version, labels: 'all', dates: $dates, legs: $legs, complete: false})`;
export const META_COMPLETE = `MATCH (m:Meta {key: 'demo'}) SET m.complete = true`;

// Everything in order, synchronously (Node tests, exporters and the build worker), the ledger's Judgments when given.
export function loadDemo(db, demo, ledger = null) {
  const plan = planLoad(demo);
  db.begin();
  try {
    plan.phases.forEach((_, i) => phaseSteps(demo, plan, i).forEach((s) => s.fn(db)));
    decisionSteps(demo).forEach((s) => s.fn(db));
    ledgerSteps(ledger).forEach((s) => s.fn(db));
    if (ledger?.judgments?.length && query(db, LEDGER_COUNT).rows[0]?.n !== ledger.judgments.length) {
      throw new EngineError(`the ledger's ${ledger.judgments.length} Judgments did not all load`);
    }
    run(db, META_CREATE, { version: storeKey(demo.meta ?? {}), dates: demo.meta?.dates ?? [], legs: plan.rows.length });
    db.commit();
  } catch (err) {
    try { db.rollback(); } catch { /* already failed */ }
    throw err;
  }
  run(db, META_COMPLETE);
  return plan;
}

// REACH (08 §4): which legs a query can read, so a message waits only for the phases holding them.
const walkIds = (links, id, n) => {
  const out = [id];
  for (let x = id, i = 0; i < n && (x = links.get(x)) != null; i++) out.push(x);
  return out;
};
const ids = (v) => (Array.isArray(v) ? v : []);
const group = (pairs) => {
  const m = new Map();
  for (const [k, v] of pairs) (m.get(k) ?? m.set(k, []).get(k)).push(v);
  return m;
};
export function reacher(demo, rows) {
  let x;
  const index = () => (x ??= {
    prev: new Map(arr(demo.next).map(([a, b]) => [b, a])), next: new Map(arr(demo.next).map(([a, b]) => [a, b])),
    day: group(rows.map((r) => [r[1], r[0]])), tail: group(rows.map((r) => [r[4], r[0]])), tailOf: new Map(rows.map((r) => [r[0], r[4]])),
    flight: group(rows.map((r) => [r[0].slice(0, r[0].lastIndexOf(':')), r[0]])),
    marketed: group(arr(demo.marketed).map(([leg, c, f]) => [`${leg.slice(0, 10)}:${c}:${f}`, leg])),
    lands: new Map(arr(demo.arrives_in).map(([leg, bank]) => [leg, bank])), deps: group(arr(demo.departs_in).map(([leg, bank]) => [bank, leg])),   // departs_in rows are [leg, bank]
  });
  const ONE = (p) => [p.id];
  const NONE = () => [];
  const REACH = {
    why_late: (p, i) => walkIds(i.prev, p.id, 6),
    why_root_qpp: (p, i) => walkIds(i.prev, p.id, 6),
    forward: (p, i) => walkIds(i.next, p.id, 6),
    x_prev: (p, i) => walkIds(i.prev, p.id, 1),
    x_next: (p, i) => walkIds(i.next, p.id, 1),
    x_leg: ONE, x_airports: ONE, x_aircraft: ONE, x_carriers: ONE, x_faa: ONE, x_banks: ONE,
    aircraft: ONE, advisory: ONE, root_waits: ONE,
    legs: (p) => ids(p.ids),
    context: (p) => ids(p.ids),
    tail_previous: (p, i) => (i.tailOf.get(p.id) ? [p.id, ...i.tail.get(i.tailOf.get(p.id))] : [p.id]),
    flight_lookup_marketed: (p, i) => i.marketed.get(`${p.date}:${String(p.carrier).toUpperCase()}:${p.flight}`) ?? [],
    x_exposed: (p, i) => [p.id, ...(i.deps.get(i.lands.get(p.id)) ?? [])],
    bank: (p, i) => ids(p.ids).flatMap((id) => [id, ...(i.deps.get(i.lands.get(id)) ?? [])]),
    x_model: NONE, x_artcc: NONE, x_scope: NONE, airports: NONE, events: NONE, airport_centre: NONE, airports_within: NONE,
    flight_lookup: (p, i) => i.flight.get(`${p.date}:${String(p.carrier).toUpperCase()}:${p.flight}`) ?? [],
    chain: (p, i) => (i.tail.get(p.tail) ?? []).filter((id) => id.startsWith(`${p.date}:`)).flatMap((id) => walkIds(i.next, id, 1)),
    replay: (p, i) => i.day.get(p.date) ?? [],
  };
  return (name, params) => (REACH[name] ? REACH[name](params ?? {}, index()) : null); // null: wait for everything
}
