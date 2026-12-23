"""Peak-hour commute estimation from PGs to Supreme Business Park, Powai.

Combines:
1. OSRM road distance & duration calibrated for Mumbai peak-hour traffic.
2. Mumbai Suburban Rail (Central/Harbour/Trans-Harbour/Western) + Metro (Line 1, 2A, 3, 7)
   travel time + first/last-mile auto/walk to Supreme Business Park, Powai.
"""
import hashlib
import json
import pathlib
import time
import urllib.request

import geo

ROOT = pathlib.Path(__file__).parent
OSRM_CACHE = ROOT / "cache" / "osrm"

OFFICE = {
    "name": "Supreme Business Park, Powai",
    "lat": 19.1107880,
    "lng": 72.9081774,
}

# Gateway stations serving Powai with realistic peak-hour auto/feeder time (minutes) to Supreme Business Park
GATEWAYS = {
    "Vikhroli": {"lat": 19.1112, "lng": 72.9277, "last_mile_min": 13, "line": "Central"},
    "Kanjurmarg": {"lat": 19.1283, "lng": 72.9284, "last_mile_min": 14, "line": "Central"},
    "Saki Naka": {"lat": 19.1038, "lng": 72.8878, "last_mile_min": 15, "line": "Metro 1"},
    "Ghatkopar": {"lat": 19.0867, "lng": 72.9081, "last_mile_min": 19, "line": "Central / Metro 1"},
    "Marol Naka": {"lat": 19.1086, "lng": 72.8797, "last_mile_min": 18, "line": "Metro 1 / Aqua 3"},
    "SEEPZ": {"lat": 19.1225, "lng": 72.8746, "last_mile_min": 18, "line": "Aqua Line 3"},
}

# Key stations with (lat, lng, best_gateway, ride_min_to_gateway, line_label)
STATIONS = [
    # Central Line (Kalyan -> CSMT)
    ("Kalyan", 19.2353, 73.1305, "Kanjurmarg", 30, "Central Line"),
    ("Dombivli", 19.2183, 73.0867, "Kanjurmarg", 24, "Central Line"),
    ("Diva", 19.1886, 73.0419, "Kanjurmarg", 21, "Central Line"),
    ("Mumbra", 19.1905, 73.0232, "Kanjurmarg", 19, "Central Line"),
    ("Kalwa", 19.1965, 72.9949, "Kanjurmarg", 17, "Central Line"),
    ("Thane", 19.1860, 72.9759, "Kanjurmarg", 14, "Central Line"),
    ("Mulund", 19.1726, 72.9565, "Kanjurmarg", 9, "Central Line"),
    ("Nahur", 19.1544, 72.9465, "Kanjurmarg", 6, "Central Line"),
    ("Bhandup", 19.1426, 72.9378, "Kanjurmarg", 4, "Central Line"),
    ("Kanjurmarg", 19.1283, 72.9284, "Kanjurmarg", 0, "Central Line"),
    ("Vikhroli", 19.1112, 72.9277, "Vikhroli", 0, "Central Line"),
    ("Ghatkopar", 19.0867, 72.9081, "Ghatkopar", 0, "Central / Metro 1"),
    ("Vidyavihar", 19.0796, 72.8975, "Vikhroli", 7, "Central Line"),
    ("Kurla", 19.0652, 72.8796, "Vikhroli", 11, "Central Line"),
    ("Sion", 19.0462, 72.8632, "Vikhroli", 16, "Central Line"),
    ("Matunga", 19.0273, 72.8501, "Vikhroli", 20, "Central Line"),
    ("Dadar", 19.0178, 72.8432, "Vikhroli", 23, "Central Line"),
    ("Parel", 19.0094, 72.8376, "Vikhroli", 26, "Central Line"),
    ("Byculla", 18.9765, 72.8328, "Vikhroli", 31, "Central Line"),
    ("CSMT", 18.9398, 72.8355, "Vikhroli", 37, "Central Line"),
    # Trans-Harbour & Harbour (Airoli -> Panvel & Wadala)
    ("Airoli", 19.1586, 72.9993, "Kanjurmarg", 25, "Trans-Harbour"),
    ("Rabale", 19.1369, 73.0014, "Kanjurmarg", 29, "Trans-Harbour"),
    ("Ghansoli", 19.1173, 73.0029, "Kanjurmarg", 33, "Trans-Harbour"),
    ("Kopar Khairane", 19.1030, 73.0110, "Kanjurmarg", 37, "Trans-Harbour"),
    ("Turbhe", 19.0758, 73.0170, "Ghatkopar", 36, "Trans-Harbour"),
    ("Vashi", 19.0633, 72.9988, "Ghatkopar", 34, "Harbour Line"),
    ("Sanpada", 19.0626, 73.0096, "Ghatkopar", 36, "Harbour Line"),
    ("Juinagar", 19.0558, 73.0174, "Ghatkopar", 39, "Harbour Line"),
    ("Nerul", 19.0338, 73.0182, "Ghatkopar", 42, "Harbour Line"),
    ("Seawoods", 19.0221, 73.0186, "Ghatkopar", 45, "Harbour Line"),
    ("CBD Belapur", 19.0186, 73.0394, "Ghatkopar", 49, "Harbour Line"),
    ("Kharghar", 19.0258, 73.0596, "Ghatkopar", 53, "Harbour Line"),
    ("Panvel", 18.9904, 73.1205, "Ghatkopar", 62, "Harbour Line"),
    ("Chembur", 19.0623, 72.9006, "Ghatkopar", 18, "Harbour / Monorail"),
    ("Tilak Nagar", 19.0672, 72.8902, "Vikhroli", 14, "Harbour Line"),
    ("Wadala Road", 19.0156, 72.8588, "Vikhroli", 24, "Harbour Line"),
    # Metro Line 1 (Versova - Ghatkopar)
    ("Asalpha", 19.0970, 72.8965, "Saki Naka", 3, "Metro Line 1"),
    ("Jagruti Nagar", 19.0920, 72.9016, "Ghatkopar", 3, "Metro Line 1"),
    ("Saki Naka", 19.1038, 72.8878, "Saki Naka", 0, "Metro Line 1"),
    ("Marol Naka", 19.1086, 72.8797, "Marol Naka", 0, "Metro Line 1"),
    ("Airport Road", 19.1104, 72.8712, "Marol Naka", 3, "Metro Line 1"),
    ("Chakala", 19.1112, 72.8615, "Saki Naka", 7, "Metro Line 1"),
    ("Western Express Highway", 19.1156, 72.8562, "Saki Naka", 10, "Metro Line 1"),
    ("Andheri", 19.1197, 72.8464, "Saki Naka", 13, "Metro 1 / Western"),
    ("Azad Nagar", 19.1268, 72.8359, "Saki Naka", 17, "Metro Line 1"),
    ("DN Nagar", 19.1303, 72.8286, "Saki Naka", 19, "Metro Line 1"),
    ("Versova", 19.1306, 72.8213, "Saki Naka", 22, "Metro Line 1"),
    # Metro Line 3 (Aqua Line)
    ("Aarey JVLR", 19.1320, 72.8758, "SEEPZ", 3, "Aqua Line 3"),
    ("SEEPZ", 19.1225, 72.8746, "SEEPZ", 0, "Aqua Line 3"),
    ("MIDC Andheri", 19.1170, 72.8768, "Marol Naka", 3, "Aqua Line 3"),
    ("CSMIA T2", 19.0992, 72.8745, "Marol Naka", 4, "Aqua Line 3"),
    ("Santacruz Metro", 19.0823, 72.8473, "Marol Naka", 12, "Aqua Line 3"),
    ("Bandra Colony", 19.0672, 72.8511, "Marol Naka", 16, "Aqua Line 3"),
    ("BKC", 19.0626, 72.8617, "Marol Naka", 18, "Aqua Line 3"),
    ("Worli Aqua", 19.0056, 72.8189, "Marol Naka", 29, "Aqua Line 3"),
    ("Churchgate", 18.9354, 72.8273, "Marol Naka", 40, "Western / Aqua 3"),
    ("Marine Lines", 18.9442, 72.8239, "Marol Naka", 38, "Western Line"),
    ("Grant Road", 18.9632, 72.8161, "Marol Naka", 35, "Western Line"),
    ("Mumbai Central", 18.9690, 72.8193, "Marol Naka", 33, "Western Line"),
    ("Lower Parel", 18.9955, 72.8303, "Marol Naka", 29, "Western Line"),
    # Western Line + Metro 2A / 7
    ("Jogeshwari", 19.1361, 72.8490, "Saki Naka", 18, "Western / Metro 7"),
    ("Goregaon", 19.1646, 72.8493, "Saki Naka", 24, "Western / Metro 7"),
    ("Malad", 19.1867, 72.8489, "Saki Naka", 29, "Western / Metro 2A"),
    ("Kandivali", 19.2042, 72.8519, "Saki Naka", 33, "Western / Metro 2A"),
    ("Borivali", 19.2290, 72.8573, "Saki Naka", 38, "Western / Metro 7"),
    ("Dahisar", 19.2496, 72.8594, "Saki Naka", 43, "Western / Metro 7"),
    ("Mira Road", 19.2813, 72.8562, "Saki Naka", 49, "Western Line"),
    ("Bhayandar", 19.3114, 72.8527, "Saki Naka", 54, "Western Line"),
    ("Vasai Road", 19.3822, 72.8322, "Saki Naka", 64, "Western Line"),
    ("Virar", 19.4552, 72.8119, "Saki Naka", 75, "Western Line"),
    ("Santacruz", 19.0819, 72.8417, "Saki Naka", 21, "Western Line"),
    ("Bandra", 19.0544, 72.8402, "Saki Naka", 26, "Western Line"),
]


def osrm_table(coords):
    """Fetch road distance (m) and free-flow duration (s) from OFFICE to list of (lng, lat)."""
    if not coords:
        return []
    OSRM_CACHE.mkdir(parents=True, exist_ok=True)
    results = [None] * len(coords)
    batch_size = 75
    for start in range(0, len(coords), batch_size):
        chunk = coords[start:start + batch_size]
        pts = [(OFFICE["lng"], OFFICE["lat"])] + chunk
        coord_str = ";".join(f"{x:.5f},{y:.5f}" for x, y in pts)
        key = hashlib.sha1(coord_str.encode()).hexdigest()[:16]
        cf = OSRM_CACHE / f"tbl_{key}.json"
        data = None
        if cf.exists():
            data = json.loads(cf.read_text(encoding="utf-8"))
        else:
            url = f"https://router.project-osrm.org/table/v1/driving/{coord_str}?sources=0&annotations=duration,distance"
            for attempt in range(3):
                try:
                    req = urllib.request.Request(url, headers={"User-Agent": "flat-finder-mumbai/0.1"})
                    raw = urllib.request.urlopen(req, timeout=25).read()
                    data = json.loads(raw)
                    if data.get("code") == "Ok":
                        cf.write_bytes(raw)
                        break
                except Exception as e:
                    print("  OSRM retry", attempt + 1, e, flush=True)
                    time.sleep(2 * (attempt + 1))
            time.sleep(0.3)

        if data and data.get("code") == "Ok":
            durs = data["durations"][0][1:]
            dists = data["distances"][0][1:]
            for idx, (d, m) in enumerate(zip(durs, dists)):
                results[start + idx] = (d, m)
    return results


def peak_drive_estimate(osrm_dur_s, osrm_dist_m, straight_m):
    """Convert road distance & free-flow duration to Mumbai peak-hour driving/cab minutes."""
    if osrm_dist_m is not None and osrm_dur_s is not None:
        road_km = osrm_dist_m / 1000.0
        ff_min = osrm_dur_s / 60.0
        # Mumbai peak-hour arterial speed ~21-24 km/h + junction overhead
        est = max(ff_min * 1.9 + 4.0, (road_km / 22.5) * 60.0 + 4.5)
        return round(est), round(road_km, 1)
    # Fallback using road detour factor 1.38x
    road_km = (straight_m / 1000.0) * 1.38
    est = (road_km / 22.0) * 60.0 + 5.0
    return round(est), round(road_km, 1)


def transit_estimate(lat, lng):
    """Estimate Metro/Train + auto commute minutes to Supreme Business Park, Powai."""
    here = (lng, lat)
    best = None
    for name, slat, slng, gw_name, ride_min, line in STATIONS:
        d_m = geo.dist_m(here, (slng, slat))
        if d_m > 3500:
            continue
        # First mile: walk if <= 700m, else auto (17 km/h + 3 min wait)
        first_mile = (d_m / 1000.0) / 4.5 * 60.0 if d_m <= 700 else (d_m / 1000.0) / 17.0 * 60.0 + 3.0
        gw = GATEWAYS[gw_name]
        wait_min = 5.0
        total = round(first_mile + wait_min + ride_min + gw["last_mile_min"])
        if best is None or total < best[0]:
            best = (total, f"{name} ({line})", round(d_m))
    if not best:
        return None, None, None
    return best


def compute_commutes(items):
    """Attach commute fields in-place for items with lat/lng."""
    coords = [(p["lng"], p["lat"]) for p in items]
    osrm = osrm_table(coords)
    for p, res in zip(items, osrm):
        dur_s, dist_m = res if res else (None, None)
        straight_m = geo.dist_m((OFFICE["lng"], OFFICE["lat"]), (p["lng"], p["lat"]))
        drive_min, road_km = peak_drive_estimate(dur_s, dist_m, straight_m)
        tr_min, tr_via, stn_m = transit_estimate(p["lat"], p["lng"])

        p["road_km"] = road_km
        p["straight_km"] = round(straight_m / 1000.0, 1)
        p["commute_drive_min"] = drive_min
        p["commute_transit_min"] = tr_min
        p["commute_transit_via"] = tr_via
        if tr_min is not None and tr_min < drive_min:
            p["commute_min"] = tr_min
            p["commute_mode"] = "transit"
        else:
            p["commute_min"] = drive_min
            p["commute_mode"] = "drive"
