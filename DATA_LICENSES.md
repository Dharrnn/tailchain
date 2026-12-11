# Data licences and attributions

- **Status:** Live
- **Last reviewed:** 2026-12-11
- **Owner:** Dharrnn

TailChain's own code is MIT-licensed. That licence does not relicense any data below; each source keeps its
own terms. The raw files are not committed. The committed derived files (`bundles/demo.rl`,
`web/data/demo.json.gz`, `data/derived/*.json`, `bundles/generic/*.rl`, `web/rail/data/*`) carry the
attributions below.

| Source | URL | Used for | Licence |
|---|---|---|---|
| BTS On-Time Reporting Carrier On-Time Performance (1987-present), Sept 2026 | `https://transtats.bts.gov/PREZIP/On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2026_9.zip` | every leg | US Government work (BTS TranStats); public domain, 17 U.S.C. 105 |
| BTS Marketing Carrier On-Time Performance (Beginning January 2018), Sept 2026 | `https://transtats.bts.gov/PREZIP/On_Time_Marketing_Carrier_On_Time_Performance_Beginning_January_2018_2026_9.zip` | marketing carrier per leg; hub banks | US Government work (BTS TranStats); public domain, 17 U.S.C. 105 |
| BTS L_UNIQUE_CARRIERS lookup | `https://www.transtats.bts.gov/Download_Lookup.asp?Y11x72=Y_haVdhR_PNeeVRef` | carrier names | US Government work (BTS TranStats); public domain, 17 U.S.C. 105 |
| OurAirports `airports.csv` | `https://davidmegginson.github.io/ourairports-data/airports.csv` | airport names and coordinates; weather and NASR id matching | Public domain (OurAirports open data, https://ourairports.com/data/) |
| mwgg/Airports `airports.json` | `https://raw.githubusercontent.com/mwgg/Airports/master/airports.json` | IANA time zone per airport | MIT (mwgg/Airports, Copyright 2014 mwgg); derived from public airport data |
| IEM ASOS/METAR archive | `https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py` | hourly airport weather | Public domain (IEM disclaimer: "in the public domain and may be used freely by anyone for any lawful purpose") |
| FAA ATCSCC advisories | `https://www.fly.faa.gov/adv/adv_list` | ground stops, ground delay programs | US Government work (FAA ATCSCC advisories database, fly.faa.gov); public domain, 17 U.S.C. 105 |
| FAA NASR 28-day subscription, APT CSV, cycle 2026-11-26 | `https://nfdc.faa.gov/webContent/28DaySub/extra/26_Nov_2026_APT_CSV.zip` | each airport's responsible ARTCC | US Government work (FAA NASR 28-day subscription, APT data); public domain, 17 U.S.C. 105 |
| Fintraffic Digitraffic rail API, 2026-11-30..2026-12-06 | `https://rata.digitraffic.fi/api/v1/` | the Finnish rail example | CC BY 4.0, "Source: Fintraffic / digitraffic.fi" |

Relate (the embedded graph database, the `relate-db` Python binding, the CLI and the WASM build) is
Apache-2.0, by Neo4j. Its release files are pinned and signature-checked in `vendor/`.
