# Month validation: spec vs ours

<!-- Type: Reference -->

- **Status:** Live
- **Source of the spec values:** `replicate/_raw/02-data.md` section 9, pinned in `data/month_spec.json`
- **Produced by:** `python -m tailchain.month_validation` (raw BTS zips through `build.read_legs`, `link_next_on_tail`, `load_marketing`, `hub_banks`)

A check mark means our number equals the spec's. Registry, weather, FAA and store-bytes columns are "not built": no month store is built here, so they are shown with the spec value only.

## Summary

| Month | Cells matching | Cells differing |
|---|---|---|
| 2026-01 | 17 of 17 | none |
| 2026-02 | 17 of 17 | none |
| 2026-09 | 17 of 17 | none |

## Totals

Only 3 of 9 months computed so far; ours so far: cancelled 42103, diverted 3993, flown 1583209, legs 1629305.

## 2026-01

| Cell | Spec | Ours | |
|---|---|---|---|
| Legs | 544,002 | 544,002 | ✓ |
| Cancelled | 25,634 | 25,634 | ✓ |
| Diverted | 1,146 | 1,146 | ✓ |
| Tails | 5,702 | 5,702 | ✓ |
| Legs without tail | 4,637 | 4,637 | ✓ |
| NEXT_ON_TAIL | 493,834 | 493,834 | ✓ |
| gap_out_of_range | 12,361 | 12,361 | ✓ |
| station_mismatch | 27,468 | 27,468 | ✓ |
| Airports | 342 | 342 | ✓ |
| Rejected rows (reason: count) | duplicate_leg_id 1 | duplicate_leg_id 1 | ✓ |
| Marketing rows | 602,953 | 602,953 | ✓ |
| Marketing matched | 543,976 | 543,976 | ✓ |
| Marketing no_leg | 58,976 | 58,976 | ✓ |
| Marketing dest_mismatch | 1 | 1 | ✓ |
| Legs with no marketing row | 26 | 26 | ✓ |
| Banks | 30,137 | 30,137 | ✓ |
| Hubs | 56 | 56 | ✓ |
| Store bytes | 116,756,480 | - | not built |
| WeatherHours | 252,133 | - | not built |
| Registry matched | 5,661 | - | not built |
| Registry not found | 2 | - | not built |
| Registry dereg | 39 | - | not built |
| Registry models | 158 | - | not built |
| Advisories | 424 | - | not built |
| UNDER_ADVISORY | 10,418 | - | not built |
| WAITED_DURING | 2,283 | - | not built |

## 2026-02

| Cell | Spec | Ours | |
|---|---|---|---|
| Legs | 515,037 | 515,037 | ✓ |
| Cancelled | 11,605 | 11,605 | ✓ |
| Diverted | 1,036 | 1,036 | ✓ |
| Tails | 5,709 | 5,709 | ✓ |
| Legs without tail | 2,497 | 2,497 | ✓ |
| NEXT_ON_TAIL | 479,928 | 479,928 | ✓ |
| gap_out_of_range | 10,214 | 10,214 | ✓ |
| station_mismatch | 16,689 | 16,689 | ✓ |
| Airports | 343 | 343 | ✓ |
| Rejected rows (reason: count) | none | none | ✓ |
| Marketing rows | 568,789 | 568,789 | ✓ |
| Marketing matched | 515,032 | 515,032 | ✓ |
| Marketing no_leg | 53,757 | 53,757 | ✓ |
| Marketing dest_mismatch | 0 | 0 | ✓ |
| Legs with no marketing row | 5 | 5 | ✓ |
| Banks | 30,733 | 30,733 | ✓ |
| Hubs | 62 | 62 | ✓ |
| Store bytes | 115,892,224 | - | not built |
| WeatherHours | 229,342 | - | not built |
| Registry matched | 5,677 | - | not built |
| Registry not found | 4 | - | not built |
| Registry dereg | 28 | - | not built |
| Registry models | 156 | - | not built |
| Advisories | 396 | - | not built |
| UNDER_ADVISORY | 7,307 | - | not built |
| WAITED_DURING | 1,266 | - | not built |

## 2026-09

| Cell | Spec | Ours | |
|---|---|---|---|
| Advisories | 1,004 | - | not built |
| Airports | 353 | 353 | ✓ |
| Banks | 31,687 | 31,687 | ✓ |
| Cancelled | 4,864 | 4,864 | ✓ |
| Marketing dest_mismatch | 0 | 0 | ✓ |
| Diverted | 1,811 | 1,811 | ✓ |
| gap_out_of_range | 10,713 | 10,713 | ✓ |
| Hubs | 59 | 59 | ✓ |
| Legs | 570,266 | 570,266 | ✓ |
| Legs with no marketing row | 1 | 1 | ✓ |
| Legs without tail | 607 | 607 | ✓ |
| Marketing rows | 630,177 | 630,177 | ✓ |
| Marketing matched | 570,265 | 570,265 | ✓ |
| NEXT_ON_TAIL | 541,867 | 541,867 | ✓ |
| Marketing no_leg | 59,912 | 59,912 | ✓ |
| Registry dereg | 0 | - | not built |
| Registry matched | 5,703 | - | not built |
| Registry models | 122 | - | not built |
| Registry not found | 1 | - | not built |
| Rejected rows (reason: count) | none | none | ✓ |
| station_mismatch | 11,375 | 11,375 | ✓ |
| Store bytes | 123,564,032 | - | not built |
| Tails | 5,704 | 5,704 | ✓ |
| UNDER_ADVISORY | 26,880 | - | not built |
| WAITED_DURING | 6,487 | - | not built |
| WeatherHours | 251,987 | - | not built |
