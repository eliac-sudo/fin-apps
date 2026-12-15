from datetime import date, timedelta

from bzd import stretti as ST


def row(name, day, n):
    return {"portname": name, "date": day, "n_total": n, "n_tanker": 1, "n_container": 2, "n_dry_bulk": 3, "capacity": 10}


def test_merge_puts_new_rows_in_by_date_and_new_wins():
    old = ST.merge(None, [row("Suez Canal", "2026-01-02", 50), row("Suez Canal", "2026-01-01", 40)])
    assert old["Suez Canal"]["dates"] == ["2026-01-01", "2026-01-02"] and old["Suez Canal"]["n_total"] == [40, 50]
    new = ST.merge(old, [row("Suez Canal", "2026-01-02", 55), row("Suez Canal", "2026-01-03", 60), row("Panama Canal", "2026-01-03", 30)])
    assert new["Suez Canal"]["n_total"] == [40, 55, 60] and new["Panama Canal"]["dates"] == ["2026-01-03"]


def test_summary_week_base_and_year(tmp_path):
    d0 = date(2025, 1, 1)
    n = [50] * 400 + [25] * 7
    s = {"dates": [(d0 + timedelta(days=i)).isoformat() for i in range(len(n))], "n_total": n,
         "n_tanker": n, "n_container": n, "n_dry_bulk": n, "capacity": n}
    sm = ST.summary(s)
    assert sm["week"] == 25 and sm["base"] == 50 and sm["vs_base"] == -0.5 and sm["vs_year"] == -0.5
    ST.save("transiti.json", {"Suez Canal": s}, tmp_path)
    ST.save("gscpi.json", {"at": "x", "months": [["2026-10", 1.2], ["2026-11", 1.1]]}, tmp_path)
    v = ST.view(tmp_path)
    assert v["last"] == s["dates"][-1] and v["chokepoints"][0]["shown"] and v["gscpi"]["values"] == [1.2, 1.1]
    assert len(v["chokepoints"][0]["weekly"]) == 52


def test_mean_skips_missing_days():
    assert ST.mean([1, None, 3]) == 2 and ST.mean([None]) is None
