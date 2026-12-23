# Mumbai PG Finder · Powai

Interactive 3D map of **3,736 PGs across Mumbai, Thane & Navi Mumbai**, built around **Supreme Business Park, Powai** (`19.1108, 72.9082`) with a live **50-minute commute filter** (`2,441` PGs within 50 min) and customizable office/destination picker.

- **Live site**: https://jay-d21.github.io/mumbai-pg-finder/
- **GitHub**: https://github.com/Jay-D21/mumbai-pg-finder
- **Based on**: [kairothq/flat-finder](https://github.com/kairothq/flat-finder)

## Features

- **Commute to Supreme Business Park, Powai**: Filter by **Fastest**, **Peak Drive / Cab** (OSRM road distances calibrated for Mumbai peak-hour traffic), or **Metro / Suburban Rail + Auto** (Central, Harbour, Trans-Harbour, Metro Line 1 & Aqua Line 3).
- **PG filters**: Gender (`Boys`, `Girls`, `Co-ed`), Sharing (`Single`, `Double`, `Triple`, `4+ / Dorm`), Monthly rent (`₹0`–`₹40k+/mo`), AC, Food included, No gate curfew, Partner verified, Amenities, and nearby OSM transit/parks/hospitals/markets.
- **PG detail cards**: Room-by-room tariffs, deposit, notice period, gate closing time, food & meals, house rules, nearby stations, and one-click Google Maps directions to Supreme Business Park, Powai.
- **CSV export & saved list**: Star PGs into your personal shortlist or export filtered results as CSV.

## Refresh Data & Run Locally

```bash
# Crawl Magicbricks PG listings & details (polite, cached, resumable)
cd pipeline
python pg_crawl.py list
python pg_crawl.py details
python osm_fetch.py mumbai-pg pois
python build_mumbai_pg.py

# Run web app locally
cd ../web
npm install
npm run dev
```

## Tests

```bash
cd pipeline && pytest
cd web && npm test
```
