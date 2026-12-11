// The claim file (spec 11 §4, graph 03 §6): one flight's subgraph of your own graph, as JSON (with the Cypher script
// that rebuilds it in a Relate store) and as a printable summary page built only from that JSON. Pure: no DOM, no
// fetch; the trips worker hands it the store's nodes and relationships, the Node tests hand it a fixture.
// It says whose delay it was, from BTS data. It never says anything is owed: the Commitment node says when the US DOT
// commitment applies.

export const CLAIM_FORMAT = 'tailchain-claim/1';
export const NOTHING_OWED = 'Whose delay it was is a verdict from BTS data; nothing here says anything is owed (see the Commitment node).';

const first = (labels) => labels?.[0] ?? '';
const sortKey = (n) => String(n.props?.id ?? n.props?.leg_id ?? n.props?.file ?? n.props?.key ?? '');

// One flight's subgraph from a dump of the private store ({nodes: [{k, labels, props}], rels: [{a, type, props, b}]}):
// the Trip, its Decision about the flight, every node that Decision points to (the LegRefs it is ABOUT, ROOTED_AT and
// CHAINs through, the FAA programs it CITES, the Query nodes it was COMPUTED_BY), the trip's Commitment, and the
// store's commit counter (Meta {key: 'commits'}, not linked to the trip). Relationships: the Decision's own, the
// trip's HAS_DECISION to it, its INCLUDES of this flight only, and its COMMITMENT. For OH5376 on 21 Sep with one
// Decision: 14 nodes and 15 relationships (03 §6).
export function selectFlight(dump, tripId, decisionId) {
  const byKey = new Map(dump.nodes.map((n) => [n.k, n]));
  const trip = dump.nodes.find((n) => n.labels.includes('Trip') && n.props.id === tripId);
  const dec = dump.nodes.find((n) => n.labels.includes('Decision') && n.props.id === decisionId);
  if (!trip || !dec) return null;
  const out = dump.rels.filter((r) => r.a === dec.k);
  const about = out.find((r) => r.type === 'ABOUT');
  const keep = new Set([trip.k, dec.k, ...out.map((r) => r.b)]);
  const tripRels = dump.rels.filter((r) => r.a === trip.k && (
    (r.type === 'HAS_DECISION' && r.b === dec.k) || (r.type === 'INCLUDES' && about && r.b === about.b) || r.type === 'COMMITMENT'));
  for (const r of tripRels) keep.add(r.b);
  const meta = dump.nodes.find((n) => n.labels.includes('Meta') && n.props.key === 'commits');
  if (meta) keep.add(meta.k);
  const nodes = [...keep].map((k) => byKey.get(k)).filter(Boolean)
    .sort((x, y) => first(x.labels).localeCompare(first(y.labels)) || sortKey(x).localeCompare(sortKey(y)));
  const at = new Map(nodes.map((n, i) => [n.k, i]));
  const rels = [...tripRels, ...out].filter((r) => at.has(r.a) && at.has(r.b))
    .sort((x, y) => at.get(x.a) - at.get(y.a) || x.type.localeCompare(y.type) || at.get(x.b) - at.get(y.b));
  return { nodes, rels, at };
}

// Cypher literals (11 §4): null; strings via JSON.stringify; lists as [a, b]; maps as {k: v} with nulls dropped.
const KEY = /^[A-Za-z_][A-Za-z0-9_]*$/;
export function lit(v) {
  if (v === null || v === undefined) return 'null';
  if (typeof v === 'string') return JSON.stringify(v);
  if (Array.isArray(v)) return `[${v.map(lit).join(', ')}]`;
  if (typeof v === 'object') {
    return `{${Object.entries(v).filter(([, x]) => x !== null && x !== undefined)
      .map(([k, x]) => `${KEY.test(k) ? k : `\`${k.replace(/`/g, '``')}\``}: ${lit(x)}`).join(', ')}}`;
  }
  return String(v);
}
const hasProps = (p) => p && Object.values(p).some((x) => x !== null && x !== undefined);

// The script that rebuilds the subgraph: one CREATE, then a MATCH that prints the verdict (11 §4's layout).
export function cypherScript(sel, { title, exportedAt }) {
  const n = sel.nodes.length, m = sel.rels.length;
  const parts = [
    ...sel.nodes.map((x, i) => `(n${i}:${x.labels.join(':')}${hasProps(x.props) ? ` ${lit(x.props)}` : ''})`),
    ...sel.rels.map((r) => `(n${sel.at.get(r.a)})-[:${r.type}${hasProps(r.props) ? ` ${lit(r.props)}` : ''}]->(n${sel.at.get(r.b)})`),
  ];
  return [
    `// TailChain claim file: ${title}. ${n} nodes and ${m} relationships, exported ${exportedAt} from your own`,
    '// graph in the browser tab (TailChain "Your trips"). Load it into a Relate store with one command; it writes a',
    '// single-file .rl:',
    '//   relate query --database claim.rl < this-file.cypher',
    '// then ask it, e.g.  relate query --database claim.rl "MATCH (d:Decision)-[c:CHAIN]->(l:LegRef) RETURN d.verdict,',
    '//   c.hops, l.flight, l.arr_delay ORDER BY c.hops"',
    '// Relate 1.6.0 in a browser cannot write a .rl file (RelateDb.openBundle comes after 1.6.0), so the tab exports this',
    '// script. `tailchain claim --flight <flight> --date <date> --out claim.rl` builds the same graph as a .rl.',
    `// ${NOTHING_OWED}`,
    `CREATE ${parts.join(',\n      ')};`,
    'MATCH (t:Trip)-[:HAS_DECISION]->(d:Decision)-[:ABOUT]->(l:LegRef) RETURN t.name AS trip, l.flight AS flight, l.date AS date, d.verdict AS verdict, d.cause AS cause;',
    '',
  ].join('\n');
}

const count = (xs) => Object.fromEntries([...xs.reduce((m, x) => m.set(x, (m.get(x) ?? 0) + 1), new Map())].sort());

// The claim file itself: the subgraph with stable node ids (n0..), counts, the verdict and the rebuild script.
export function claimJson(sel, { exportedAt }) {
  const id = (k) => `n${sel.at.get(k)}`;
  const trip = sel.nodes.find((n) => n.labels.includes('Trip'));
  const dec = sel.nodes.find((n) => n.labels.includes('Decision'));
  const aboutRel = sel.rels.find((r) => r.type === 'ABOUT');
  const leg = aboutRel ? sel.nodes[sel.at.get(aboutRel.b)] : null;
  const title = `${leg?.props.flight ?? 'flight'} on ${leg?.props.date ?? ''}`;
  return {
    format: CLAIM_FORMAT,
    title: `${title}: whose delay was it?`,
    exported_at: exportedAt,
    made_in: 'Your own graph in a browser tab (TailChain "Your trips", Relate 1.6.0 WASM). Nothing in it was sent anywhere.',
    statement: NOTHING_OWED,
    trip: { id: trip?.props.id ?? null, name: trip?.props.name ?? null },
    flight: leg?.props.flight ?? null,
    date: leg?.props.date ?? null,
    leg_id: leg?.props.leg_id ?? null,
    decision: dec ? { id: dec.props.id, verdict: dec.props.verdict ?? null, cause: dec.props.cause ?? null,
      root_leg_id: dec.props.root_leg_id ?? null, hops: dec.props.hops ?? null, by: dec.props.by ?? null, at: dec.props.at ?? null } : null,
    counts: { nodes: sel.nodes.length, relationships: sel.rels.length,
      labels: count(sel.nodes.map((n) => first(n.labels))), types: count(sel.rels.map((r) => r.type)) },
    nodes: sel.nodes.map((n) => ({ id: id(n.k), labels: n.labels, properties: n.props })),
    relationships: sel.rels.map((r) => ({ type: r.type, start: id(r.a), end: id(r.b), properties: r.props ?? {} })),
    cypher: cypherScript(sel, { title, exportedAt }),
  };
}

export const claimName = (claim) => `claim-${claim.flight ?? 'trip'}-${claim.date ?? ''}`;

export async function sha256Hex(data) {
  const subtle = globalThis.crypto?.subtle;
  if (!subtle) return null;   // not a secure context: leave the hash out, never fake it
  const bytes = typeof data === 'string' ? new TextEncoder().encode(data) : data;
  return [...new Uint8Array(await subtle.digest('SHA-256', bytes))].map((b) => b.toString(16).padStart(2, '0')).join('');
}

// ---- the printable summary, from the claim JSON alone ----------------------------------------------------------------
const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const VERDICT_WORDS = {
  controllable: 'the airline’s own delay',
  not_controllable: 'not the airline’s own delay',
  untraceable: 'this data cannot say whose delay it was',
  not_late: 'not late',
};
export const verdictWords = (verdict, cause) => {
  const w = VERDICT_WORDS[verdict] ?? String(verdict ?? 'no verdict');
  return verdict === 'not_controllable' && cause ? `${w} (BTS: ${cause})` : w;
};
const arrived = (l) => (l.cancelled ? 'cancelled' : l.arr_delay == null ? '—' : `${l.arr_delay >= 0 ? '+' : ''}${l.arr_delay} min`);
const mins = (v) => (v == null ? '—' : String(v));
const hhmm = (s) => (s ? String(s).replace('T', ' ').slice(0, 16) : '—');

export function summaryHtml(claim, { name, sha256 }) {
  const node = new Map(claim.nodes.map((n) => [n.id, n]));
  const outOf = (id, type) => claim.relationships.filter((r) => r.start === id && r.type === type).map((r) => ({ r, n: node.get(r.end) }));
  const decisions = claim.nodes.filter((n) => n.labels.includes('Decision'));
  const commitment = claim.nodes.find((n) => n.labels.includes('Commitment'))?.properties;
  const queries = claim.nodes.filter((n) => n.labels.includes('Query')).map((n) => n.properties);
  const trip = claim.trip?.name ?? 'Your trip';
  const sections = decisions.map((d) => {
    const p = d.properties;
    const about = outOf(d.id, 'ABOUT')[0]?.n?.properties ?? {};
    const chain = outOf(d.id, 'CHAIN').map(({ r, n }) => ({ hops: r.properties?.hops, ...n.properties })).sort((a, b) => a.hops - b.hops);
    const cites = outOf(d.id, 'CITES').map(({ r, n }) => ({ overlap: r.properties?.overlap_min, ...n.properties }));
    const rows = chain.map((l) => `<tr><td>${esc(l.hops)}</td><td>${esc(l.flight)}${l.leg_id === p.root_leg_id ? ' <b>(where it began)</b>' : ''}</td><td>${esc(l.origin)}→${esc(l.dest)}</td><td>${esc(hhmm(l.sched_dep_utc))}</td><td>${esc(arrived(l))}</td><td>${[l.late_aircraft_min, l.carrier_min, l.weather_min, l.nas_min, l.security_min].map(mins).join(' / ')}</td></tr>`).join('');
    const adv = cites.length ? `<p>FAA programs in force while the root leg waited (an association by the published rule, not a measured cause):</p>
<div class="w"><table><thead><tr><th scope="col">Advisory</th><th scope="col">Type</th><th scope="col">At</th><th scope="col">Window (UTC)</th><th scope="col">Reason</th><th scope="col">Overlap</th></tr></thead><tbody>${cites.map((a) => `<tr><td>${esc(a.id)}</td><td>${esc(a.type)}</td><td>${esc(a.ctl_element)}</td><td>${esc(hhmm(a.start_utc))} – ${esc(hhmm(a.end_utc))}</td><td>${esc([a.reason_category, a.reason_text].filter(Boolean).join(': '))}</td><td>${esc(a.overlap)} min</td></tr>`).join('')}</tbody></table></div>` : '';
    return `<h2>${esc(about.flight)} on ${esc(about.date)}: ${esc(verdictWords(p.verdict, p.cause))}</h2>
<p class="raw">Verdict <code>${esc(p.verdict)}${p.cause ? ` (${esc(p.cause)})` : ''}</code>. Decision <code>${esc(p.id)}</code>, by ${esc(p.by)}, written ${esc(p.at)} (commit ${esc(p.seq)}); the delay began ${p.hops == null ? '—' : esc(p.hops)} flights back, on ${esc(p.root_leg_id ?? 'no traced leg')}.</p>
<p>The plane’s flights the walk read, with BTS’s own minutes:</p>
<div class="w"><table><thead><tr><th scope="col">Hops back</th><th scope="col">Flight</th><th scope="col">Route</th><th scope="col">Scheduled (UTC)</th><th scope="col">Arrival delay</th><th scope="col">BTS late aircraft / carrier / weather / NAS / security (min)</th></tr></thead><tbody>${rows}</tbody></table></div>
${adv}`;
  }).join('\n');
  const commit = commitment ? `<h2>The commitment</h2>
<p>${esc(commitment.text)}</p>
<p><i>${esc(commitment.applies_when)}</i></p>
<p>Source: <a href="${esc(commitment.url)}">${esc(commitment.source)}</a>, updated ${esc(commitment.updated)}.</p>` : '';
  return `<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>${esc(trip)}: whose delay was it?</title>
<style>body {font: 14px/1.45 system-ui, sans-serif; max-width: 46rem; margin: 2rem auto; padding: 0 16px; color: #111; background: #fff}
table {border-collapse: collapse; font-size: 12px; width: 100%} th, td {border-bottom: 1px solid #ccc; padding: 4px 6px; text-align: left; vertical-align: top}
.w {overflow-x: auto} code {font-size: 12px; word-break: break-all} .raw {color: #444}
@media print {body {margin: 0; max-width: none} a {color: inherit} .w {overflow: visible}}</style></head>
<body>
<h1>${esc(trip)}: whose delay was it?</h1>
<p>From TailChain, a graph of US BTS on-time data (Relate 1.6.0). Made in your browser; your trips never left it.</p>
${sections}
${commit}
<h2>Check it yourself</h2>
<p>The claim file <code>${esc(name)}.json</code>${sha256 ? ` (sha256 <code>${esc(sha256)}</code>)` : ''} holds this graph: ${esc(claim.counts.nodes)} nodes and ${esc(claim.counts.relationships)} relationships. Save its <code>cypher</code> field as <code>${esc(name)}.cypher</code> and the Relate CLI rebuilds it as a single-file store: <code>relate query --database claim.rl &lt; ${esc(name)}.cypher</code>. The verdicts come from these statements:</p>
<ul>${queries.map((x) => `<li><code>${esc(x.file)}</code> sha256 <code>${esc(x.sha256)}</code></li>`).join('')}</ul>
<p>${esc(NOTHING_OWED)}</p>
</body></html>
`;
}
