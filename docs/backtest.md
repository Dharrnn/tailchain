# Backtest of the carry rule

<!-- Type: Explanation -->

- **Status:** Live
- **Last reviewed:** 2026-12-11
- **Owner:** dharan

TailChain's walk asks how much of an inbound delay the next turn absorbs. This
backtest asks whether that rule, applied to the inbound alone, predicts which
legs depart late.

## Setup

- **Question:** from the inbound alone, will this leg depart 15 minutes or more
  late?
- **Rule:** `passed = max(0, inbound arr_delay - max(0, gap - min_turn)) >= 15`,
  with the scheduled gap and the learned minimum turn of the departing leg's
  carrier and origin (`web/data/min_turn.json`, learned on 1-15 Sep).
- **Baseline:** the inbound arrived 15 minutes or more late, with no slack.
- **Truth:** BTS `dep_delay >= 15`.
- **Population:** every leg of `bundles/demo.rl` with an inbound on the same
  aircraft and a BTS departure delay (cancelled legs are left out).
- **Reproduce:** `PYTHONPATH=. .venv/bin/python -m tailchain.backtest` writes
  `results/backtest.json`; `tests/test_backtest.py` recomputes the headline from
  the store by a second route.

## Result

See `results/backtest.json` for every count, overall and per day (19-23 Sep).

| Predictor | Precision | Recall | F1 |
|---|---|---|---|
| Carry rule | 0.9335 | 0.4959 | 0.6478 |
| Naive: inbound late | 0.5803 | 0.5882 | 0.5842 |

Base rate: 27.7% of 66,435 legs departed 15 minutes or more late.

The carry rule is far more precise: when it says an inbound will push the next
departure late, it is right 93% of the time, against 58% for the naive rule.
It gives up some recall (50% against 59%), because it also stays silent on
departures that are late for reasons that start on the ground. F1 is higher
for the carry rule on every day with enough legs; the 23 Sep row holds a single
leg.

## Limits

- Descriptive and after the fact on 19-23 Sep; it was not pre-registered.
- The min-turn table comes from earlier days, but the rule and the 15-minute
  threshold were fixed before this backtest was run, not tuned on it.
- Recall is capped by design: the rule sees only the inbound, not weather,
  crew, gates or a ground stop at the origin.
