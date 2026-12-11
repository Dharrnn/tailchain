---
name: tailchain
description: Answer "why was my US flight late, and was it the airline's own delay?" from a Relate graph of real BTS flights. Use when a user asks about a specific US flight delay or cancellation on 2026-09-19..23 (the demo graph), about "late aircraft" delays, whose fault a delay was, what a delay knocked on to, or what TailChain decided before for similar delays.
---

# TailChain: whose delay was it?

TailChain keeps every reported US flight leg of 2026-09-19..23 in one Relate graph file, `bundles/demo.rl`. Each leg
links to the same aircraft's next leg (`NEXT_ON_TAIL`). A late flight's cause usually sits on an earlier flight of
the same plane; the walk back along the aircraft finds it.

## Tools (from `demo/mcp.json`)

Two MCP servers open the same file read-only:

- `tailchain` (domain tools): `why_late`, `precedents`, `flight_lookup`, `blast_radius`, `origins_at`, `worst_root`.
- `relate` (Relate's own server): `read_cypher`, `get_schema`, for questions the domain tools do not cover.

## How to answer a delay question

1. Call `why_late` with `flight` (carrier + number, as on the ticket) and `date` (the scheduled local departure
   date), or with a `leg_id` (`<date>:<carrier>:<flight>:<origin>`). A ticket (marketing) number such as AA5376
   resolves to the operating flight through `MARKETED_BY`.
2. Lead with `decision`, then `summary`, word for word. `controllable` = the airline's own delay;
   `not_controllable` = air traffic (NAS), weather or security; `untraceable` = the data cannot tell.
   Use `root.cause_label` for the cause in plain words. BTS cancel codes A-D apply only to cancellations.
3. Show the chain: each hop's arrival delay, minutes absorbed by the turn and passed on, and the BTS check.
4. For "has this happened before?", call `precedents` with the same leg. Decision nodes are TailChain's own derived
   verdicts: say "TailChain decided", never "BTS says".
5. End with the answer's `verify` command so the user can reproduce it.

## Wording rules

- A root is traced back from BTS minutes and the scheduled rotation; BTS does not name roots.
- "BTS agrees" is a consistency check with the airlines' own codes, not proof.
- An FAA ground stop was "in force while it waited", never "caused" the delay.
- Never present `untraceable` as either answer, and never say a passenger is owed anything.

## Ad-hoc Cypher (the `relate` server)

```cypher
MATCH (l:Leg {id: '2026-09-21:OH:5376:DCA'})<-[:NEXT_ON_TAIL*1..3]-(u:Leg)
RETURN u.id AS leg, u.arr_delay AS delay, u.nas_min AS nas, u.carrier_min AS carrier ORDER BY leg
```

Anchor the indexed node in its own `MATCH` (`Leg {id}`, `Airport {iata}`, `Decision {id: 'why:' + leg id}`).
