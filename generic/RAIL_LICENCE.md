<!-- Type: Reference -->
# Finnish rail data: licence note for DATA_LICENSES.md

- **Status:** Live
- **Last reviewed:** 2026-12-11
- **Owner:** tailchain maintainers

| Field | Value |
|---|---|
| Source | Fintraffic Digitraffic rail API, `https://rata.digitraffic.fi/api/v1` (`/trains/{date}`, `/compositions/{date}`, `/metadata/*`) |
| Licence | CC BY 4.0 |
| Attribution | Source: Fintraffic / digitraffic.fi, license CC 4.0 BY |
| Used in | `generic/finrail.py`, `bundles/generic/finrail-2026-11-30.rl`, `web/rail/` (data files, live fetches), `generic/fixtures/finrail-tiny.json` |
| Changes | Mapped into the generic Job/Resource/Location schema; cause minutes inferred from delay growth. Not Fintraffic's own figures. |

The raw week lives in `data/raw/finrail/` (gitignored). The rail page shows the attribution on screen.
