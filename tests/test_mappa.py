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
    assert p["hormuz"]["n"] == 1 and p["hormuz"]["name"] == "Stretto di Hormuz" and -180 <= p["IND"]["lon"] <= 180


def test_trade_news_stay_out_of_the_sentiment():
    from bzd import jobs as J, texts as T
    for j in J.trade_news_jobs():
        assert j.name.startswith(T.SKIP_JOBS) and j.name.startswith(M.NEWS_SHIPPING)
