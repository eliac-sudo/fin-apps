"""MAP (in the lab): sea trade on a world map, shown as information, never as a trade signal.

    ports        ships calling at each country's ports and tonnes loaded and unloaded, last 30 days against the same days a year
                 before, by kind of ship (IMF PortWatch, from AIS positions, about 4 days late)
    world        the same for the whole world, day by day, this year against last year
    chokepoints  the 28 straits PortWatch follows: ships a year by kind and the main goods (its daily transits now need a token)
    disruptions  events that hit ports (earthquakes, cyclones, floods) from PortWatch's database
    routes       the main sea lanes, drawn by hand from public maps: what goes where, not live traffic
    transport    what moving goods costs on the market: dry bulk and tanker freight ETFs and container lines (Yahoo)

    python -m bzd.mappa      prints the view
"""
import json, sys, time, urllib.parse, urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

PW = "https://services9.arcgis.com/weJ1QsnbMYJlCHdG/arcgis/rest/services"
WORLD = Path(__file__).with_name("world110.json")


def cache_file():
    """The last good view, so a restart doesn't have to ask PortWatch again (it rate-limits)."""
    from .recorder import BASE
    import os
    return Path(os.environ.get("BZD_DATA", BASE / "data")) / "mappa" / "view.json"


def load_cached():
    try:
        return json.loads(cache_file().read_text())
    except (OSError, ValueError):
        return None


def save_cached(view):
    f = cache_file()
    f.parent.mkdir(parents=True, exist_ok=True)
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(view, ensure_ascii=False, default=str))
    tmp.replace(f)
KINDS = {"tutto": "", "container": "_container", "rinfuse": "_dry_bulk", "petroliere": "_tanker"}
MIN_CALLS = 60  # a country's kind of ship needs this many calls in the year-before window to get a change, else it's noise
WINDOW = 30
TRANSPORT = [
    ("BDRY", "Noli rinfuse secche", "ETF sui future dei noli delle navi da carico secco (ferro, carbone, grano)"),
    ("BWET", "Noli petroliere", "ETF sui future dei noli delle petroliere"),
    ("ZIM", "ZIM", "Compagnia di container, molto legata ai noli spot"),
    ("MAERSK-B.CO", "Maersk", "La seconda compagnia di container al mondo"),
    ("HLAG.DE", "Hapag-Lloyd", "Compagnia di container tedesca"),
]
# Main sea lanes: what goes where, from public maps (EIA chokepoints, UNCTAD). Each is a list of [lon, lat] lines; a line
# stops at ±180 so the Pacific can be crossed.
ROUTES = [
    {"name": "Asia–Europa da Suez", "kind": "container", "via": "Malacca, Bab el-Mandeb, Suez, Gibilterra",
     "lines": [[[121.8, 30.5], [118, 21], [110, 12], [104.3, 1.2], [100, 4], [95, 6], [80, 5.3], [60, 13], [48, 12.3], [43.3, 12.6], [38, 20],
                [33.5, 27.5], [32.5, 29.9], [32.3, 31.3], [25, 34], [15, 36.5], [5, 37.5], [-5.7, 35.95], [-10, 39], [-9.5, 44], [-5, 48.5], [1.5, 51], [4, 52]]]},
    {"name": "Asia–Europa dal Capo", "kind": "container", "via": "Malacca, Capo di Buona Speranza",
     "lines": [[[104.3, 1.2], [100, 4], [95, 6], [80, 3], [60, -12], [42, -30], [20, -36.5], [10, -30], [0, -12], [-15, 4], [-20, 20], [-12, 38], [-9.5, 44],
                [-5, 48.5], [1.5, 51], [4, 52]]]},
    {"name": "Transpacifico", "kind": "container", "via": "Pacifico del Nord",
     "lines": [[[121.8, 30.5], [130, 33], [145, 38], [180, 45]], [[-180, 45], [-150, 44], [-130, 38], [-118.3, 33.7]]]},
    {"name": "Asia–Costa Est USA", "kind": "container", "via": "Panama",
     "lines": [[[121.8, 30.5], [140, 28], [180, 22]], [[-180, 22], [-130, 14], [-95, 10], [-79.6, 8.9], [-79.9, 9.4], [-76, 15], [-73.7, 20], [-73, 26], [-74, 40.5]]]},
    {"name": "Transatlantico", "kind": "container", "via": "Manica",
     "lines": [[[4, 52], [1.5, 51], [-5, 49.5], [-30, 46], [-60, 42], [-74, 40.5]]]},
    {"name": "Petrolio e gas dal Golfo all'Asia", "kind": "petrolio", "via": "Hormuz, Malacca",
     "lines": [[[50.2, 26.7], [54, 26.5], [56.5, 26.4], [58.5, 23.5], [65, 18], [78, 6], [80, 5.3], [95, 6], [100, 4], [104.3, 1.2], [110, 10], [118, 21], [123, 28], [129, 34], [135, 34]]]},
    {"name": "Petrolio e gas dal Golfo all'Europa", "kind": "petrolio", "via": "Hormuz, Bab el-Mandeb, Suez",
     "lines": [[[50.2, 26.7], [54, 26.5], [56.5, 26.4], [58.5, 23.5], [55, 15], [48, 12.3], [43.3, 12.6], [38, 20], [33.5, 27.5], [32.5, 29.9], [32.3, 31.3], [25, 35], [15, 37]]]},
    {"name": "Petrolio russo dal Baltico", "kind": "petrolio", "via": "Danimarca, Manica",
     "lines": [[[28.5, 59.8], [22, 58.5], [18, 56], [12.8, 55.5], [11, 57.5], [8, 57.6], [3, 54], [1.5, 51], [-5, 48.5], [-10, 40], [-5.7, 35.95], [5, 37.5], [15, 36.5], [25, 34], [32.3, 31.3]]]},
    {"name": "Ferro e carbone dall'Australia alla Cina", "kind": "rinfuse", "via": "Lombok, Makassar",
     "lines": [[[118.6, -20.3], [116.5, -12], [115.8, -8.5], [118.5, -3], [119.3, 3], [120.4, 12.5], [119, 18], [119.8, 24.7], [122.5, 30], [121, 36]]]},
    {"name": "Ferro e soia dal Brasile all'Asia", "kind": "rinfuse", "via": "Capo di Buona Speranza",
     "lines": [[[-40.2, -20.3], [-30, -26], [0, -35], [20, -36.5], [50, -30], [80, -15], [100, -8], [105.8, -6], [108, 3], [114, 14], [119.8, 24.7], [122.5, 30]]]},
    {"name": "Grano e soia dal Golfo USA all'Asia", "kind": "rinfuse", "via": "Panama",
     "lines": [[[-89.7, 29], [-86, 23], [-81, 15], [-79.9, 9.4], [-79.6, 8.9], [-95, 12], [-130, 24], [-180, 33]], [[180, 33], [150, 34], [130, 33], [122.5, 31]]]},
    {"name": "Grano dal Mar Nero", "kind": "rinfuse", "via": "Bosforo, Dardanelli",
     "lines": [[[30.7, 46.3], [31, 43.5], [29.1, 41.2], [26.4, 40.1], [25.5, 37], [29.9, 31.5]]]},
]


def get(url, timeout=30, tries=3):
    """JSON from a URL; PortWatch's ArcGIS times out now and then, so up to 3 tries a few seconds apart."""
    for i in range(tries):
        try:
            return json.loads(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=timeout).read())
        except (OSError, ValueError):
            if i == tries - 1:
                raise
            time.sleep(3 * (i + 1))


def query(service, where, fields="*", order="ObjectId"):
    """Every row of a PortWatch layer that matches, 1000 at a time."""
    out, off = [], 0
    while True:
        q = urllib.parse.urlencode({"where": where, "outFields": fields, "orderByFields": order, "resultOffset": off, "resultRecordCount": 1000,
                                    "returnGeometry": "false", "f": "json"})
        d = get(f"{PW}/{service}/FeatureServer/0/query?{q}")
        if "error" in d:
            raise RuntimeError(d["error"].get("message", "PortWatch"))
        rows = [f["attributes"] for f in d.get("features", [])]
        out += rows
        if not d.get("exceededTransferLimit") and len(rows) < 1000:
            return out
        off += len(rows)


def fields():
    out = ["ISO3", "country", "date"]
    for k in KINDS.values():
        out += [f"portcalls{k or ''}", f"import{k}", f"export{k}"]
    return ",".join(out)


def sums(rows):
    """{iso: {kind: [calls, tonnes]}} over the rows."""
    out = {}
    for r in rows:
        c = out.setdefault(r["ISO3"], {"name": r["country"], **{k: [0, 0.0] for k in KINDS}})
        for k, s in KINDS.items():
            c[k][0] += r.get(f"portcalls{s}") or 0
            c[k][1] += (r.get(f"import{s}") or 0) + (r.get(f"export{s}") or 0)
    return out


def ports():
    stat = get(f"{PW}/Daily_Trade_Data_REG/FeatureServer/0/query?" + urllib.parse.urlencode(
        {"where": "1=1", "outStatistics": json.dumps([{"statisticType": "max", "onStatisticField": "date", "outStatisticFieldName": "m"}]), "f": "json"}))
    last = date.fromisoformat(stat["features"][0]["attributes"]["m"])
    first = last - timedelta(days=WINDOW - 1)
    ago = lambda d: d - timedelta(days=364)  # same weekdays a year before
    between = lambda a, b: f"date >= DATE '{a.isoformat()}' AND date <= DATE '{b.isoformat()}'"
    now, before = sums(query("Daily_Trade_Data_REG", between(first, last), fields())), sums(query("Daily_Trade_Data_REG", between(ago(first), ago(last)), fields()))
    countries, regions = [], []
    for iso, c in now.items():
        p = before.get(iso)
        row = {"iso": iso, "name": c["name"]}
        for k in KINDS:
            calls, tons = c[k]
            pc, pt = p[k] if p else (0, 0.0)
            row[k] = {"calls": calls, "tons": round(tons), "calls_before": pc, "tons_before": round(pt),
                      "change": round(tons / pt - 1, 4) if pc >= MIN_CALLS and pt > 0 else None}
        (countries if iso.isalpha() and len(iso) == 3 and iso != "WLD" else regions).append(row)
    world_rows = query("Daily_Trade_Data_REG", f"ISO3='WLD' AND date >= DATE '{ago(last - timedelta(days=179)).isoformat()}'", fields(), "date")
    by_day = {r["date"]: r for r in world_rows}
    days = [last - timedelta(days=i) for i in range(179, -1, -1)]
    tons = lambda r, s: None if r is None else (r.get(f"import{s}") or 0) + (r.get(f"export{s}") or 0)
    world = {"dates": [d.isoformat() for d in days],
             **{k: {"now": [tons(by_day.get(d.isoformat()), s) for d in days], "before": [tons(by_day.get(ago(d).isoformat()), s) for d in days]} for k, s in KINDS.items()}}
    wld = now.get("WLD")
    wb = before.get("WLD")
    total = {k: {"tons": round(wld[k][1]), "change": round(wld[k][1] / wb[k][1] - 1, 4) if wb and wb[k][1] else None} for k in KINDS} if wld else None
    return {"last": last.isoformat(), "first": first.isoformat(), "window": WINDOW, "countries": countries, "regions": regions, "world": world, "total": total}


def chokepoints():
    rows = query("PortWatch_chokepoints_database", "1=1")
    return [{"name": r["portname"], "lat": round(r["lat"], 2), "lon": round(r["lon"], 2), "ships": r["vessel_count_total"],
             "mix": {"container": r["vessel_count_container"], "rinfuse": r["vessel_count_dry_bulk"], "petroliere": r["vessel_count_tanker"],
                     "altro": (r["vessel_count_general_cargo"] or 0) + (r["vessel_count_RoRo"] or 0)},
             "goods": [g for g in (r.get("industry_top1"), r.get("industry_top2"), r.get("industry_top3")) if g]} for r in rows]


def disruptions(days=180):
    since = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")
    rows = query("portwatch_disruptions_database", f"todate >= TIMESTAMP '{since}' OR fromdate >= TIMESTAMP '{since}'",
                 "eventid,eventtype,eventname,alertlevel,country,fromdate,todate,lat,long,n_affectedports,severitytext", "fromdate DESC")
    iso = lambda ms: datetime.fromtimestamp(ms / 1000, timezone.utc).date().isoformat() if ms else None
    return [{"id": r["eventid"], "type": r["eventtype"], "name": r["eventname"], "level": r["alertlevel"], "country": r["country"], "from": iso(r["fromdate"]),
             "to": iso(r["todate"]), "lat": r["lat"], "lon": r["long"], "ports": r["n_affectedports"] or 0, "severity": r["severitytext"]} for r in rows]


def transport(errors):
    out = []
    for sym, name, what in TRANSPORT:
        try:
            r = get(f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}?interval=1d&range=1y", 20)["chart"]["result"][0]
            pts = [(datetime.fromtimestamp(t, timezone.utc).date().isoformat(), c) for t, c in zip(r["timestamp"], r["indicators"]["quote"][0]["close"]) if c is not None]
        except Exception as e:
            errors["yahoo_" + sym] = type(e).__name__
            continue
        if len(pts) < 30:
            continue
        v = [c for _, c in pts]
        ch = lambda n: v[-1] / v[-1 - n] - 1 if len(v) > n else None
        out.append({"symbol": sym, "name": name, "what": what, "currency": r["meta"].get("currency"), "price": v[-1], "date": pts[-1][0],
                    "m1": ch(21), "m3": ch(63), "y1": v[-1] / v[0] - 1, "dates": [d for d, _ in pts], "values": [round(c, 4) for c in v]})
    return out


def view():
    errors = {}
    res = {"at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "routes": ROUTES, "errors": errors}
    for k, fn in (("ports", ports), ("chokepoints", chokepoints), ("disruptions", disruptions)):
        try:
            res[k] = fn()
        except Exception as e:
            errors[k] = type(e).__name__
            res[k] = None
    res["transport"] = transport(errors)
    return res


def world():
    return WORLD.read_bytes()


if __name__ == "__main__":
    v = view()
    p = v.get("ports") or {}
    print(json.dumps({"errors": v["errors"], "last": p.get("last"), "countries": len(p.get("countries") or []), "regions": [(r["iso"], r["name"]) for r in p.get("regions") or []],
                      "total": p.get("total"), "chokepoints": len(v.get("chokepoints") or []), "disruptions": (v.get("disruptions") or [])[:5],
                      "transport": [(t["name"], round(t["price"], 2), t["m1"]) for t in v["transport"]]}, indent=1, ensure_ascii=False, default=str))
    sys.exit(0)
