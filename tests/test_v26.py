import json
from datetime import date, datetime, timedelta, timezone

import pandas as pd
import pytest

from bzd import v26


def series(values, start="2019-01-01"):
    d0 = date.fromisoformat(start)
    return {"dates": [(d0 + timedelta(days=i)).isoformat() for i in range(len(values))], "n_total": values}


def test_frozen_config_is_in_the_preregistration():
    v26.check_frozen()


def test_events_need_a_real_drop_a_base_and_a_cooldown():
    vals = [50] * 400
    for i in range(200, 214):  # two weeks at half the ships
        vals[i] = 20
    for i in range(260, 270):  # another drop 60 days later: inside the cooldown
        vals[i] = 20
    for i in range(380, 390):  # a third one 180 days later: a new event
        vals[i] = 20
    ev = v26.events(series(vals), first="2019-04-08", last="2020-12-31")
    assert len(ev) == 2
    first = date.fromisoformat(ev[0])
    assert first == date(2019, 1, 1) + timedelta(days=202)  # third low day: (3*20 + 4*50) / 7 = 37.1 <= 0.80 x 50
    # a quiet chokepoint (base under 10 ships) never fires
    assert v26.events(series([5] * 200 + [1] * 30 + [5] * 170), first="2019-04-08", last="2020-12-31") == []
    # a missing day does not shift the windows
    vals2 = list(vals); vals2[150] = None
    assert v26.events(series(vals2), first="2019-04-08", last="2020-12-31") == ev


def test_outcome_is_basket_minus_benchmark_from_the_rule_dates():
    idx = pd.bdate_range("2024-01-01", periods=60)
    up = pd.Series([100 * 1.01 ** i for i in range(60)], index=idx)
    flat = pd.Series([100.0] * 60, index=idx)
    px = {"FRO": up, "DHT": up, "INSW": None, "SPY": flat}
    o = v26.outcome(px, "petroliere", "2024-01-06", 28)  # Saturday: entry Monday 8 Jan, exit first close from 5 Feb
    assert o == pytest.approx(1.01 ** 20 - 1)
    assert v26.outcome({"SPY": flat}, "petroliere", "2024-01-06", 28) is None
    assert v26.ret(up, "2030-01-01", 5) is None


def test_placebo_is_high_when_events_are_ordinary():
    pools = {"A": [0.0, 0.01, -0.01, 0.02, -0.02] * 20}
    p, m = v26.placebo([("A", 0.0)] * 6, pools, draws=2000)
    assert p > .3 and abs(m) < .01
    p, _ = v26.placebo([("A", 0.05)] * 6, pools, draws=2000)
    assert p < .01


def test_registra_first_run_only_marks_then_counts_new_grave_stories(tmp_path):
    item = lambda title, places: {"title": title, "time": "2026-12-16T10:00+00:00", "places": places, "level": 3, "goods": [], "pub": "x", "theme": "attacchi"}
    t0 = datetime(2026, 12, 16, 12, tzinfo=timezone.utc)
    old = [item(f"Old tanker attack number {i} in Hormuz", ["hormuz"]) for i in range(5)]
    r = v26.registra(root=tmp_path, now=t0, news_items=old, transits={})
    assert r["first_run"] and r["news_events"] == 0
    new = old + [item("Drone hits LNG carrier off Oman", ["hormuz"]), item("Mines found near Kharg terminal", ["hormuz"]),
                 item("Tanker seized by Iranian navy", ["hormuz"]), item("Panama Canal sells out slots", ["panama"])]
    r = v26.registra(root=tmp_path, now=t0 + timedelta(hours=6), news_items=new, transits={})
    st = json.loads((tmp_path / "v26" / "stato.json").read_text())
    assert r["news_events"] == 1 and st["news_events"][0]["place"] == "hormuz" and st["news_events"][0]["basket"] == "petroliere"
    # within 7 days no second event at the same place
    more = new + [item(f"Fresh strike {i} on tanker in Hormuz", ["hormuz"]) for i in range(3)]
    assert v26.registra(root=tmp_path, now=t0 + timedelta(days=2), news_items=more, transits={})["news_events"] == 1


def test_transit_events_forward_only_after_the_freeze(tmp_path):
    vals = [50] * 2000
    for i in range(1900, 1915):
        vals[i] = 10
    s = series(vals, start="2021-09-01")  # day 1900 is 2026-11-14 (before the freeze)
    r = v26.registra(root=tmp_path, now=datetime(2026, 12, 20, tzinfo=timezone.utc), news_items=[], transits={"Suez Canal": s})
    assert r["transit_events"] == 0
