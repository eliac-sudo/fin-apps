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


def _rss(items):
    body = "".join(f"<item><title>{t}</title><link>{u}</link><pubDate>{d}</pubDate></item>" for t, u, d in items)
    return f'<?xml version="1.0"?><rss><channel>{body}</channel></rss>'.encode()


def test_news_keeps_trade_headlines_and_places_them(tmp_path):
    import gzip
    from datetime import datetime, timezone
    M._FILES.clear()
    day = tmp_path / "raw" / "news_gnews_oil_price" / "2026-12-15"
    day.mkdir(parents=True)
    (day / "120000.xml.gz").write_bytes(gzip.compress(_rss([
        ("Five tankers ablaze in Strait of Hormuz, Iran says - Reuters", "https://news.google.com/a", "Mon, 14 Dec 2026 16:30:00 GMT"),
        ("Five tankers ablaze in Strait of Hormuz, Iran says - Reuters", "https://news.google.com/a", "Mon, 14 Dec 2026 16:30:00 GMT"),
        ("Warren Buffett leaves money for family - Reuters", "https://news.google.com/b", "Mon, 14 Dec 2026 22:35:00 GMT"),
        ("India, US agree to trade deal - Reuters", "javascript:alert(1)", "Tue, 15 Dec 2026 07:41:00 GMT"),
        ("Old tanker story - Reuters", "https://news.google.com/c", "Mon, 01 Dec 2026 07:41:00 GMT"),
    ])))
    crypto = tmp_path / "raw" / "news_coindesk" / "2026-12-15"
    crypto.mkdir(parents=True)
    (crypto / "120000.xml.gz").write_bytes(gzip.compress(_rss([("Bitcoin tanker of liquidity", "https://x", "Tue, 15 Dec 2026 07:00:00 GMT")])))
    n = M.news(root=tmp_path, now=datetime(2026, 12, 15, 12, tzinfo=timezone.utc))
    titles = [i["title"] for i in n["items"]]
    assert titles == ["India, US agree to trade deal", "Five tankers ablaze in Strait of Hormuz, Iran says"]
    deal, hormuz = n["items"]
    assert deal["theme"] == "dazi" and deal["places"] == ["USA", "IND"] and deal["url"] is None and deal["pub"] == "Reuters"
    assert hormuz["theme"] == "attacchi" and hormuz["places"][:2] == ["hormuz", "IRN"]
    p = {x["key"]: x for x in n["places"]}
    # only grave facts reach the map, and a strait takes the story instead of the countries it names
    assert list(p) == ["hormuz"] and p["hormuz"]["n"] == 1 and p["hormuz"]["name"] == "Stretto di Hormuz" and -180 <= p["hormuz"]["lon"] <= 180
    assert hormuz["level"] == 3 and deal["level"] == 1 and "petrolio" in hormuz["goods"] and p["hormuz"]["goods"]
    assert dict(n["names"])["IND"] == "India"


def test_news_levels_drop_noise_and_keep_crises():
    assert M.level("Drone hits tanker near Iraq's Basra oil port, officials say") == 3
    assert M.level("Russia Bans LPG Exports as Fuel Crisis Deepens") == 3
    assert M.level("Dockworkers and tally clerks call 24-hour strike at Cyprus ports on 18 December") == 3
    assert M.level("Panama Canal faces another squeeze: shallower draft limit begins December 27") == 3
    assert M.level("Trump's 50% tariffs on Canada take effect as Carney vows to retaliate") == 2
    assert M.level("Fresh Hormuz Attacks Shrugged Off As Glut-Wary Traders Keep Oil Near 4-Month Lows") == 2  # market story, not a new event
    assert M.level("Red Sea shipping grows but remains below pre-2023 Houthi attack levels") == 2
    assert M.level("India, US agree to trade deal") == 1
    for noise in ("Belships builds up Japanese bulker orderbook", "Indian shares end muted as investors assess US trade deal",
                  "Cyberattacks on Maritime Infrastructure and the Potential for Cascading Effects", "Selfless acts of courage honoured at IMO Bravery Awards",
                  "Banchero Costa Weekly Market Report, Week 50 2026"):
        assert M.level(noise) == 0, noise


def test_news_goods_from_words_else_from_the_place():
    assert M.goods("Qatari LNG tanker damaged in Hormuz", ["hormuz"]) == ["petrolio", "gas"]
    assert M.goods("Wheat shipments halted", []) == ["cereali"]
    assert M.goods("Ship traffic nears halt", ["taiwan"]) == ["chip", "container"]
    assert M.goods("Ship traffic nears halt", []) == []


def test_news_group_merges_the_same_fact():
    it = lambda title, t, pub, places=(): {"title": title, "time": t, "pub": pub, "places": list(places), "level": M.level(title), "goods": M.goods(title, places), "theme": "attacchi"}
    items = [it("Qatari LNG carrier struck by unidentified object in Strait of Hormuz", "2026-12-15T10:00+00:00", "Al Jazeera", ["hormuz", "QAT"]),
             it("Qatar LNG carrier hit by unidentified object in Strait of Hormuz", "2026-12-15T09:00+00:00", "Reuters", ["hormuz", "QAT"]),
             it("India, US agree to trade deal", "2026-12-15T08:00+00:00", "Reuters", ["USA", "IND"])]
    g = M.group(items)
    assert len(g) == 2 and g[0]["n"] == 2 and g[0]["pubs"] == ["Al Jazeera", "Reuters"] and g[1]["n"] == 1


def test_trade_news_stay_out_of_the_sentiment():
    from bzd import jobs as J, texts as T
    for j in J.trade_news_jobs():
        assert j.name.startswith(T.SKIP_JOBS) and j.name.startswith(M.NEWS_SHIPPING)
