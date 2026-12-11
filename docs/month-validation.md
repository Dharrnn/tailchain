# Month validation: spec vs ours

<!-- Type: Reference -->

- **Status:** Live
- **Source of the spec values:** `replicate/_raw/02-data.md` section 9, pinned in `data/month_spec.json`
- **Produced by:** `python -m tailchain.month_validation` (raw BTS zips through `build.read_legs`, `link_next_on_tail`, `load_marketing`, `hub_banks`)

A check mark means our number equals the spec's. Registry, weather, FAA and store-bytes columns are "not built": no month store is built here, so they are shown with the spec value only.

## Summary

| Month | Cells matching | Cells differing |
|---|---|---|
| 2026-09 | 17 of 17 | none |

## Totals

Only 1 of 9 months computed so far; ours so far: cancelled 4864, diverted 1811, flown 563591, legs 570266.

## 2026-09

| Cell | Spec | Ours | |
|---|---|---|---|
| Legs | 570,266 | 570,266 | ✓ |
| Cancelled | 4,864 | 4,864 | ✓ |
| Diverted | 1,811 | 1,811 | ✓ |
| Tails | 5,704 | 5,704 | ✓ |
| Legs without tail | 607 | 607 | ✓ |
| NEXT_ON_TAIL | 541,867 | 541,867 | ✓ |
| gap_out_of_range | 10,713 | 10,713 | ✓ |
| station_mismatch | 11,375 | 11,375 | ✓ |
| Airports | 353 | 353 | ✓ |
| Rejected rows (reason: count) | none | none | ✓ |
| Marketing rows | 630,177 | 630,177 | ✓ |
| Marketing matched | 570,265 | 570,265 | ✓ |
| Marketing no_leg | 59,912 | 59,912 | ✓ |
| Marketing dest_mismatch | 0 | 0 | ✓ |
| Legs with no marketing row | 1 | 1 | ✓ |
| Banks | 31,687 | 31,687 | ✓ |
| Hubs | 59 | 59 | ✓ |
| Store bytes | 123,564,032 | - | not built |
| WeatherHours | 251,987 | - | not built |
| Registry matched | 5,703 | - | not built |
| Registry not found | 1 | - | not built |
| Registry dereg | 0 | - | not built |
| Registry models | 122 | - | not built |
| Advisories | 1,004 | - | not built |
| UNDER_ADVISORY | 26,880 | - | not built |
| WAITED_DURING | 6,487 | - | not built |
