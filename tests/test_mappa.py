import json

from bzd import mappa as M


def test_sums_adds_calls_and_tonnes_by_kind():
    rows = [{"ISO3": "ITA", "country": "Italy", "portcalls": 3, "import": 10, "export": 5, "portcalls_tanker": 1, "import_tanker": 4, "export_tanker": None},
            {"ISO3": "ITA", "country": "Italy", "portcalls": 2, "import": 1, "export": 1}]
    s = M.sums(rows)["ITA"]
    assert s["tutto"] == [5, 17.0]
    assert s["petroliere"] == [1, 4.0]
    assert s["container"] == [0, 0.0]


def test_routes_stay_on_the_map():
    for r in M.ROUTES:
        assert r["kind"] in ("container", "petrolio", "rinfuse")
        for line in r["lines"]:
            assert len(line) >= 2
            for lon, lat in line:
                assert -180 <= lon <= 180 and -58 <= lat <= 80


def test_world_file_has_countries():
    w = json.loads(M.world())
    isos = {c["iso"] for c in w}
    assert {"ITA", "CHN", "USA", "FRA", "NOR"} <= isos
    assert all(c["rings"] and all(len(r) >= 3 for r in c["rings"]) for c in w)
