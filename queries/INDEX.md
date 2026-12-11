<!-- Type: Reference -->

# Query index

- **Status:** Live
- **Last reviewed:** 2026-12-12
- **Source:** index table of `replicate/06-queries.md`

| File | Parameters | Purpose |
|---|---|---|
| `queries/a32_turns.cypher` | `$hi`, `$lo` | PREREG A3.2 fragile turns: every NEXT_ON_TAIL turn u -> l whose outbound l is dated in [$lo, $hi] (YYYY-MM-DD), both legs flown (not cancelled, not diverted) with both arrival delays known. |
| `queries/a37_advisories.cypher` | none | PREREG A3.7: every Advisory in a month store with its departure scope (SCOPES ARTCC codes and airport codes). |
| `queries/a37_artcc.cypher` | none | PREREG A3.7: each airport's ARTCC (FAA NASR IN_ARTCC). |
| `queries/a37_under.cypher` | `$hi`, `$lo` | PREREG A3.7: UNDER_ADVISORY links (never WAITED_DURING) of legs dated in [$lo, $hi], and each leg's ARR_WEATHER flight category (the destination's scheduled-arrival hour; null without a link). |
| `queries/airport_centre.cypher` | `$iata` | Centre of an airport by IATA code, for `blast` (point lookup, anchored on Airport(iata)). |
| `queries/airports_within.cypher` | `$lat`, `$lon`, `$radius_km` | Airports within $radius_km of ($lat, $lon), nearest first: the region of worst_root when it is given as a centre and a radius (tailchain/origins.py). |
| `queries/bank_exposure.cypher` | `$leg_id` | Bank exposure of one late feeder: the hub bank the arriving leg $leg_id can feed (ARRIVES_IN), and every departure in that bank (DEPARTS_IN) scheduled to leave before the feeder's actual arrival + 30 … |
| `queries/blast_radius.cypher` | `$from`, `$lat`, `$lon`, `$radius_km`, `$to` | Blast radius of a regional disruption: airports within $radius_km of ($lat, $lon); departures from them cancelled between $from and $to (UTC localdatetime strings); and the downstream legs each one re… |
| `queries/chain.cypher` | `$date`, `$tail` | A tail's full day: every leg flown by aircraft $tail on $date (YYYY-MM-DD), in departure order, with the NEXT_ON_TAIL gap to the following leg (null for the last leg of the day). |
| `queries/claim_extras.cypher` | `$queries`, `$trip` | A claim file's context, added to trip $trip in your own graph just before it is exported (web/lib/trips.mjs, `tailchain claim`): the statements behind each verdict with their SHA-256 ($queries: [{file… |
| `queries/decision.cypher` | `$id` | The Decision TailChain wrote about leg $id (tailchain/decisions.py: derived, not BTS source data): its verdict, where the delay started (ROOTED_AT), the legs it passed through (VIA, hops back from $id… |
| `queries/decision_population.cypher` | none | The legs TailChain decides (tailchain/decisions.py): every leg that arrived >= 15 min late (BTS D15) or was cancelled, the legs why_late answers controllable, not_controllable or untraceable. |
| `queries/decision_status.cypher` | `$id` | Why a leg has no Decision (the precedents tool's in-band error): is the leg in the store, was it late, and does the store hold any Decision at all (tailchain decisions writes them). |
| `queries/faa_advisory_legs.cypher` | `$advisory_id` | The legs under one FAA advisory $advisory_id (UNDER_ADVISORY, the BLUEPRINT rule) and the downstream chain of each along its tail, 1..4 hops (NEXT_ON_TAIL), with the downstream legs' departure delay a… |
| `queries/faa_airport_day.cypher` | `$airport`, `$date` | For an airport-day: the FAA ground stops and ground delay programs targeting $airport with UTC date $date (new programs and revisions; cancellations are not programs), and the legs under each by the B… |
| `queries/faa_hero.cypher` | `$leg_id`, `$root_id` | FAA hero: a late leg $leg_id, the root leg $root_id of its delay (why v2: OH5376 DCA->GRR on 2026-09-21 traces back to OH5626 RDU->DCA, docs/hero-flight.md), and every FAA ground stop or ground delay … |
| `queries/features_airport_pairs.cypher` | `$radius_km` | Airport pairs within $radius_km (great-circle distance via point.distance), each airport with itself. |
| `queries/features_airport_state.cypher` | `$d0`, `$d1`, `$groups`, `$reveal_min` | Airport state at t (PREREG amendment 2, A2.2) by direct counts over FROM / TO: the check of features.AirportState. |
| `queries/features_airport_tz.cypher` | none | Every airport's IANA time zone (Airport.tz, written by the build), for the local-hour feature. |
| `queries/features_airports.cypher` | none | Every airport with its coordinates, for the event-centre rule and the map. |
| `queries/features_airports_near.cypher` | `$lat`, `$lon` (the header also names `$radius_km`: the statement ignores it and returns every airport with its distance; `features.footprint` passes it and keeps `km <= radius_km` itself) | Airports within $radius_km of ($lat, $lon) with their distance in km: the geospatial exposure footprint of an event centre (anchored by the point distance on Airport.loc; ~350 airports). |
| `queries/features_candidates.cypher` | `$from`, `$to` | Legs scheduled to depart in [$from, $to): the candidate set for `at-risk`. |
| `queries/features_chain.cypher` | `$footprint`, `$ids`, `$lead_min`, `$max_hops`, `$min_turn`, `$reveal_min` | Point-in-time upstream chain features for a batch of anchor legs (one row per anchor). |
| `queries/features_daily_airport.cypher` | none | Scheduled departures and cancellations per (flight date, origin airport), for the event rule (PREREG.md). |
| `queries/features_legs.cypher` | `$day` | Legs of one flight date with the fields needed to rebuild the tail chain in plain Python (a self-join of legs on tail and time, no NEXT_ON_TAIL edges), and the labels. |
| `queries/features_national_state.cypher` | `$d0`, `$d1`, `$keys`, `$reveal_min` | National and carrier-national cancelled share at t (PREREG amendment 2, A2.2): the check of features.AirportState.national. |
| `queries/features_path.cypher` | `$id`, `$max_hops` | Upstream path of one anchor leg, with the fields needed to decide what was known at t (features.known_at): same walk as why_late.cypher (reverse from the anchor, up to $max_hops). |
| `queries/feeder_contagion.cypher` | `$carrier`, `$date`, `$hub` | Regional-feeder contagion into a marketing carrier's banks: at hub $hub on $date, each $carrier bank that a feeder operated by another carrier (a regional sold as $carrier, via MARKETED_BY) reached >=… |
| `queries/flight_lookup.cypher` | `$carrier`, `$date`, `$flight` | Carrier + flight number + date to Leg ids (one flight number can have several origins). |
| `queries/flight_lookup_marketed.cypher` | `$carrier`, `$date`, `$flight` | Marketing (codeshare) carrier + flight number + date to Leg ids: the number on the ticket for a leg another carrier operates (via MARKETED_BY {flight}). |
| `queries/ledger_claim.cypher` | `$by`, `$claim_id`, `$decision_id`, `$now`, `$until` | The Judgment Ledger: take a lease (Claim claim:<decision id>@<by>, ON the Decision) for agent $by until $until, in the write transaction that found the Decision open; bumps the ledger's commit counter. |
| `queries/ledger_judgments.cypher` | `$leg_id` (null for all) | The Judgment Ledger: every Judgment with the Decision it judges, TailChain's own verdict, the legs it cites (CITES_LEG {role}) and whether a later revision supersedes it. |
| `queries/ledger_open.cypher` | `$by`, `$limit`, `$now` | The Judgment Ledger: the needs_judgment Decisions agent $by may claim next (on the docket, not judged or leased by $by, fewer judges plus others' live leases than the quorum), oldest first. |
| `queries/ledger_record.cypher` | `$by`, `$claim_id`, `$confidence`, `$decision_id`, `$evidence_cypher`, `$id`, `$legs`, `$model`, `$now`, `$prev_id`, `$rationale`, `$seq`, `$verdict` | The Judgment Ledger: write one append-only Judgment (MERGE, ON CREATE only) ON the Decision, CITES_LEG each leg relied on, SUPERSEDES the agent's previous one, release its lease; bumps the commit counter. |
| `queries/live_baseline.cypher` | `$day`, `$late` | Exploratory, not pre-registered: the trivial baseline for the live alerts (tailchain.live.baseline). |
| `queries/live_changed.cypher` | `$c`, `$late`, `$s` | Knock-on triage seeds of a live replay: legs updated in commits ($c, $s] (l.seq is stamped by tailchain replay) that are now cancelled, or late by $late minutes or more on their latest known time (arr… |
| `queries/live_status.cypher` | none | Live replay heartbeat: the one (:Replay) node the writer (tailchain replay) updates in every commit. |
| `queries/live_truth.cypher` | none | What really happened to every leg of a store (read from the un-replayed day store), for scoring live alerts (live.score): departure delay and cancellation, with the leg date for the base rate. |
| `queries/memory_asked.cypher` | `$id` | "You asked about this before": the Decisions in your own graph about leg $id (memory_record.cypher), latest commit first. |
| `queries/memory_record.cypher` | `$by`, `$cause`, `$chain`, `$cites`, `$hops`, `$id`, `$leg`, `$method`, `$query_hash`, `$root_leg_id`, `$trip`, `$verdict` | Write why_late's answer for leg $leg into your own graph, as one statement in one transaction (the record_decision tool; web/lib/trips.mjs): a Decision $id (why:<leg id>@<writer>) ABOUT the leg, ROOTE… |
| `queries/memory_trip.cypher` | `$leg`, `$name`, `$trip` | Your own graph (a private store: `tailchain mcp --memory DIR`, `tailchain claim`, the page's "Your trips", web/lib/trips.mjs): add leg $leg {leg_id, flight, date} to trip $trip, creating either on fir… |
| `queries/origins_population.cypher` | `$date`, `$iata` | Late-aircraft departures of one airport-day: legs from $iata dated $date (scheduled local date), not cancelled, with BTS late_aircraft_min >= 15. |
| `queries/precedents.cypher` | `$id` | Has this happened before, and what was decided? |
| `queries/root_legs.cypher` | `$hi`, `$lo` | Legs dated in [$lo, $hi] (YYYY-MM-DD) with the fields the late-aircraft re-attribution needs (graph.reattribution, PREREG A2.9). |
| `queries/root_links.cypher` | `$hi`, `$lo` | NEXT_ON_TAIL links whose upstream leg is dated in [$lo, $hi] (YYYY-MM-DD), for graph.reattribution (PREREG A2.9). |
| `queries/root_waits.cypher` | `$id` | The FAA ground stops and delay programs leg $id waited during (WAITED_DURING {overlap_min}): in force while the plane waited to leave; an association by the published rule, not a measured cause), with … |
| `queries/roots_population.cypher` | none | Legs BTS codes as late aircraft (late_aircraft_min >= 15, not cancelled), for the root-attribution analysis (graph.root_attribution). |
| `queries/slice_airports.cypher` | none | Every airport with its coordinates, for building a day store (graph.build_day_store). |
| `queries/slice_legs.cypher` | `$hi`, `$lo` | Legs dated in [$lo, $hi] (YYYY-MM-DD), every property, for building a day store (graph.build_day_store). |
| `queries/slice_links.cypher` | `$hi`, `$lo` | NEXT_ON_TAIL links whose both legs fall in [$lo, $hi], for building a day store (graph.build_day_store). |
| `queries/tail_previous.cypher` | `$id` | The latest leg on the anchor's tail scheduled before it, linked or not (used to say why a trace ended with no_link). |
| `queries/store_dates.cypher` | none | First and last leg date in the store, for the coverage guard (graph.require_date): a date outside this range answers "store X covers A..B; no data for D" instead of an empty result. |
| `queries/swap_candidates.cypher` | `$leg_id` | Same-model tail-swap candidates for a late leg: aircraft of the same FAA make and model (Aircraft-OF_MODEL-> AircraftModel) flown by the same operating carrier that were on the ground at the leg's ori… |
| `queries/weather_coded_vfr.cypher` | `$date` | Weather-coded legs that flew in VFR at both ends: legs dated $date with BTS weather delay >= 15 min whose scheduled departure hour at the origin and arrival hour at the destination were both VFR (IEM … |
| `queries/whatif_candidates.cypher` | `$leg_id` | Tail-swap what-if: aircraft that could fly $leg_id instead of its own, late aircraft. |
| `queries/whatif_late_inbounds.cypher` | `$date` | Tail-swap what-if swap points on a local date: legs (not cancelled) whose inbound on the same aircraft (NEXT_ON_TAIL) arrived >= 15 min late. |
| `queries/whatif_rotation.cypher` | `$last`, `$leg_id` | Tail-swap what-if (web/lib/whatif.mjs, tailchain/whatif.py): one aircraft's rotation from the leg $leg_id through the local date $last (the swap date + 1 day). |
| `queries/why_late.cypher` | `$id`, `$max_hops` | Path back along the aircraft's tail from one leg (the anchor). |
| `queries/why_min_turn.cypher` | `$hi`, `$lo` | Actual turns of BTS-coded late-aircraft pairs, for the learned minimum turn of why v2 (PREREG A2.8 (b); graph.learn_min_turn): outbound x coded late aircraft >= 15 min, its inbound u (NEXT_ON_TAIL) ar… |
| `queries/why_population.cypher` | none | Late legs (observed arrival delay >= 15, not cancelled) with BTS's own delay-cause minutes, for the why-accuracy check (graph.why_accuracy). |
| `queries/why_root_qpp.cypher` | `$id`, `$max_hops`, `$mt_ca`, `$mt_carrier`, `$mt_global`, `$threshold` | Own-delay root of a late leg in one Cypher 25 statement: the why v2 walk of graph.attribute (PREREG A2.8) as a quantified path pattern. |
| `web/queries/advisory.cypher` | `$id` | FAA ATCSCC ground stops and ground delay programs (:Advisory, NEW or REVISION) at the airport leg $id was bound for (TARGETS its destination) whose effective window overlaps the time the plane waited … |
| `web/queries/aircraft.cypher` | `$id` | The aircraft flying leg $id (FLOWN_BY), its FAA registry model (OF_MODEL), the operating carrier and the carrier the leg was sold as (MARKETED_BY). |
| `web/queries/airports.cypher` | none | Web-only: every airport with coordinates, for the replay map and the blast airport picker. |
| `web/queries/bank.cypher` | `$ids` | The hub bank each leg in $ids lands into (ARRIVES_IN), with every departure of that bank (DEPARTS_IN) and the ones scheduled to leave before the leg's actual arrival + 30 min (bank_exposure.cypher's r… |
| `web/queries/events.cypher` | none | Web-only: disruption events (named centre and radius) drawn as rings on the replay map. |
| `web/queries/forward.cypher` | `$id`, `$max_hops` | The aircraft's next legs after $id along NEXT_ON_TAIL, 1..6 hops forward (at most $max_hops), nearest first: what the delay could reach. |
| `web/queries/judgments.cypher` | `$id` | The Judgment Ledger on the page: the agents' Judgments ON the Decision about leg $id, the legs each CITES_LEG {role} (hops back along NEXT_ON_TAIL), whether one is superseded, and TailChain's own verdict. |
| `web/queries/ledger.cypher` | none | The Judgment Ledger counted live: Judgments, the Decisions they are ON, unanimous Decisions, overrides of TailChain, agents, models, and the Meta node's commits and quorum. |
| `web/queries/legs.cypher` | `$ids` | Legs by id ($ids), with the scheduled times and delays a drawing needs (the what-if's two rotations). |
| `web/queries/replay.cypher` | `$date` | Web-only: every leg on one operating date, for the event replay. |
| `web/queries/store_labels.cypher` | none | The store: every node label and how many nodes carry it (the page's Meta marker node left out). |
| `web/queries/store_schema.cypher` | none | The store's schema as the triples it holds: each (from label)-[type]->(to label) and how many relationships, for the schema drawing under the hood (the page's own Meta marker is left out). |
| `web/queries/store_types.cypher` | none | The store: every relationship type and how many relationships it has. |
| `web/queries/weather.cypher` | `$id` | The weather at leg $id's departure hour: its origin's IEM ASOS WeatherHour of the scheduled departure (DEP_WEATHER; no row if that hour has no observation). |
| `web/queries/x_aircraft.cypher` | `$id` | Graph view: the aircraft that flew leg $id (FLOWN_BY). |
| `web/queries/x_airports.cypher` | `$id` | Graph view: leg $id's airports (FROM, TO). |
| `web/queries/x_artcc.cypher` | `$id` | Graph view: airport $id's air route traffic control centre (IN_ARTCC). |
| `web/queries/x_banks.cypher` | `$id` | Graph view: the hub banks leg $id departs in or lands into (DEPARTS_IN, ARRIVES_IN). |
| `web/queries/x_carriers.cypher` | `$id` | Graph view: who operated leg $id and who sold it (OPERATED_BY, MARKETED_BY {flight}). |
| `web/queries/x_exposed.cypher` | `$id` | Graph view: the departures of the bank leg $id lands into (ARRIVES_IN, then DEPARTS_IN back) that were due out before it landed plus 30 min: the connections it made impossible ("exposed"; BTS has no p… |
| `web/queries/x_faa.cypher` | `$id` | Graph view: FAA ground stops and delay programs linked to leg $id, by the relationships the store has: UNDER_ADVISORY (the published rule) and WAITED_DURING {overlap_min} (in force while the plane wai… |
| `web/queries/x_leg.cypher` | `$id` | Graph view: leg $id itself, every property as stored. |
| `web/queries/x_model.cypher` | `$id` | Graph view: aircraft $id's FAA model (OF_MODEL), and how many other aircraft in the store share it. |
| `web/queries/x_next.cypher` | `$id` | Graph view: the aircraft's next flight (NEXT_ON_TAIL out of leg $id), with the scheduled turn. |
| `web/queries/x_prev.cypher` | `$id` | Graph view: the aircraft's previous flight (NEXT_ON_TAIL into leg $id), with the scheduled turn. |
| `web/queries/x_scope.cypher` | `$id` | Graph view: where advisory $id applies: the airport it targets (TARGETS) and the centres in its departure scope (SCOPES). |
| `web/queries/x_weather.cypher` | `$id` | Graph view: the weather hour at each end of leg $id (DEP_WEATHER at the departure hour, ARR_WEATHER at the arrival hour). |
| `generic/queries/blast.cypher` | `$id`, `$threshold` | Downstream reach of job $id: every later job of its resource(s), 1..6 moves forward along NEXT_ON_RESOURCE, and whether this job's delay reached it under the same carry rule as root_cause.cypher: ever… |
| `generic/queries/cascade_multiplier.cypher` | `$threshold` | Cascade multiplier of a whole store, by the origin's cause class. |
| `generic/queries/root_cause.cypher` | `$as_of`, `$heavy`, `$id`, `$threshold`, `$window` | Why was job $id late, and was it controllable? |
