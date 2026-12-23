"""Parse Magicbricks PG list and detail pages."""
import html as htmllib
import json
import re
from bs4 import BeautifulSoup


def _clean(s):
    if not s:
        return ""
    return re.sub(r"\s+", " ", htmllib.unescape(s)).strip()


def _int(v):
    if v is None:
        return None
    m = re.search(r"[\d,]+", str(v))
    if not m:
        return None
    try:
        return int(m.group(0).replace(",", ""))
    except ValueError:
        return None


def parse_pg_total(html):
    m = re.search(r"(\d[\d,]*)\s*PGs?\s*(?:in|found|available)", html, re.I)
    return int(m.group(1).replace(",", "")) if m else None


def normalize_gender(raw):
    t = (raw or "").lower()
    if "girls" in t and "boys" in t or "coed" in t or "unisex" in t:
        return "coed"
    if "girl" in t or "female" in t or "women" in t:
        return "girls"
    if "boy" in t or "male" in t or "men" in t:
        return "boys"
    return "coed" if t else None


def parse_avail(raw_avail):
    """Parse data-avail JSON into structured room options."""
    if not raw_avail:
        return []
    try:
        items = json.loads(raw_avail)
    except Exception:
        return []
    rooms = []
    for item in items:
        if not isinstance(item, dict):
            continue
        for _, val in item.items():
            parts = str(val).rsplit(",", 1)
            label = _clean(parts[0])
            rent = _int(parts[1]) if len(parts) > 1 else None
            low = label.lower()
            if "single" in low or "private" in low or "1 bed" in low:
                sharing = "single"
            elif "twin" in low or "double" in low or "2 bed" in low:
                sharing = "double"
            elif "triple" in low or "3 bed" in low:
                sharing = "triple"
            elif "four" in low or "quad" in low or "4" in low or "dorm" in low or "sharing" in low:
                sharing = "quad"
            else:
                sharing = "other"
            ac = None
            if "without ac" in low or "non ac" in low or "non-ac" in low:
                ac = False
            elif "with ac" in low or re.search(r"\bac\b", low):
                ac = True
            rooms.append({"label": label, "sharing": sharing, "ac": ac, "rent": rent})
    return rooms


def parse_pg_list_page(html):
    """Extract PG cards from a Magicbricks PG SRP page."""
    soup = BeautifulSoup(html, "lxml")
    cards = soup.select("div.m-srp-card[data-id]")
    seen, out = set(), []
    for card in cards:
        data_id = card.get("data-id")
        span = card.select_one("span[id^='domcache_pgid_']")
        if not span:
            continue
        pg_id = span.get("data-pgid") or re.sub(r"grade\d+$", "", data_id or "")
        if not pg_id or pg_id in seen:
            continue
        seen.add(pg_id)

        pg_url = span.get("data-pgurl") or ""
        if pg_url and not pg_url.startswith("http"):
            pg_url = "https://www.magicbricks.com/propertyDetail/" + pg_url.lstrip("/")

        rooms = parse_avail(span.get("data-avail"))
        min_rent = _int(span.get("data-minprice")) or _int(span.get("data-pgrent"))
        max_rent = _int(span.get("data-maxprice"))
        if rooms:
            rents = [r["rent"] for r in rooms if r.get("rent")]
            if rents:
                min_rent = min_rent or min(rents)
                max_rent = max_rent or max(rents)

        imgs = []
        for img in card.select("img.m-photo__img"):
            src = img.get("src") or img.get("data-src")
            if src and src.startswith("http") and src not in imgs:
                imgs.append(src)

        desc_meta = card.select_one("meta[itemprop='description']")
        desc = _clean(desc_meta.get("content")) if desc_meta else ""

        badges = [_clean(b.get_text()) for b in card.select(".m-srp-card__tag-verified--text")]
        highlights = [_clean(h.get_text()) for h in card.select(".m-srp-card__key-f-item-info, .m-srp-card__roomInfo .roomInfo-item-label, .m-srp-card__usp__item")]
        # Fallback: extract short landmark lines from card text
        card_text = _clean(card.get_text(" | "))
        landmarks = re.findall(r"(\d+(?:\.\d+)?\s*Km\s+from\s+[^|]+)", card_text, re.I)

        out.append({
            "pg_id": str(pg_id),
            "data_id": data_id,
            "name": _clean(span.get("data-pgname")),
            "gender_raw": _clean(span.get("data-pgfor")),
            "gender": normalize_gender(span.get("data-pgfor")),
            "locality": _clean(span.get("data-pglocality")),
            "city": _clean(span.get("data-pgcity")),
            "advertiser": _clean(span.get("data-advname")),
            "user_type": _clean(span.get("data-usertype")),
            "min_rent": min_rent,
            "max_rent": max_rent,
            "rooms": rooms,
            "badges": [b for b in badges if b],
            "landmarks": [_clean(l) for l in landmarks[:4]],
            "highlights": [h for h in highlights if h],
            "images": imgs[:6],
            "description": desc,
            "url": pg_url,
        })
    return out


def parse_pg_detail_page(html):
    """Extract coordinates, deposit, food, house rules, amenities, and reviews from a PG detail page."""
    if not html:
        return {}
    lat, lng = None, None
    m_lat = re.search(r"Lat\s*=\s*['\"]([-+]?\d+\.\d+)['\"]", html)
    m_lng = re.search(r"Long\s*=\s*['\"]([-+]?\d+\.\d+)['\"]", html)
    if m_lat and m_lng:
        a, b = float(m_lat.group(1)), float(m_lng.group(1))
        # Validate Mumbai/MMR bounds (18.8..19.5, 72.7..73.3) in case lat/lng swapped
        if 18.7 <= a <= 19.6 and 72.6 <= b <= 73.4:
            lat, lng = a, b
        elif 18.7 <= b <= 19.6 and 72.6 <= a <= 73.4:
            lat, lng = b, a

    if lat is None:
        m_i_lat = re.search(r'itemprop="latitude"[^>]*content="([-+]?\d+\.\d+)"', html)
        m_i_lng = re.search(r'itemprop="longitude"[^>]*content="([-+]?\d+\.\d+)"', html)
        if m_i_lat and m_i_lng:
            a, b = float(m_i_lat.group(1)), float(m_i_lng.group(1))
            if 18.7 <= a <= 19.6 and 72.6 <= b <= 73.4:
                lat, lng = a, b
            elif 18.7 <= b <= 19.6 and 72.6 <= a <= 73.4:
                lat, lng = b, a

    soup = BeautifulSoup(html, "lxml")

    # Key-value items in Property Details grid + Other Charges + House Rules + Food & Kitchen
    kv = {}
    rules = {}
    for li in soup.select(".pg-prop-details__info__grid--item"):
        lbl_el = li.select_one(".pg-prop-details__info__grid--label")
        val_el = li.select_one(".pg-prop-details__info__grid--value")
        if lbl_el and val_el:
            lbl, val = _clean(lbl_el.get_text()), _clean(val_el.get_text())
            if lbl and val and val != "-":
                kv[lbl] = val

    for li in soup.select(".pg-detail__service-list--item"):
        lbl_el = li.select_one(".pg-detail__service-list--item--label")
        hint_el = li.select_one(".pg-detail__service-list--item--hint")
        if not lbl_el:
            continue
        lbl = _clean(lbl_el.get_text())
        if not lbl:
            continue
        allow_el = li.select_one(".pg-detail__rules--allow")
        if allow_el:
            cls = allow_el.get("class") or []
            rules[lbl] = "yes" in cls
        elif hint_el:
            val = _clean(hint_el.get_text())
            if val and val != "-":
                kv[lbl] = val

    # Common Area & Amenities (exclude "Not available")
    amenities = []
    seen_am = set()
    for li in soup.select(".pg-detail__commonarea__amenities .pg-detail__service-list--item"):
        lbl = li.select_one(".pg-detail__service-list--item--label")
        hint = li.select_one(".pg-detail__service-list--item--hint")
        t = _clean(lbl.get_text()) if lbl else ""
        h = _clean(hint.get_text()) if hint else ""
        if not t or "not available" in (t + " " + h).lower():
            continue
        if t.lower() not in seen_am:
            seen_am.add(t.lower())
            amenities.append(t)

    # Also capture amenity labels with hint "Available" / "RO" from kv
    for k, v in kv.items():
        if v.lower() in ("available", "ro") and k.lower() not in seen_am and "food" not in k.lower():
            seen_am.add(k.lower())
            amenities.append(k)

    # Food / meals / charges
    food_charges_raw = kv.get("Food Charges")
    meals = kv.get("Food Available") or kv.get("Meals provided")
    food_sec = soup.select_one(".pg-detail__food")
    if food_sec and not meals:
        hint = food_sec.select_one(".pg-detail__service-list--item--hint")
        if hint:
            meals = _clean(hint.get_text())

    # Rating & reviews
    rating = None
    rating_count = None
    r_el = soup.select_one(".pg-rating__score, .pg-detail__rating--val, [class*='rating'] .score")
    if r_el:
        try:
            v = float(_clean(r_el.get_text()).split("/")[0])
            if 0 < v <= 5:
                rating = v
        except ValueError:
            pass

    # Description (try detail text blocks & meta description)
    desc = None
    d_el = soup.select_one(".pg-detail__about__text, .pg-detail__description, .pg-prop-details__info__uspdetails")
    if d_el:
        desc = _clean(d_el.get_text())
    if not desc:
        m_desc = soup.select_one("meta[name='description']")
        if m_desc:
            desc = _clean(m_desc.get("content"))

    # Full photos on detail page
    imgs = []
    for img in soup.select(".pg-detail__gallery img, .pg-photo img, img[data-src*='mbphoto/pg'], img[src*='mbphoto/pg']"):
        src = img.get("src") or img.get("data-src")
        if src and src.startswith("http") and src not in imgs:
            imgs.append(src)

    return {
        "lat": lat,
        "lng": lng,
        "deposit": _int(kv.get("Deposit Amount")),
        "notice_period": kv.get("Notice Period"),
        "maintenance": kv.get("Maintenance"),
        "electricity": kv.get("Electricity Charges"),
        "food_type": kv.get("Food Availability") or kv.get("Meals provided"),
        "meals": meals,
        "food_charges": food_charges_raw,
        "food_weekday": kv.get("Food on weekday"),
        "food_weekend": kv.get("Food on weekend"),
        "ac_rooms": kv.get("AC Rooms"),
        "preferred_tenants": kv.get("Preferred Tenants"),
        "total_beds": _int(kv.get("Total Number of Beds")),
        "operating_since": kv.get("Operating Since"),
        "gate_closing": kv.get("Gate Closing Time"),
        "house_rules": rules,
        "amenities": amenities,
        "rating": rating,
        "rating_count": rating_count,
        "detail_images": imgs[:10],
        "detail_description": desc,
    }
