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

    # Far away point (> 3.5 km from any listed station) returns None transit
    tr_far, _, _ = commute.transit_estimate(19.4500, 72.8000)
    assert tr_far is None
