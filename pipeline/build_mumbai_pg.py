"""Build Mumbai + Thane + Navi Mumbai PG dataset and shapes for Flat Finder web UI.

usage: python build_mumbai_pg.py  -> web/public/data/mumbai-pg.json, -details.json, -shapes.geojson, CSVs, cities.json
"""
import csv
import json
import math
import pathlib
import re
import urllib.parse
from collections import Counter, defaultdict

import commute
import geo

ROOT = pathlib.Path(__file__).parent
OUT = ROOT / "out" / "mumbai-pg"
WEB = ROOT.parent / "web" / "public" / "data"


class Grid:
    def __init__(self, items, key):
        self.cells = defaultdict(list)
        for it in items:
            x, y = key(it)
            self.cells[(int(x * 100), int(y * 100))].append(it)

    def near(self, pt, r=3):
        cx, cy = int(pt[0] * 100), int(pt[1] * 100)
        for dx in range(-r, r + 1):
            for dy in range(-r, r + 1):
                yield from self.cells.get((cx + dx, cy + dy), [])


def clean_pg_name(name):
    n = re.sub(r"\s*/\s*Paying Guest\b", "", name or "", flags=re.I).strip()
    n = re.sub(r"\s*/\s*Hostels?\b", "", n, flags=re.I).strip()
    return n or (name or "").strip()


def normalize_amenity(a):
    raw = (a or "").strip()
    low_raw = raw.lower()
    if "not available" in low_raw or re.search(r"\bnot\b", low_raw):
        return None
    s = re.sub(r"\s+Available$", "", raw, flags=re.I).strip()
    low = s.lower()
    if low in ("wifi", "wi-fi"):
        return "WiFi"
    if low == "ac":
        return "AC"
    if low == "ro":
        return "RO Water"
    if low in ("cupboard", "wardrobe"):
        return "Wardrobe / Cupboard"
    return s


FURNISHING_PATTERNS = [
    ("Study Table", r"\bstudy\s+tables?\b"),
    ("Wardrobe / Cupboard", r"\b(?:wardrobes?|cupboards?|almirahs?|closets?)\b"),
    ("Attached Washroom", r"\battached\s+(?:washrooms?|bathrooms?|baths?|toilets?)\b"),
    ("Bed & Mattress", r"\b(?:bed\s+with\s+mattress|beds?\b.*\bmattress|single\s+bed|double\s+bed|mattress)\b"),
    ("Geyser", r"\bgeysers?\b"),
    ("Washing Machine", r"\bwashing\s+machines?\b"),
    ("Balcony", r"\bbalcon(?:y|ies)\b"),
]


def extract_furnishings_from_text(text):
    if not text:
        return []
    out = []
    for label, pat in FURNISHING_PATTERNS:
        m = re.search(pat, text, re.I)
        if m:
            prefix = text[max(0, m.start() - 18):m.start()].lower()
            if not re.search(r"\b(?:no|without|not)\s+$", prefix):
                out.append(label)
    return out


def norm_tokens(s):
    return tuple(sorted(set(re.findall(r"[a-z0-9]+", (s or "").lower()))))


def dedupe_pgs(items):
    kept = []
    for p in items:
        t = norm_tokens(clean_pg_name(p.get("name")))
        for q in kept:
            if t == norm_tokens(clean_pg_name(q.get("name"))) and geo.dist_m((p["lng"], p["lat"]), (q["lng"], q["lat"])) < 120:
                break
        else:
            kept.append(p)
    return kept


def shapes_for_pg(pg, seed):
    lng, lat = pg["lng"], pg["lat"]
    # Visual 3D building + site pad around the PG coordinate
    site = geo.circle((lng, lat), 26, n=16)
    is_coliving = any(w in (pg.get("name") or "").lower() for w in ("stanza", "zolo", "yourspace", "colive", "housr", "olive", "settl"))
    h = 28 if is_coliving else 16
    angle = ((seed * 37) % 90) * math.pi / 180.0
    bld = geo.rect((lng, lat), 18 if is_coliving else 13, 14 if is_coliving else 11, angle)
    return [
        {"type": "Feature", "properties": {"sid": pg["id"], "role": "site"}, "geometry": {"type": "Polygon", "coordinates": [site]}},
        {"type": "Feature", "properties": {"sid": pg["id"], "role": "bld", "h": h, "shape": "generated"}, "geometry": {"type": "Polygon", "coordinates": [bld]}},
    ]


def events_for_pg(pg):
    ev = []
    sid = pg["id"]
    src = pg.get("url")
    ev.append({"sid": sid, "step": "Located on map", "finding": f"{pg['locality'] or pg['city_area']} · {pg['lat']:.4f}, {pg['lng']:.4f}", "url": src})
    c_bits = [f"{pg['commute_drive_min']}m drive ({pg['road_km']} km)"]
    if pg.get("commute_transit_min"):
        c_bits.append(f"{pg['commute_transit_min']}m via {pg['commute_transit_via']}")
    ev.append({"sid": sid, "step": "Commute to Powai", "finding": " · ".join(c_bits), "url": pg.get("directions_office"), "verified": pg["commute_min"] <= 50})
    if pg.get("rooms"):
        r_txt = ", ".join(f"{r['sharing'].title()} ₹{r['rent']:,}" for r in pg["rooms"][:3] if r.get("rent"))
        if r_txt:
            ev.append({"sid": sid, "step": "Room tariffs", "finding": r_txt, "url": src, "verified": pg.get("verified")})
    if pg.get("amenities"):
        ev.append({"sid": sid, "step": f"{len(pg['amenities'])} amenities", "finding": ", ".join(pg["amenities"][:5]), "url": src})
    if pg.get("deposit") or pg.get("notice_period") or pg.get("gate_closing"):
        bits = [f"Deposit ₹{pg['deposit']:,}" if pg.get("deposit") else None,
                f"Notice {pg['notice_period']}" if pg.get("notice_period") else None,
                pg.get("gate_closing")]
        ev.append({"sid": sid, "step": "PG terms read", "finding": " · ".join(b for b in bits if b), "url": src})
    return ev


def main():
    cities_cfg = json.loads((ROOT.parent / "data" / "cities.json").read_text(encoding="utf-8"))
    cfg = cities_cfg["mumbai-pg"]
    raw = json.loads((OUT / "pg_projects.json").read_text(encoding="utf-8"))

    located = [
        p for p in raw
        if p.get("lat") and p.get("lng")
        and 18.88 <= p["lat"] <= 19.34
        and 72.76 <= p["lng"] <= 73.12
    ]
    not_located = len(raw) - len(located)
    items = dedupe_pgs(located)
    print(f"Loaded {len(raw)} detail-crawled PGs -> {len(located)} located -> {len(items)} unique", flush=True)

    # Compute OSRM + transit commute to Supreme Business Park, Powai
    commute.compute_commutes(items)

    # Nearby OSM POIs
    pois_file = OUT / "osm_pois.json"
    pois = json.loads(pois_file.read_text(encoding="utf-8")) if pois_file.exists() else []
    poi_grid = Grid(pois, lambda q: (q["lng"], q["lat"]))

    societies, shapes, events = [], [], []
    office = cfg["office"]

    for i, p in enumerate(items):
        sid = f"pg{p['pg_id']}"
        name = clean_pg_name(p.get("name"))
        rooms = p.get("rooms") or []

        # Merge amenities cleanly (excluding "Not Available" items and extracting room furnishings)
        am_seen = set()
        amenities = []
        raw_desc = " ".join(filter(None, [p.get("detail_description"), p.get("description")]))
        extra_furn = extract_furnishings_from_text(raw_desc)
        for a in (p.get("highlights") or []) + (p.get("amenities") or []) + extra_furn:
            na = normalize_amenity(a)
            if na and na.lower() not in am_seen and not any(k in na.lower() for k in ("single room", "twin sharing", "triple sharing", "four sharing")):
                am_seen.add(na.lower())
                amenities.append(na)

        sharing = sorted({r["sharing"] for r in rooms if r.get("sharing") and r["sharing"] != "other"})
        rent_by_sharing = {}
        for r in rooms:
            sh, rent = r.get("sharing"), r.get("rent")
            if sh and rent:
                if sh not in rent_by_sharing or rent < rent_by_sharing[sh]:
                    rent_by_sharing[sh] = rent

        has_ac = any(r.get("ac") is True for r in rooms) or any(a.lower() in ("ac", "ac rooms") for a in amenities) or bool(p.get("ac_rooms") and "not" not in p["ac_rooms"].lower())

        food_type_str = p.get("food_type") or ""
        meals_str = p.get("meals") or ""
        fc_raw = p.get("food_charges") or ""
        no_food = (
            "not available" in " ".join(p.get("highlights") or []).lower() and "food" in " ".join(p.get("highlights") or []).lower()
            or "no food" in meals_str.lower()
            or food_type_str.lower() in ("none", "no", "not available")
            or meals_str.lower() == "none"
        )
        has_food = (bool(food_type_str or meals_str or fc_raw) or any(a.lower() == "food" for a in amenities)) and not no_food
        if no_food:
            amenities = [a for a in amenities if a.lower() != "food"]
            am_seen.discard("food")
        elif has_food and "food" not in am_seen:
            amenities.append("Food")
            am_seen.add("food")

        food_plan = None
        if has_food:
            fc_low = (fc_raw + " " + meals_str + " " + raw_desc).lower()
            if "included in rent" in fc_low or "food included" in fc_low:
                food_plan = "included"
            elif any(k in fc_low for k in ("per meal", "fixed monthly", "tiffin", "extra", "additional charge", "paid")):
                food_plan = "extra"
            else:
                food_plan = "available"

        gate = p.get("gate_closing") or ""
        no_curfew = bool(re.search(r"no\s*(gate|closing|curfew)|24\s*h", gate, re.I))

        # Nearby OSM lookup
        here = (p["lng"], p["lat"])
        near = {}
        for q in poi_grid.near(here, r=3):
            d = geo.dist_m(here, (q["lng"], q["lat"]))
            if d > 3000:
                continue
            k = q["k"]
            if k not in near or d < near[k]["m"]:
                near[k] = {"m": round(d, -1), "name": q["name"], "n": near.get(k, {}).get("n", 0)}
            if d <= 1000:
                near[k]["n"] = near[k].get("n", 0) + 1

        # Score (0-10): commute 45%, nearby 25%, amenities 20%, trust 10%
        cm = p["commute_min"]
        c_score = max(0.0, min(10.0, 10.0 - max(0, cm - 12) * 0.175))
        reach = [
            near.get("metro", {}).get("m", 9e9) <= 1500 or near.get("rail", {}).get("m", 9e9) <= 1500,
            near.get("park", {}).get("m", 9e9) <= 800,
            near.get("hospital", {}).get("m", 9e9) <= 2000,
            near.get("shopping", {}).get("m", 9e9) <= 1500,
        ]
        n_score = 10.0 * sum(reach) / len(reach)
        a_score = min(10.0, len(amenities) * 1.1)
        partner_ver = any("verified" in b.lower() for b in (p.get("badges") or []))
        t_score = (p["rating"] * 2.0) if p.get("rating") else (8.0 if partner_ver else 5.5)
        score = round(0.45 * c_score + 0.25 * n_score + 0.20 * a_score + 0.10 * t_score, 1)

        min_rent = p.get("min_rent") or (min(rent_by_sharing.values()) if rent_by_sharing else None)
        max_rent = p.get("max_rent") or (max(rent_by_sharing.values()) if rent_by_sharing else min_rent)

        loc = p.get("locality") or ""
        city_area = p.get("city") or p.get("search_city") or "Mumbai"
        gmaps = "https://www.google.com/maps/search/?api=1&query=" + urllib.parse.quote(f"{name}, {loc}, {city_area}")
        dirs_office = f"https://www.google.com/maps/dir/?api=1&origin={p['lat']},{p['lng']}&destination={office['lat']},{office['lng']}&travelmode=driving"

        pg_obj = {
            "id": sid,
            "name": name,
            "developer": f"{p.get('advertiser') or ''}{' · ' + p['user_type'] if p.get('user_type') else ''}".strip(" ·") or None,
            "locality": loc,
            "city_area": city_area,
            "lat": round(p["lat"], 6),
            "lng": round(p["lng"], 6),
            "kind": "pg",
            "gender": p.get("gender") or "coed",
            "gender_raw": p.get("gender_raw") or "Girls & Boys",
            "sharing": sharing,
            "ac": has_ac,
            "food": has_food,
            "food_plan": food_plan,
            "food_charges": fc_raw or None,
            "food_type": food_type_str or None,
            "meals": meals_str or None,
            "no_curfew": no_curfew,
            "min_rent": min_rent,
            "max_rent": max_rent,
            "rent_by_sharing": rent_by_sharing,
            "rooms": rooms,
            "deposit": p.get("deposit"),
            "notice_period": p.get("notice_period"),
            "gate_closing": gate or None,
            "preferred_tenants": p.get("preferred_tenants"),
            "total_beds": p.get("total_beds"),
            "operating_since": p.get("operating_since"),
            "house_rules": p.get("house_rules") or {},
            "amenities": amenities,
            "landmarks": p.get("landmarks") or [],
            "nearby": near,
            "commute_min": p["commute_min"],
            "commute_drive_min": p["commute_drive_min"],
            "commute_transit_min": p.get("commute_transit_min"),
            "commute_transit_via": p.get("commute_transit_via"),
            "commute_mode": p["commute_mode"],
            "road_km": p["road_km"],
            "straight_km": p["straight_km"],
            "score": score,
            "score_parts": {
                "commute": round(c_score, 1),
                "nearby": round(n_score, 1),
                "amenities": round(a_score, 1),
                "trust": round(t_score, 1),
            },
            "verified": partner_ver,
            "badges": p.get("badges") or [],
            "rating": p.get("rating"),
            "rating_count": p.get("rating_count"),
            "url": p.get("url"),
            "gmaps": gmaps,
            "directions_office": dirs_office,
            "shape": "generated",
            "unit_types": [],
            "prices": {},
            # Heavy details popped into details json below
            "description": p.get("detail_description") or p.get("description"),
            "images": [{"thumb": im, "full": im} for im in (p.get("detail_images") or p.get("images") or [])],
            "ratings": {},
            "reviews": [],
            "trend": [],
        }
        societies.append(pg_obj)
        shapes.extend(shapes_for_pg(pg_obj, i))
        events.extend(events_for_pg(pg_obj))

    within_50 = sum(1 for s in societies if s["commute_min"] <= 50)
    print(f"Built {len(societies)} PGs total ({within_50} within 50 min of Supreme Business Park, Powai)")
    print("Gender breakdown:", Counter(s["gender"] for s in societies))
    print("City breakdown:", Counter(s["city_area"] for s in societies))

    WEB.mkdir(parents=True, exist_ok=True)
    doc = {
        "city": {
            "id": "mumbai-pg",
            "name": cfg["name"],
            "mode": "pg",
            "center": cfg["center"],
            "zoom": cfg["zoom"],
            "office": office,
        },
        "counts": {
            "listed": len(raw),
            "on_map": len(societies),
            "within_50m": within_50,
            "not_located": not_located,
            "verified": sum(1 for s in societies if s["verified"]),
        },
        "sources": ["Magicbricks PG listings (Mumbai, Thane, Navi Mumbai)", "OpenStreetMap contributors", "OSRM routing"],
        "societies": societies,
        "events": events,
    }

    details = {}
    for s in societies:
        details[s["id"]] = {k: s.pop(k) for k in ("reviews", "description", "trend", "ratings", "images")}

    (WEB / "mumbai-pg.json").write_text(json.dumps(doc, separators=(",", ":")), encoding="utf-8")
    (WEB / "mumbai-pg-details.json").write_text(json.dumps(details, separators=(",", ":")), encoding="utf-8")

    for s in societies:
        s.update(details[s["id"]])
    write_csv(WEB / "mumbai-pg-societies.csv", WEB / "mumbai-pg-units.csv", societies)

    for f in shapes:
        f["geometry"]["coordinates"] = [[[round(x, 5), round(y, 5)] for x, y in r] for r in f["geometry"]["coordinates"]]
    (WEB / "mumbai-pg-shapes.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": shapes}, separators=(",", ":")), encoding="utf-8")

    built = sorted(p.stem for p in WEB.glob("*.json") if p.stem != "cities" and not p.stem.endswith("-details"))
    # Put mumbai-pg first so it's easy to see
    ordered = (["mumbai-pg"] if "mumbai-pg" in built else []) + [c for c in built if c != "mumbai-pg"]
    (WEB / "cities.json").write_text(json.dumps({c: {"name": cities_cfg[c]["name"]} for c in ordered if c in cities_cfg}), encoding="utf-8")


def write_csv(pg_path, room_path, pgs):
    cols = [
        "id", "name", "locality", "city_area", "gender", "min_rent", "max_rent", "deposit",
        "commute_min", "commute_drive_min", "commute_transit_min", "commute_transit_via", "road_km",
        "ac", "food", "food_type", "gate_closing", "notice_period", "sharing_options", "amenities",
        "partner_verified", "score", "lat", "lng", "url", "google_maps_url", "directions_to_powai",
    ]
    with open(pg_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for s in pgs:
            w.writerow([
                s["id"], s["name"], s["locality"], s["city_area"], s["gender"], s["min_rent"], s["max_rent"], s["deposit"],
                s["commute_min"], s["commute_drive_min"], s["commute_transit_min"], s["commute_transit_via"], s["road_km"],
                s["ac"], s["food"], s["food_type"], s["gate_closing"], s["notice_period"], "; ".join(s["sharing"]),
                "; ".join(s["amenities"]), s["verified"], s["score"], s["lat"], s["lng"], s["url"], s["gmaps"], s["directions_office"],
            ])
    with open(room_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["pg_id", "pg_name", "locality", "gender", "room_label", "sharing", "ac", "monthly_rent", "url"])
        for s in pgs:
            for r in s["rooms"]:
                w.writerow([s["id"], s["name"], s["locality"], s["gender"], r.get("label"), r.get("sharing"), r.get("ac"), r.get("rent"), s["url"]])


if __name__ == "__main__":
    main()
