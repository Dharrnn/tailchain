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
| 2026-03 | 17 of 17 | none |
| 2026-04 | 17 of 17 | none |
| 2026-05 | 17 of 17 | none |
| 2026-06 | 17 of 17 | none |
| 2026-07 | 17 of 17 | none |
| 2026-08 | 17 of 17 | none |
| 2026-09 | 17 of 17 | none |

## Totals

| Total | Spec | Ours | |
|---|---|---|---|
| legs | 5,298,995 | 5,298,995 | ✓ |
| cancelled | 108,788 | 108,788 | ✓ |
| diverted | 17,752 | 17,752 | ✓ |
| flown | 5,172,455 | 5,172,455 | ✓ |

## 2026-01

| Cell | Spec | Ours | |
|---|---|---|---|
| Advisories | 424 | - | not built |
| Airports | 342 | 342 | ✓ |
| Banks | 30,137 | 30,137 | ✓ |
| Cancelled | 25,634 | 25,634 | ✓ |
| Marketing dest_mismatch | 1 | 1 | ✓ |
| Diverted | 1,146 | 1,146 | ✓ |
| gap_out_of_range | 12,361 | 12,361 | ✓ |
| Hubs | 56 | 56 | ✓ |
| Legs | 544,002 | 544,002 | ✓ |
| Legs with no marketing row | 26 | 26 | ✓ |
| Legs without tail | 4,637 | 4,637 | ✓ |
| Marketing rows | 602,953 | 602,953 | ✓ |
| Marketing matched | 543,976 | 543,976 | ✓ |
| NEXT_ON_TAIL | 493,834 | 493,834 | ✓ |
| Marketing no_leg | 58,976 | 58,976 | ✓ |
| Registry dereg | 39 | - | not built |
| Registry matched | 5,661 | - | not built |
| Registry models | 158 | - | not built |
| Registry not found | 2 | - | not built |
| Rejected rows (reason: count) | duplicate_leg_id 1 | duplicate_leg_id 1 | ✓ |
| station_mismatch | 27,468 | 27,468 | ✓ |
| Store bytes | 116,756,480 | - | not built |
| Tails | 5,702 | 5,702 | ✓ |
| UNDER_ADVISORY | 10,418 | - | not built |
| WAITED_DURING | 2,283 | - | not built |
| WeatherHours | 252,133 | - | not built |

## 2026-02

| Cell | Spec | Ours | |
|---|---|---|---|
| Advisories | 396 | - | not built |
| Airports | 343 | 343 | ✓ |
| Banks | 30,733 | 30,733 | ✓ |
| Cancelled | 11,605 | 11,605 | ✓ |
| Marketing dest_mismatch | 0 | 0 | ✓ |
| Diverted | 1,036 | 1,036 | ✓ |
| gap_out_of_range | 10,214 | 10,214 | ✓ |
| Hubs | 62 | 62 | ✓ |
| Legs | 515,037 | 515,037 | ✓ |
| Legs with no marketing row | 5 | 5 | ✓ |
| Legs without tail | 2,497 | 2,497 | ✓ |
| Marketing rows | 568,789 | 568,789 | ✓ |
| Marketing matched | 515,032 | 515,032 | ✓ |
| NEXT_ON_TAIL | 479,928 | 479,928 | ✓ |
| Marketing no_leg | 53,757 | 53,757 | ✓ |
| Registry dereg | 28 | - | not built |
| Registry matched | 5,677 | - | not built |
| Registry models | 156 | - | not built |
| Registry not found | 4 | - | not built |
| Rejected rows (reason: count) | none | none | ✓ |
| station_mismatch | 16,689 | 16,689 | ✓ |
| Store bytes | 115,892,224 | - | not built |
| Tails | 5,709 | 5,709 | ✓ |
| UNDER_ADVISORY | 7,307 | - | not built |
| WAITED_DURING | 1,266 | - | not built |
| WeatherHours | 229,342 | - | not built |

## 2026-03

| Cell | Spec | Ours | |
|---|---|---|---|
| Advisories | 701 | - | not built |
| Airports | 342 | 342 | ✓ |
| Banks | 36,215 | 36,215 | ✓ |
| Cancelled | 17,766 | 17,766 | ✓ |
| Marketing dest_mismatch | 0 | 0 | ✓ |
| Diverted | 2,080 | 2,080 | ✓ |
| gap_out_of_range | 11,345 | 11,345 | ✓ |
| Hubs | 64 | 64 | ✓ |
| Legs | 612,101 | 612,101 | ✓ |
| Legs with no marketing row | 58 | 58 | ✓ |
| Legs without tail | 2,258 | 2,258 | ✓ |
| Marketing rows | 675,500 | 675,500 | ✓ |
| Marketing matched | 612,043 | 612,043 | ✓ |
| NEXT_ON_TAIL | 568,552 | 568,552 | ✓ |
| Marketing no_leg | 63,457 | 63,457 | ✓ |
| Registry dereg | 21 | - | not built |
| Registry matched | 5,761 | - | not built |
| Registry models | 156 | - | not built |
| Registry not found | 3 | - | not built |
| Rejected rows (reason: count) | no_schedule 1 | no_schedule 1 | ✓ |
| station_mismatch | 24,161 | 24,161 | ✓ |
| Store bytes | 131,850,240 | - | not built |
| Tails | 5,785 | 5,785 | ✓ |
| UNDER_ADVISORY | 19,520 | - | not built |
| WAITED_DURING | 4,887 | - | not built |
| WeatherHours | 252,673 | - | not built |

## 2026-04

| Cell | Spec | Ours | |
|---|---|---|---|
| Advisories | 684 | - | not built |
| Airports | 342 | 342 | ✓ |
| Banks | 34,176 | 34,176 | ✓ |
| Cancelled | 5,402 | 5,402 | ✓ |
| Marketing dest_mismatch | 0 | 0 | ✓ |
| Diverted | 1,311 | 1,311 | ✓ |
| gap_out_of_range | 10,242 | 10,242 | ✓ |
| Hubs | 63 | 63 | ✓ |
| Legs | 597,919 | 597,919 | ✓ |
| Legs with no marketing row | 15 | 15 | ✓ |
| Legs without tail | 617 | 617 | ✓ |
| Marketing rows | 660,674 | 660,674 | ✓ |
| Marketing matched | 597,904 | 597,904 | ✓ |
| NEXT_ON_TAIL | 567,023 | 567,023 | ✓ |
| Marketing no_leg | 62,770 | 62,770 | ✓ |
| Registry dereg | 18 | - | not built |
| Registry matched | 5,803 | - | not built |
| Registry models | 159 | - | not built |
| Registry not found | 2 | - | not built |
| Rejected rows (reason: count) | none | none | ✓ |
| station_mismatch | 14,214 | 14,214 | ✓ |
| Store bytes | 128,086,016 | - | not built |
| Tails | 5,823 | 5,823 | ✓ |
| UNDER_ADVISORY | 16,190 | - | not built |
| WAITED_DURING | 4,008 | - | not built |
| WeatherHours | 243,043 | - | not built |

## 2026-05

| Cell | Spec | Ours | |
|---|---|---|---|
| Advisories | 756 | - | not built |
| Airports | 347 | 347 | ✓ |
| Banks | 35,055 | 35,055 | ✓ |
| Cancelled | 5,655 | 5,655 | ✓ |
| Marketing dest_mismatch | 0 | 0 | ✓ |
| Diverted | 1,734 | 1,734 | ✓ |
| gap_out_of_range | 10,530 | 10,530 | ✓ |
| Hubs | 62 | 62 | ✓ |
| Legs | 611,735 | 611,735 | ✓ |
| Legs with no marketing row | 8 | 8 | ✓ |
| Legs without tail | 325 | 325 | ✓ |
| Marketing rows | 677,208 | 677,208 | ✓ |
| Marketing matched | 611,727 | 611,727 | ✓ |
| NEXT_ON_TAIL | 581,161 | 581,161 | ✓ |
| Marketing no_leg | 65,481 | 65,481 | ✓ |
| Registry dereg | 6 | - | not built |
| Registry matched | 5,714 | - | not built |
| Registry models | 125 | - | not built |
| Registry not found | 1 | - | not built |
| Rejected rows (reason: count) | none | none | ✓ |
| station_mismatch | 13,998 | 13,998 | ✓ |
| Store bytes | 132,050,944 | - | not built |
| Tails | 5,721 | 5,721 | ✓ |
| UNDER_ADVISORY | 20,515 | - | not built |
| WAITED_DURING | 6,657 | - | not built |
| WeatherHours | 255,478 | - | not built |

## 2026-06

| Cell | Spec | Ours | |
|---|---|---|---|
| Advisories | 1,081 | - | not built |
| Airports | 351 | 351 | ✓ |
| Banks | 35,398 | 35,398 | ✓ |
| Cancelled | 10,019 | 10,019 | ✓ |
| Marketing dest_mismatch | 0 | 0 | ✓ |
| Diverted | 2,363 | 2,363 | ✓ |
| gap_out_of_range | 10,849 | 10,849 | ✓ |
| Hubs | 63 | 63 | ✓ |
| Legs | 607,576 | 607,576 | ✓ |
| Legs with no marketing row | 0 | 0 | ✓ |
| Legs without tail | 832 | 832 | ✓ |
| Marketing rows | 671,781 | 671,781 | ✓ |
| Marketing matched | 607,576 | 607,576 | ✓ |
| NEXT_ON_TAIL | 571,815 | 571,815 | ✓ |
| Marketing no_leg | 64,205 | 64,205 | ✓ |
| Registry dereg | 2 | - | not built |
| Registry matched | 5,651 | - | not built |
| Registry models | 123 | - | not built |
| Registry not found | 1 | - | not built |
| Rejected rows (reason: count) | no_schedule 1 | no_schedule 1 | ✓ |
| station_mismatch | 18,426 | 18,426 | ✓ |
| Store bytes | 131,756,032 | - | not built |
| Tails | 5,654 | 5,654 | ✓ |
| UNDER_ADVISORY | 28,507 | - | not built |
| WAITED_DURING | 8,749 | - | not built |
| WeatherHours | 250,018 | - | not built |

## 2026-07

| Cell | Spec | Ours | |
|---|---|---|---|
| Advisories | 1,628 | - | not built |
| Airports | 352 | 352 | ✓ |
| Banks | 36,610 | 36,610 | ✓ |
| Cancelled | 16,530 | 16,530 | ✓ |
| Marketing dest_mismatch | 0 | 0 | ✓ |
| Diverted | 3,402 | 3,402 | ✓ |
| gap_out_of_range | 12,255 | 12,255 | ✓ |
| Hubs | 63 | 63 | ✓ |
| Legs | 631,970 | 631,970 | ✓ |
| Legs with no marketing row | 7 | 7 | ✓ |
| Legs without tail | 2,059 | 2,059 | ✓ |
| Marketing rows | 697,754 | 697,754 | ✓ |
| Marketing matched | 631,963 | 631,963 | ✓ |
| NEXT_ON_TAIL | 588,939 | 588,939 | ✓ |
| Marketing no_leg | 65,791 | 65,791 | ✓ |
| Registry dereg | 2 | - | not built |
| Registry matched | 5,689 | - | not built |
| Registry models | 120 | - | not built |
| Registry not found | 1 | - | not built |
| Rejected rows (reason: count) | none | none | ✓ |
| station_mismatch | 23,025 | 23,025 | ✓ |
| Store bytes | 137,199,616 | - | not built |
| Tails | 5,692 | 5,692 | ✓ |
| UNDER_ADVISORY | 33,057 | - | not built |
| WAITED_DURING | 11,030 | - | not built |
| WeatherHours | 258,351 | - | not built |

## 2026-08

| Cell | Spec | Ours | |
|---|---|---|---|
| Legs | 608,389 | 608,389 | ✓ |
| Cancelled | 11,313 | 11,313 | ✓ |
| Diverted | 2,869 | 2,869 | ✓ |
| Tails | 5,709 | 5,709 | ✓ |
| Legs without tail | 1,338 | 1,338 | ✓ |
| NEXT_ON_TAIL | 572,600 | 572,600 | ✓ |
| gap_out_of_range | 11,774 | 11,774 | ✓ |
| station_mismatch | 16,968 | 16,968 | ✓ |
| Airports | 352 | 352 | ✓ |
| Rejected rows (reason: count) | none | none | ✓ |
| Marketing rows | 673,065 | 673,065 | ✓ |
| Marketing matched | 608,383 | 608,383 | ✓ |
| Marketing no_leg | 64,682 | 64,682 | ✓ |
| Marketing dest_mismatch | 0 | 0 | ✓ |
| Legs with no marketing row | 6 | 6 | ✓ |
| Banks | 34,974 | 34,974 | ✓ |
| Hubs | 62 | 62 | ✓ |
| Store bytes | 132,710,400 | - | not built |
| WeatherHours | 260,077 | - | not built |
| Registry matched | 5,707 | - | not built |
| Registry not found | 1 | - | not built |
| Registry dereg | 1 | - | not built |
| Registry models | 120 | - | not built |
| Advisories | 1,393 | - | not built |
| UNDER_ADVISORY | 33,338 | - | not built |
| WAITED_DURING | 10,908 | - | not built |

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
