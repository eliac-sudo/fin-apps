"""MAP (in the lab): sea trade on a world map, shown as information, never as a trade signal.

    ports        ships calling at each country's ports and tonnes loaded and unloaded, last 30 days against the same days a year
                 before, by kind of ship (IMF PortWatch, from AIS positions, about 4 days late)
    world        the same for the whole world, day by day, this year against last year
    chokepoints  the 28 straits PortWatch follows: ships a year by kind and the main goods (its daily transits now need a token)
    disruptions  events that hit ports (earthquakes, cyclones, floods) from PortWatch's database
    routes       the main sea lanes, drawn by hand from public maps: what goes where, not live traffic
    transport    what moving goods costs on the market: dry bulk and tanker freight ETFs and container lines (Yahoo)
    news         headlines on sea trade from the recorder's news feeds (shipping sites and Google News searches), placed on straits,
                 ports and countries by keywords and sorted by theme; no model, no cost. Third-party text, shown as text only

    python -m bzd.mappa      prints the view
"""
import gzip, json, os, re, sys, time, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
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


# News on sea trade. Shipping sites pass whole; general feeds only with a trade word. Crypto feeds are left out.
NEWS_SHIPPING = ("news_gcaptain", "news_splash247", "news_hellenicshipping", "news_loadstar", "news_gnews_trade_")
NEWS_GENERAL = ("news_oilprice", "news_zerohedge", "news_marketwatch", "news_wsj_markets", "news_investing", "news_gnews_")
TRADE = re.compile(r"shipping|shipowner|shipment|freight|tanker|bulker|bulk carrier|container ?ship|\bcontainers?\b|vessel|cargo|\bports?\b(?! of call)|"
                   r"strait|canal\b|blockade|tariff|trade (?:deal|talks|war|deficit|surplus|pact|truce)|\bexports?\b|\bimports?\b|export (?:ban|control)|"
                   r"supply chain|dockworker|longshore|\blng carrier|chokepoint|houthi|hormuz|suez|red sea|black sea|panama canal|malacca|maritime|seaborne", re.I)
NEWS_THEMES = [  # first match wins
    ("scioperi", "Scioperi", r"dockworker|longshore|walkout|port strike|labou?r (?:dispute|action)|unions\b|union (?:workers|members|strike)"),
    ("attacchi", "Attacchi e blocchi", r"attack|struck|strike[sd]? (?:on|at|by)|missile|drone|\bmines?\b|mined|seiz|hijack|ablaze|explosion|projectile|hits? (?:a |an )?(?:cargo|ship|tanker|vessel)|hit by|blacklist|blockade|naval|warship|houthi|pirat|escort|convoy|\bstrikes?\b"),
    ("dazi", "Dazi, sanzioni, divieti", r"tariff|trade (?:deal|talks|war|pact|truce)|duties|export (?:control|rule|curb)|curbs|sanction|\bbans?\b|banning|embargo|quota"),
    ("meteo", "Meteo e acqua", r"typhoon|hurricane|cyclone|storm|drought|low water|water levels?|flood|\bfog\b|\bice\b"),
    ("ritardi", "Code e deviazioni", r"congest|delay|backlog|queue|divert|diversion|reroute|detour|around the cape|bottleneck|idle|waiting"),
    ("noli", "Noli e mercato", r"freight rate|charter|rates?\b|index|baltic dry|scfi|drewry|earnings|profit|merger|acquisition|offer for|orders?\b"),
]
# Where a headline is. Straits and ports first: a headline gets the first specific place it names, else the first country.
NEWS_PLACES = [
    ("hormuz", "Stretto di Hormuz", 56.4, 26.5, r"hormuz|gulf of oman|persian gulf|kharg|ras tanura|fujairah"),
    ("redsea", "Mar Rosso e Bab el-Mandeb", 42.5, 14.5, r"red sea|bab[- ]el[- ]mandeb|gulf of aden|houthi"),
    ("suez", "Canale di Suez", 32.4, 30.6, r"suez"),
    ("panama", "Canale di Panama", -79.7, 9.1, r"panama canal"),
    ("malacca", "Stretto di Malacca", 100.5, 3.0, r"malacca|singapore strait"),
    ("bosforo", "Bosforo", 29.05, 41.1, r"bosph?orus|turkish straits|dardanelles"),
    ("marnero", "Mar Nero", 33.0, 44.0, r"black sea|odesa|odessa|novorossiysk"),
    ("taiwan", "Stretto di Taiwan", 119.6, 24.4, r"taiwan strait"),
    ("capo", "Capo di Buona Speranza", 18.5, -34.6, r"cape of good hope|around the cape|via the cape"),
    ("gibilterra", "Gibilterra", -5.6, 35.95, r"gibraltar"),
    ("manica", "Manica", 1.4, 50.9, r"english channel|dover strait"),
    ("baltico", "Mar Baltico", 19.0, 57.5, r"baltic sea|primorsk|ust-luga"),
    ("mcinese", "Mar Cinese Meridionale", 114.0, 13.0, r"south china sea"),
    ("mississippi", "Fiume Mississippi", -90.5, 31.0, r"mississippi river"),
    ("reno", "Reno", 7.0, 50.6, r"\brhine\b"),
    ("rotterdam", "Rotterdam", 4.1, 51.95, r"rotterdam"),
    ("anversa", "Anversa", 4.3, 51.3, r"antwerp"),
    ("amburgo", "Amburgo", 9.95, 53.55, r"hamburg"),
    ("shanghai", "Shanghai e Ningbo", 121.9, 30.6, r"shanghai|ningbo|yangshan"),
    ("shenzhen", "Shenzhen e Hong Kong", 114.2, 22.3, r"shenzhen|yantian|hong kong port|port of hong kong"),
    ("singapore", "Singapore", 103.85, 1.25, r"singapore"),
    ("busan", "Busan", 129.05, 35.1, r"busan"),
    ("losangeles", "Los Angeles e Long Beach", -118.25, 33.72, r"los angeles|long beach"),
    ("houston", "Houston e Golfo del Messico", -94.9, 29.3, r"houston|corpus christi|gulf of mexico|gulf of america|sabine pass"),
    ("nyc", "New York e New Jersey", -74.05, 40.65, r"port of new york|new jersey port|port newark"),
    ("jebelali", "Jebel Ali", 55.05, 25.0, r"jebel ali"),
    ("santos", "Santos", -46.3, -23.98, r"\bsantos\b"),
]
NEWS_COUNTRIES = [  # (iso, English pattern); the place is the country's middle on the map
    ("CHN", r"china|chinese|beijing"), ("USA", r"\bUS\b|\bU\.S\.|(?i:united states|american|washington|trump)"), ("IRN", r"\biran"), ("SAU", r"saudi"),
    ("QAT", r"qatar"), ("ARE", r"\buae\b|emirat|dubai|abu dhabi"), ("RUS", r"russia|moscow|kremlin"), ("UKR", r"ukrain|kyiv"), ("IND", r"\bindia"),
    ("JPN", r"japan"), ("KOR", r"south korea|korean|seoul"), ("TWN", r"taiwan"), ("DEU", r"german"), ("GBR", r"\bu\.?k\.?\b|britain|british"),
    ("FRA", r"\bfrance|french"), ("ITA", r"\bital"), ("ESP", r"\bspain|spanish"), ("GRC", r"greece|greek"), ("NLD", r"netherlands|dutch"),
    ("NOR", r"norw"), ("TUR", r"turkey|türkiye|turkish"), ("EGY", r"egypt"), ("ISR", r"israel"), ("IRQ", r"\biraq"), ("KWT", r"kuwait"),
    ("OMN", r"\boman\b"), ("YEM", r"yemen"), ("LBY", r"libya"), ("NGA", r"nigeria"), ("ZAF", r"south africa"), ("BRA", r"brazil"), ("ARG", r"argentin"),
    ("CHL", r"chile"), ("PER", r"\bperu"), ("MEX", r"mexic"), ("CAN", r"canad"), ("VEN", r"venezuel"), ("AUS", r"australia"), ("IDN", r"indonesia"),
    ("MYS", r"malaysia"), ("VNM", r"vietnam"), ("THA", r"thailand|thai\b"), ("PHL", r"philippin"), ("PAK", r"pakistan"), ("BGD", r"bangladesh"), ("CYP", r"cypr"), ("GHA", r"ghana|\btema\b"),
    ("KAZ", r"kazakh"),
]
# How much a headline matters to trade. Grave: war, attacks, closures, bans, port strikes. Rilevante: tariffs in force, sanctions, queues,
# weather on a route. Contesto: deals and talks, rates. Noise (company news, market moves, awards, opinion) is dropped.
NEWS_NOISE = re.compile(r"newbuild|orderbook|award|appoint|takes the helm|\bceo\b|chief executive|webinar|conference|summit agenda|podcast|"
                        r"weekly (?:market )?report|market report|broker.s insight|snapshot|bunker (?:fuel|premium|supply)|bunkering|"
                        r"\bshares?\b|stocks?\b|rupee|\bwon\b|yen\b|investors|futures rise|earnings|quarterly|q[1-4] 20|guidance|private placement|"
                        r"acquisition|acquires|merger|sweetens|secures (?:new|charter|future)|locks in|charters|partnership|milestone|"
                        r"decarboni|emission|green ammonia|fueleu|poseidon principles|cyber|bravery|seafarers? (?:day|welfare)|"
                        r"christmas lights|offshore wind|takes delivery|expansion|steps up|\blands\b|launches|valuations?|\btug\b|recycling|press feature|platform|stealth|teams|seismic|sextet|\bpair\b|\bpicks\b|arrests|trafficking|\bdrug\b(?! price)|tracking exposes|voyage optimi|resilience|net-zero|recognized|contributions|friendship|shipbreaking|auction market|cruise|newsletter|outlook:|opinion|why |how |what.s|takeaways|explainer|watch:|watch ", re.I)
NEWS_HARD_NOISE = re.compile(r"cyber|^why |^how |^who |^what|watch:|^watch |opinion|podcast|quiz", re.I)
# Market, court and recovery headlines mention a war but report no new event: at most rilevante
NEWS_SOFT = re.compile(r"\brates?\b|\bindex\b|prices?\b|oil (?:rebounds|slips|falls|rises|edges)|shrugged|lows?\b|confidence|\bcourt\b|\bcase\b|judge|lease|"
                       r"\bgrows\b|returns?\b|resum|recover|eases?\b|reopen|outlook|deadlock|adapts", re.I)
NEWS_GRAVE = re.compile(r"attack|struck|missile|drone|\bmines?\b|naval mine|seiz|hijack|ablaze|explosion|projectile|boarded|pirat|"
                        r"blockade|blacklist|closed|closure|shut|halt|suspend|nears? halt|(?:export|import)s? ban|bans? (?:on )?\w* ?exports?|embargo|"
                        r"walkout|port strike|dockworkers?.{0,40}strike|strike at (?:the )?ports?|conflict zone|fuel crisis|pounding|exports? stall|\bincident\b|strike range|strikes on ships|torch|force majeure|"
                        r"draft (?:limit|restriction)|transits? (?:cut|limit)|crossings? (?:could )?drop|sells? out|drought", re.I)
NEWS_RILEVANTE = re.compile(r"tariffs? (?:take effect|hike|of \d+|on )|\d+% tariff|sanction|export control|curbs?\b|retaliat|"
                            r"congest|backlog|divert|reroute|around the cape|bottleneck|delay|typhoon|hurricane|cyclone|storm|flood|low water|"
                            r"rates? (?:surge|soar|spike|jump)|record (?:high|rates)|risk|threat|warn|traffic (?:slows|falls|drops)|slows?\b", re.I)
# Goods a headline touches: its own words first, else what goes through the place it names.
NEWS_GOODS = [
    ("petrolio", "Petrolio", r"\bcrude|\boil\b|tanker|vlcc|supertanker|diesel|gasoline|fuel|refin|product tanker"),
    ("gas", "Gas e GNL", r"\blng\b|\blpg\b|natural gas|\bgas\b"),
    ("cereali", "Cereali e soia", r"grain|wheat|\bcorn\b|maize|soy|barley|rice\b|palm oil|sugar|fertili[sz]"),
    ("container", "Container e manufatti", r"container|box ?ship|\bteu\b|apparel|textile|footwear|retail|consumer goods|auto(?:mobile|s)?\b|\bcars?\b"),
    ("chip", "Chip e tecnologia", r"chip|semiconductor|quantum|\bai\b|electronics|rare earth"),
    ("metalli", "Metalli e minerali", r"iron ore|steel|copper|alumin|nickel|lithium|cobalt|metal|mining|coal|bulker|bulk carrier|dry bulk"),
    ("farmaci", "Farmaci", r"pharma|drug"),
]
NEWS_PLACE_GOODS = {"hormuz": ["petrolio", "gas"], "redsea": ["container", "petrolio"], "suez": ["container", "petrolio"], "panama": ["container", "gas", "cereali"],
                    "malacca": ["container", "petrolio"], "bosforo": ["cereali", "petrolio"], "marnero": ["cereali", "petrolio"], "taiwan": ["chip", "container"],
                    "capo": ["container", "petrolio"], "baltico": ["petrolio"], "mcinese": ["container", "petrolio"], "mississippi": ["cereali"], "reno": ["metalli", "petrolio"],
                    "QAT": ["gas"], "IRN": ["petrolio"], "SAU": ["petrolio"], "IRQ": ["petrolio"], "KWT": ["petrolio"], "ARE": ["petrolio"], "RUS": ["petrolio", "gas", "cereali"],
                    "UKR": ["cereali"], "TWN": ["chip"], "AUS": ["metalli"], "BRA": ["cereali", "metalli"], "CHL": ["metalli"]}
NEWS_LEVELS = {3: "grave", 2: "rilevante", 1: "contesto"}
_STOP = set("the a an of in on at to for and or with as by from after amid over says say said is are be will its it into new us u s".split())
NEWS_HOURS = 96
_FILES = {}  # raw file -> its trade rows


def _middles():
    """A point inside each country: the middle of its biggest ring's bounding box."""
    out = {}
    for c in json.loads(WORLD.read_text()):
        ring = max((r for poly in c["rings"] for r in ([poly] if isinstance(poly[0][0], (int, float)) else poly)), key=len, default=None)
        if ring:
            xs, ys = [p[0] for p in ring], [p[1] for p in ring]
            out[c["iso"]] = (c["name"], round((min(xs) + max(xs)) / 2, 2), round((min(ys) + max(ys)) / 2, 2))
    return out


def _feed_rows(body):
    """(time, url, title, summary) from RSS or Atom."""
    from . import texts as T
    out = []
    for el in ET.fromstring(body).iter():
        if T.local(el.tag) not in ("item", "entry"):
            continue
        f = {}
        for c in el:
            name = T.local(c.tag)
            if name == "link":
                f.setdefault("link", (c.text or "").strip() or c.get("href", ""))
            elif name not in f:
                f[name] = c.text or ""
        out.append((T.parse_time(f.get("pubDate") or f.get("published") or f.get("updated") or f.get("date")), f.get("link", ""),
                    T.clean(f.get("title", "")), T.clean(f.get("description") or f.get("summary") or "")[:300]))
    return out


def news(root=None, now=None, hours=NEWS_HOURS):
    """Stories on sea trade of the last `hours`, newest first, each with its weight, theme, goods and places; the places with grave stories."""
    items, middles = headlines(root, now, hours)
    return _stories(items, middles, hours)


def headlines(root=None, now=None, hours=NEWS_HOURS):
    """The single headlines (noise dropped), newest first, and the countries' middles."""
    from .recorder import BASE
    root = Path(root or os.environ.get("BZD_DATA", BASE / "data")) / "raw"
    now = now or datetime.now(timezone.utc)
    start = now - timedelta(hours=hours)
    days = {(now - timedelta(days=d)).strftime("%Y-%m-%d") for d in range(hours // 24 + 2)}
    middles, seen, items, used = _middles(), set(), [], set()
    places = [(k, n, lon, lat, re.compile(p, re.I)) for k, n, lon, lat, p in NEWS_PLACES]
    countries = [(iso, re.compile(p, 0 if iso == "USA" else re.I)) for iso, p in NEWS_COUNTRIES]
    themes = [(k, re.compile(p, re.I)) for k, _, p in NEWS_THEMES]
    for job_dir in sorted(root.iterdir()) if root.exists() else []:
        job = job_dir.name
        shipping = job.startswith(NEWS_SHIPPING)
        if not (shipping or job.startswith(NEWS_GENERAL)):
            continue
        # A feed answer holds its latest items, often days of them: the last 6 answers and 4 a day are enough
        per_day = [sorted(d.glob("*.gz")) for d in sorted(job_dir.iterdir()) if d.name in days]
        files = [f for day in per_day for f in day[::max(1, len(day) // 4)]] + (per_day[-1][-6:] if per_day else [])
        for path in sorted(set(files), key=lambda p: (p.parent.name, p.name), reverse=True):
            used.add(path)
            if path not in _FILES:  # a saved answer never changes: parse it once per process
                try:
                    _FILES[path] = [r for r in _feed_rows(gzip.open(path).read()) if r[0] and r[2] and (shipping or TRADE.search(r[2]))]
                except Exception:  # one malformed response must not stop the others
                    _FILES[path] = []
            rows = _FILES[path]
            for t, url, title, _ in rows:
                if not title or t is None or not (start <= t <= now):
                    continue
                pub = None
                if job.startswith("news_gnews_") and " - " in title:
                    title, pub = title.rsplit(" - ", 1)
                key = re.sub(r"[^a-z0-9]", "", title.lower())[:70]
                if key in seen or not (shipping or TRADE.search(title)):
                    continue
                seen.add(key)
                where = [(k, n, lon, lat) for k, n, lon, lat, p in places if p.search(title)]
                for iso, p in countries:
                    if iso in middles and p.search(title):
                        where.append((iso, *middles[iso]))
                theme = next((k for k, p in themes if p.search(title)), "altro")
                lvl = level(title)
                if not lvl:
                    continue
                keys = [w[0] for w in where[:4]]
                items.append({"time": t.isoformat(timespec="minutes"), "title": title[:240], "pub": pub or SOURCE_NAMES.get(job, job.removeprefix("news_")),
                              "url": url if url.startswith(("https://", "http://")) else None, "theme": theme, "places": keys,
                              "level": lvl, "goods": goods(title, keys)})
    for path in set(_FILES) - used:
        del _FILES[path]
    items.sort(key=lambda x: x["time"], reverse=True)
    return items, middles


def _stories(items, middles, hours):
    stories = group(items)
    # On the map only places with a grave story; the size is how many grave stories, not how many headlines
    counts, total = {}, {}
    specific = {k for k, *_ in NEWS_PLACES}
    for st in stories:
        own = [k for k in st["places"] if k in specific]
        for k in own or st["places"][:2]:
            total[k] = total.get(k, 0) + 1
            if st["level"] == 3:
                counts.setdefault(k, []).append(st)
    where = {**{k: (n, lon, lat) for k, n, lon, lat, _ in NEWS_PLACES}, **middles}
    pts = sorted(({"key": k, "name": where[k][0], "lon": where[k][1], "lat": where[k][2], "n": len(v), "all": total[k],
                   "sources": sum(s["n"] for s in v), "goods": [g for g, _, _ in NEWS_GOODS if any(g in s["goods"] for s in v)],
                   "top": v[0]["title"], "themes": sorted({s["theme"] for s in v})} for k, v in counts.items()), key=lambda p: (-p["n"], -p["sources"]))
    used_keys = {k for st in stories[:200] for k in st["places"]}
    return {"items": stories[:200], "places": pts, "hours": hours, "headlines": len(items), "names": [[k, where[k][0]] for k in sorted(used_keys) if k in where],
            "themes": [[k, n] for k, n, _ in NEWS_THEMES] + [["altro", "Altro"]], "goods": [[k, n] for k, n, _ in NEWS_GOODS],
            "levels": [[v, k] for v, k in NEWS_LEVELS.items()]}


def level(title):
    """3 grave, 2 rilevante, 1 contesto, 0 noise."""
    if NEWS_HARD_NOISE.search(title):
        return 0
    grave = NEWS_GRAVE.search(title)
    if NEWS_NOISE.search(title) and not grave:
        return 0
    if grave:
        return 2 if NEWS_SOFT.search(title) else 3
    if NEWS_RILEVANTE.search(title):
        return 2
    return 1 if TRADE.search(title) or re.search(r"trade|tariff|export|import|shipping", title, re.I) else 0


def goods(title, places=()):
    own = [k for k, _, p in NEWS_GOODS if re.search(p, title, re.I)]
    if own:
        return own
    out = []
    for k in places:
        out += [g for g in NEWS_PLACE_GOODS.get(k, []) if g not in out]
    return out[:3]


def _words(title):
    return {w[:6] for w in re.findall(r"[a-z0-9]+", title.lower()) if w not in _STOP and len(w) > 2}


def group(items, link=.38):
    """Headlines on the same fact become one story: the newest title, the highest level, all places, goods and sources.
    Two headlines are the same fact when their words overlap enough (Jaccard), within 48 hours."""
    out = []
    for it in items:  # newest first
        w, t = _words(it["title"]), datetime.fromisoformat(it["time"])
        best = None
        for st in out[-120:]:
            if abs((st["_t0"] - t).total_seconds()) > 48 * 3600:
                continue
            j = len(w & st["_w"]) / max(1, len(w | st["_w"]))
            same_place = bool(set(it["places"]) & set(st["places"]))
            if j >= link or (same_place and j >= link * .7):
                best = st
                break
        if best is None:
            out.append({**it, "places": list(it["places"]), "goods": list(it["goods"]), "n": 1, "pubs": [it["pub"]], "_w": w, "_t0": t})
            continue
        best["n"] += 1
        best["level"] = max(best["level"], it["level"])
        if it["pub"] not in best["pubs"]:
            best["pubs"].append(it["pub"])
        for k in it["places"]:
            if k not in best["places"] and len(best["places"]) < 5:
                best["places"].append(k)
        for g in it["goods"]:
            if g not in best["goods"]:
                best["goods"].append(g)
        best["_w"] = best["_w"] | w
    for st in out:
        del st["_w"], st["_t0"]
        st["pubs"] = st["pubs"][:6]
    return out


SOURCE_NAMES = {"news_gcaptain": "gCaptain", "news_splash247": "Splash247", "news_hellenicshipping": "Hellenic Shipping News", "news_loadstar": "The Loadstar",
                "news_oilprice": "OilPrice", "news_zerohedge": "ZeroHedge", "news_marketwatch": "MarketWatch", "news_wsj_markets": "WSJ", "news_investing": "Investing.com"}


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
