// The read-only Cypher box's guard and helpers (spec 08 §7). Relate decides what is a write: `classify` types the
// statement without running it, and the box runs only queryType 'r', with {readOnly: true} as a second guard.
export const MAX_ROWS = 200;
export const MAX_CELL = 400;

const notes = (list) => (list ?? []).map((n) => ({ code: n.code, severity: n.severity, category: n.category,
  title: n.title, description: n.description, remedy: n.remedy ?? null }));

export function classify(db, text) {
  const env = JSON.parse(db.classify(text, null));
  return { queryType: env.error ? null : env.queryType ?? null, error: env.error || null, notifications: notes(env.notifications) };
}

const KIND = { w: 'a write', rw: 'a read and write', s: 'a schema change' };

export function runReadOnly(db, text) {
  if (!stripLiterals(text).trim()) return { error: 'Type a Cypher statement first.', refused: true, queryType: null, notifications: [] };
  const c = classify(db, text);
  if (c.error) return c;
  if (c.queryType !== 'r') {
    return { ...c, refused: true,
      error: `Read-only box: Relate classifies this statement as ${KIND[c.queryType] ?? `type '${c.queryType}'`} (queryType '${c.queryType}'), so it does not run. Reads run: MATCH ... RETURN, read subqueries and procedures, SHOW, PROFILE and EXPLAIN.` };
  }
  const env = JSON.parse(db.execute(text, null, { readOnly: true }));
  if (env.error) return { ...c, error: env.error };
  const rows = env.rows ?? [];
  return { columns: env.columns ?? [], rows: rows.slice(0, MAX_ROWS), total: rows.length, ms: env.elapsed_ms,
    plan: planKind(text) ? planLines(env.plan) : null, queryType: c.queryType,
    notifications: env.notifications?.length ? notes(env.notifications) : c.notifications };
}

// Blank out strings, backtick names and comments, keeping the length (so a guard never reads inside them).
export function stripLiterals(text) {
  return text.replace(/\/\/[^\n]*|\/\*[\s\S]*?\*\/|'(?:\\.|[^'\\])*'|"(?:\\.|[^"\\])*"|`[^`]*`/g, (m) => m.replace(/[^\n]/g, ' '));
}

export const planKind = (text) => /^\s*(?:CYPHER\s+\d+\s+)?(PROFILE|EXPLAIN)\b/i.test(stripLiterals(text));

// Comment lines out, for PROFILE (a header comment before PROFILE would hide it).
export const stripComments = (text) => text.split('\n').filter((l) => !l.trim().startsWith('//')).join('\n').trim();

export function profileText(text) {
  const t = stripComments(text);
  const m = /^\s*CYPHER\s+(\d+)\s+/i.exec(t);
  return m ? `CYPHER ${m[1]} PROFILE ${t.slice(m[0].length)}` : `PROFILE ${t}`;
}

const fmtMs = (x) => (x == null ? '' : `${x < 0.1 ? x.toFixed(3) : x.toFixed(2)} ms`);

// `operator · details · est N · rows N · X ms`, indented by depth.
export function planLines(plan) {
  if (!plan?.root) return null;
  const out = [];
  const walk = (n, depth) => {
    const parts = [n.operator];
    if (n.details) parts.push(String(n.details).slice(0, 140));
    if (n.estimated_rows != null) parts.push(`est ${Math.round(n.estimated_rows)}`);
    if (n.actual?.rows != null) parts.push(`rows ${n.actual.rows}`);
    if (n.actual?.time_ms != null) parts.push(fmtMs(n.actual.time_ms));
    out.push(`${'  '.repeat(depth)}${parts.join(' · ')}`);
    for (const c of n.children ?? []) walk(c, depth + 1);
  };
  walk(plan.root, 0);
  return out;
}

// Replace $name in code only (never inside strings or comments), so a parameterised query can run in the box.
export function inlineParams(text, params) {
  const masked = stripLiterals(text);
  let out = '';
  let last = 0;
  for (const m of masked.matchAll(/\$([A-Za-z_][A-Za-z0-9_]*)/g)) {
    if (!(m[1] in params)) continue;
    out += text.slice(last, m.index) + cypherLiteral(params[m[1]]);
    last = m.index + m[0].length;
  }
  return out + text.slice(last);
}

export function cypherLiteral(v) {
  if (v === null || v === undefined) return 'null';
  if (typeof v === 'string') return `'${v.replace(/\\/g, '\\\\').replace(/'/g, "\\'")}'`;
  if (typeof v === 'number' || typeof v === 'boolean') return String(v);
  if (Array.isArray(v)) return `[${v.map(cypherLiteral).join(', ')}]`;
  return `{${Object.entries(v).map(([k, x]) => `${/^[A-Za-z_][A-Za-z0-9_]*$/.test(k) ? k : `\`${k}\``}: ${cypherLiteral(x)}`).join(', ')}}`;
}

// Cell text for the result table: nodes compact, long values cut.
export function cellText(v) {
  let s;
  if (v === null || v === undefined) s = 'null';
  else if (typeof v === 'object') {
    if (v.labels && v.properties) s = `(:${v.labels.join(':')} ${JSON.stringify(v.properties)})`;
    else if (v.type && v.properties && 'start' in v) s = `[:${v.type} ${JSON.stringify(v.properties)}]`;
    else s = JSON.stringify(v);
  } else s = String(v);
  return s.length > MAX_CELL ? `${s.slice(0, MAX_CELL)}…` : s;
}
