import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

import commute
import pg_parse


def test_parse_avail_and_gender():
    rooms = pg_parse.parse_avail('[{"1":"Single Room With AC,25000"},{"2":"Twin Sharing Without AC,12000"},{"3":"Triple Sharing With AC,9500"}]')
    assert [r["sharing"] for r in rooms] == ["single", "double", "triple"]
    assert [r["ac"] for r in rooms] == [True, False, True]
    assert [r["rent"] for r in rooms] == [25000, 12000, 9500]
    assert pg_parse.normalize_gender("Girls & Boys") == "coed"
    assert pg_parse.normalize_gender("Boys") == "boys"
    assert pg_parse.normalize_gender("Girls") == "girls"


def test_commute_powai_and_thane():
    # Powai local point
    d_powai, r_km = commute.peak_drive_estimate(240, 2000, 1800)
    assert 10 <= d_powai <= 18
    assert r_km == 2.0

    # Thane West station transit estimate should be well under 50 min
    tr_min, via, stn_m = commute.transit_estimate(19.1880, 72.9740)
    assert tr_min is not None and tr_min <= 45
    assert "Thane" in via

    # Virar station now resolves transit (~103 min to Powai)
    tr_virar, via_virar, _ = commute.transit_estimate(19.4500, 72.8000)
    assert tr_virar is not None and "Virar" in via_virar

    # Truly outside MMR (> 3.5 km from any listed station) returns None transit
    tr_far, _, _ = commute.transit_estimate(19.7500, 72.8000)
    assert tr_far is None


def test_furnishing_and_amenity_normalization():
    import build_mumbai_pg

    assert build_mumbai_pg.normalize_amenity("Food Not Available") is None
    assert build_mumbai_pg.normalize_amenity("AC Not") is None
    assert build_mumbai_pg.normalize_amenity("Cupboard") == "Wardrobe / Cupboard"
    assert build_mumbai_pg.normalize_amenity("Wifi Available") == "WiFi"

    found = build_mumbai_pg.extract_furnishings_from_text("Fully furnished room with study table, wardrobe, attached bathroom and geyser.")
    assert "Study Table" in found
    assert "Wardrobe / Cupboard" in found
    assert "Attached Washroom" in found
    assert "Geyser" in found

    neg = build_mumbai_pg.extract_furnishings_from_text("Room has no study table.")
    assert "Study Table" not in neg
