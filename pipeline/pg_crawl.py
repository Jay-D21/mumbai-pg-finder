"""Polite, cached, resumable Magicbricks PG crawler for Mumbai, Thane, and Navi Mumbai.

usage:
  python pg_crawl.py list              # crawl list pages -> out/mumbai-pg/pg_index.json
  python pg_crawl.py details           # crawl detail pages for target localities -> out/mumbai-pg/pg_details.json
"""
import gzip
import hashlib
import json
import pathlib
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import requests

import pg_parse

ROOT = pathlib.Path(__file__).parent
CACHE = ROOT / "cache" / "pg"
OUT = ROOT / "out" / "mumbai-pg"

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36"
SEARCH_SLUGS = ["mumbai", "thane", "navi-mumbai"]

# Localities clearly outside ~50-65 min of Powai (far North/South/East MMR); everything else gets detail-fetched
# so exact lat/lng and OSRM/transit commute can filter accurately.
FAR_LOCALITY_KEYWORDS = (
    "virar", "vasai", "nallasopara", "nalasopara", "naigaon", "palghar", "boisar",
    "mira road", "mira bhayandar", "bhayandar", "dahisar",
    "kalyan", "dombivli", "dombivali", "ambernath", "badlapur", "ulhasnagar", "titwala", "karjat",
    "panvel", "kamothe", "kalamboli", "kharghar", "taloja", "ulwe", "dronagiri", "uran", "belapur", "seawoods", "nerul",
    "colaba", "cuffe parade", "nariman point", "fort", "churchgate", "marine lines", "charni road", "malabar hill",
    "grant road", "tardeo", "girgaon", "kalbadevi", "masjid", "byculla",
    "borivali", "kandivali", "malad",
)

_tls = threading.local()


def _session():
    if not hasattr(_tls, "s"):
        s = requests.Session()
        s.headers.update({"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9"})
        _tls.s = s
    return _tls.s


def fetch(url, cache_key, delay=0.5):
    CACHE.mkdir(parents=True, exist_ok=True)
    f = CACHE / f"{cache_key}.html.gz"
    if f.exists() and f.stat().st_size > 1500:
        return gzip.decompress(f.read_bytes()).decode("utf-8", "ignore")
    for attempt in range(4):
        try:
            r = _session().get(url, timeout=35)
            if r.status_code == 200 and len(r.text) > 5000:
                f.write_bytes(gzip.compress(r.text.encode("utf-8"), 9))
                time.sleep(delay)
                return r.text
            print("  status", r.status_code, url, flush=True)
        except Exception as e:
            print("  retry", attempt + 1, url, e, flush=True)
        time.sleep(2.5 * (attempt + 1))
    return None


def crawl_list():
    OUT.mkdir(parents=True, exist_ok=True)
    all_pgs = {}
    for slug in SEARCH_SLUGS:
        base = f"https://www.magicbricks.com/pg-in-{slug}-pppfr"
        first = fetch(base, f"list_{slug}_1", delay=0.5)
        if not first:
            print("Failed to fetch", base)
            continue
        total = pg_parse.parse_pg_total(first) or 30
        pages = max(1, -(-total // 30))
        print(f"{slug}: reported {total} PGs (~{pages} pages)", flush=True)

        for c in pg_parse.parse_pg_list_page(first):
            c["search_city"] = slug
            all_pgs[c["pg_id"]] = c

        def fetch_page(n):
            url = f"{base}/page-{n}"
            html = fetch(url, f"list_{slug}_{n}", delay=0.45)
            return n, pg_parse.parse_pg_list_page(html) if html else []

        with ThreadPoolExecutor(max_workers=3) as ex:
            for n, cards in ex.map(fetch_page, range(2, pages + 1)):
                for c in cards:
                    c["search_city"] = slug
                    all_pgs.setdefault(c["pg_id"], c)
                if n % 15 == 0 or n == pages:
                    print(f"  {slug} page {n}/{pages} -> {len(all_pgs)} unique PGs", flush=True)

    items = list(all_pgs.values())
    (OUT / "pg_index.json").write_text(json.dumps(items, indent=0), encoding="utf-8")
    print(f"Saved {len(items)} unique PGs to {OUT / 'pg_index.json'}")


def is_candidate_locality(pg):
    loc = (pg.get("locality") or "").lower()
    city = (pg.get("city") or pg.get("search_city") or "").lower()
    if any(k in loc for k in FAR_LOCALITY_KEYWORDS):
        return False
    # In Navi Mumbai, focus on northern corridor (Airoli, Ghansoli, Kopar Khairane, Rabale, Mahape, Vashi, Turbhe, Sanpada)
    if "navi" in city:
        keep_nm = ("airoli", "ghansoli", "kopar", "rabale", "mahape", "vashi", "turbhe", "sanpada", "juinagar")
        if loc and not any(k in loc for k in keep_nm):
            return False
    return True


def crawl_details(limit=None, include_all=False):
    index = json.loads((OUT / "pg_index.json").read_text(encoding="utf-8"))
    candidates = [p for p in index if p.get("url") and (include_all or is_candidate_locality(p))]
    if limit:
        candidates = candidates[:limit]
    print(f"Crawling detail pages for {len(candidates)} candidate PGs (out of {len(index)} total)...", flush=True)

    # Load existing partial results if resuming
    out_file = OUT / "pg_projects.json"
    existing = {}
    if out_file.exists():
        try:
            for item in json.loads(out_file.read_text(encoding="utf-8")):
                existing[item["pg_id"]] = item
        except Exception:
            pass

    def one(p):
        pid = p["pg_id"]
        if pid in existing and existing[pid].get("lat"):
            return existing[pid]
        key = "det_" + hashlib.sha1(p["url"].encode()).hexdigest()[:16]
        html = fetch(p["url"], key, delay=0.35)
        try:
            det = pg_parse.parse_pg_detail_page(html) if html else {}
        except Exception as e:
            print("  parse failed", pid, e, flush=True)
            det = {}
        merged = {**p, **{k: v for k, v in det.items() if v not in (None, [], {}, "")}}
        return merged

    out = []
    with ThreadPoolExecutor(max_workers=4) as ex:
        for i, merged in enumerate(ex.map(one, candidates), 1):
            out.append(merged)
            if i % 100 == 0 or i == len(candidates):
                located = sum(1 for x in out if x.get("lat") and x.get("lng"))
                print(f"  detail {i}/{len(candidates)} (located: {located})", flush=True)
                out_file.write_text(json.dumps(out, indent=0), encoding="utf-8")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "list"
    if cmd == "list":
        crawl_list()
    elif cmd in ("details", "details-all"):
        lim = int(sys.argv[2]) if len(sys.argv) > 2 else None
        crawl_details(lim, include_all=(cmd == "details-all"))
