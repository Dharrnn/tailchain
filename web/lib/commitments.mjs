// What US DOT's Airline Customer Service Dashboard lists for a controllable delay (data/dot_commitments.json), for
// "What this means for you". tailchain/commitments.py `for_answer`, ported: the same fields as the MCP tool's
// `dot_commitments`. It quotes DOT's table for the airline that sold the flight and never says anything is owed.
// Pure: no DOM, testable in Node.
import { dur } from './answer.mjs';

const WAIT_3H = 180;

// The dashboard's commitments for a controllable answer, or null. `anchor` is the asked leg (res.path[0]: carrier,
// dep_delay); `soldAs` the MARKETED_BY carrier's code (aircraft.cypher's sold_as), else the operating carrier sold it.
export function forAnswer(decision, anchor, soldAs, table) {
  if (decision !== 'controllable' || !anchor || !table?.carriers) return null;
  const seller = soldAs || anchor.carrier;
  const c = table.carriers[seller];
  const wait = anchor.dep_delay ?? null;
  const out = { source: table.source, page_last_updated: table.page_last_updated, sold_by: seller, operated_by: anchor.carrier,
    wait_min: wait, listed: Boolean(c) };
  if (!c) return { ...out, note: `DOT's dashboard lists no commitments for ${seller}.` };
  const keys = Object.keys(c).filter((k) => k !== 'name');
  return {
    ...out,
    airline: c.name,
    commits: keys.filter((k) => c[k]).map((k) => table.commitments[k]),
    does_not_commit: keys.filter((k) => !c[k]).map((k) => table.commitments[k]),
    wait_3h_or_more: wait != null && wait >= WAIT_3H,
    ...(seller !== anchor.carrier ? { note: `${c.name} sold this flight; another airline (${anchor.carrier}) operated it. DOT's dashboard `
      + 'does not say on that page whether the commitments cover partner-operated flights.' } : {}),
  };
}

const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const dayText = (iso) => (/^\d{4}-\d{2}-\d{2}$/.test(iso ?? '') ? `${+iso.slice(8)} ${MONTHS[+iso.slice(5, 7) - 1]} ${iso.slice(0, 4)}` : iso);

// The page's words for it: quotes of DOT's wording, the wait, what no listed airline commits to, the partner note.
// `operatorName` names the operating airline when another airline sold the flight.
export function commitmentWords(dc, table, operatorName = null) {
  if (!dc) return null;
  const cite = { text: `US DOT Airline Customer Service Dashboard, updated ${dayText(dc.page_last_updated)}`, href: dc.source };
  if (!dc.listed) return { lead: `DOT’s dashboard lists no commitments for ${dc.sold_by}, the airline that sold this flight.`, commits: [], not: [], cite };
  const nobodyCash = Object.values(table.carriers).every((c) => !c.cash_3h);
  const waited = dc.wait_min == null ? null
    : dc.wait_3h_or_more ? `This flight left ${dur(dc.wait_min)} late: a wait of 3 hours or more.`
      : `This flight left ${dur(dc.wait_min)} late: under the dashboard’s 3 hours.`;
  const partner = dc.sold_by !== dc.operated_by
    ? `${dc.airline} sold this flight; ${operatorName ?? dc.operated_by} operated it. DOT’s dashboard does not say whether these commitments cover partner-operated flights.`
    : null;
  return {
    lead: `For delays within its control, DOT’s dashboard lists ${dc.airline} as committing to:`,
    commits: dc.commits,
    not: dc.does_not_commit,
    notLead: `${dc.airline} does not commit to:`,
    cash: nobodyCash ? 'No airline on the dashboard commits to cash compensation.' : null,
    waited,
    partner,
    cite,
  };
}
