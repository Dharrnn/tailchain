// The Judgment Ledger on the page: the "Judged by agents" card under an answer and the summary in Under the hood.
// Pure: no DOM, testable in Node. The rows come from web/queries/judgments.cypher and web/queries/ledger.cypher, run
// on the Judgment nodes loaded from data/ledger.json.gz (exported by web/export/export_ledger.py).
import { countWord, fl, signed } from './answer.mjs';

// A verdict in the page's words, with the stored value it stands for.
export const VERDICT_WORDS = { controllable: 'the airline’s own', not_controllable: 'not the airline’s', untraceable: 'can’t tell' };
export const verdictText = (v) => `${VERDICT_WORDS[v] ?? v} (${v})`;

const ROLE_ORDER = { root: 0, chain: 1, context: 2 };
const AGENTS = (n) => (n === 2 ? 'both agents' : `all ${countWord(n)} agents`);

// The current Judgments only: a superseded one is history, kept in the store but not counted.
export const currentOf = (rows) => (rows ?? []).filter((r) => r.current !== false);

// The line under the card's heading: what TailChain decided and what the agents did with it.
// "TailChain decided can't tell (untraceable); two agents overrode it: both judged the airline's own (controllable)."
export function judgedSummary(rows) {
  const js = currentOf(rows);
  if (!js.length) return null;
  const tc = js[0].tailchain_verdict;
  const over = js.filter((j) => j.verdict !== tc);
  const agree = js.length - over.length;
  const head = `TailChain decided ${verdictText(tc)}`;
  if (!over.length) return `${head}; ${js.length === 1 ? 'the one agent that judged it agreed' : `${AGENTS(js.length)} agreed`}.`;
  const theirs = [...new Set(over.map((j) => j.verdict))];
  const said = theirs.length === 1
    ? (over.length === 1 ? `it judged ${verdictText(theirs[0])}` : `${over.length === 2 ? 'both' : 'all'} judged ${verdictText(theirs[0])}`)
    : `they judged ${theirs.map(verdictText).join(' and ')}`;
  if (!agree) return `${head}; ${countWord(over.length)} agent${over.length === 1 ? '' : 's'} overrode it: ${said}.`;
  return `${head}; ${countWord(agree)} agent${agree === 1 ? '' : 's'} agreed, ${countWord(over.length)} overrode it: ${said}.`;
}

// The legs one Judgment cites, oldest first (furthest back), then by role: each with its words for the link.
export function citedLegs(j) {
  return [...(j.legs ?? [])]
    .sort((a, b) => (b.hops_back ?? -1) - (a.hops_back ?? -1) || (ROLE_ORDER[a.role] ?? 9) - (ROLE_ORDER[b.role] ?? 9) || String(a.leg_id).localeCompare(String(b.leg_id)))
    .map((l) => ({ ...l, text: `${fl(l)} ${l.origin}→${l.dest}${l.arr_delay != null ? ` ${signed(l.arr_delay)}` : ''}`,
      where: l.hops_back === 0 ? 'this flight' : l.hops_back != null ? `${countWord(l.hops_back)} back` : 'off the walk' }));
}

// One agent's line in the card: who, the verdict, the confidence, when (its commit in the ledger).
export function judgmentHead(j, commits) {
  return { by: j.by, verdict: verdictText(j.verdict), tone: j.verdict, confidence: `confidence ${Number(j.confidence).toFixed(2)}`,
    commit: `commit ${j.commit}${commits ? ` of ${commits}` : ''}, ${String(j.at ?? '').replace('T', ' ').replace(/:\d\dZ$/, 'Z')}`,
    agrees: j.verdict === j.tailchain_verdict };
}

// Under the hood's summary, from ledger.cypher's one row.
export function ledgerSummary(r) {
  if (!r) return null;
  const agents = r.agents?.length ?? 0;
  const models = r.models?.length ?? 0;
  return {
    head: `${r.judgments} Judgments on ${r.decisions} open Decisions, ${r.commits} commits`,
    lines: [
      `${r.judgments} Judgments by ${countWord(agents)} agents on ${r.decisions} Decisions TailChain flagged needs_judgment, written in ${r.commits} commits (leases and Judgments, one transaction each) to one shared Relate store.`,
      `The agents on each Decision agreed on ${r.unanimous} of ${r.multi}; ${r.agree} of the ${r.judgments} Judgments agree with TailChain’s own verdict, ${r.overrode} overrode it.`,
      `${agents === 3 && models === 1 ? 'Three runs of one model' : `${countWord(agents)} agents, ${countWord(models)} model${models === 1 ? '' : 's'}`}${r.run_model ? ` (Claude ${titleCase(r.run_model)})` : ''}: a consistency check, not independent proof.`,
    ],
  };
}
const titleCase = (s) => String(s).replace(/\b[a-z]/g, (m) => m.toUpperCase());
