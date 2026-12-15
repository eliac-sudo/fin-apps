"""Everything the app shows, read from saved data. No orders, no paid calls, nothing written."""
import gzip, json, math, re, xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd

from . import flows as FL
from . import liquidity as LQ
from . import wallets as WL
from . import indicators as I
from . import option_lab as L
from . import options_report as O
from . import sentiment as SM
from . import technicals as K
from . import texts as T
from . import thermo as Z
from . import capitulation as CP
from . import zones as ZN
from . import verdicts as VD
from .alerts import CLASS_IT, COND_IT, SETUP_IT, SETUP_MEANS, alert_dir, test_verdict
from .events import crypto_daily, daily, read
from .history import CRYPTO, MARKETS, WATCH, WATCH_CLASS_IT, safe
from .moves import NAMES as MOVE_NAMES, snapshot_files, snapshot_time
from .recorder import BASE

PLAN_KEY = {**{c: c for c in CRYPTO}, "ES=F": "sp500", "NQ=F": "nasdaq", "GC=F": "oro", "SI=F": "argento", "HG=F": "rame", "CL=F": "petrolio", "EURUSD=X": "eur", "USDJPY=X": "jpy", "GBPUSD=X": "gbp", "ZB=F": "tlt"}
SENTIMENT_GROUPS = SM.GROUPS
MIN_MOOD_SIGNALS = 10
CLASS_ORDER = ("crypto", "equities", "bonds", "commodities", "fx", "world", "bonds_eu", "credit")


def clean(x):
    """JSON has no NaN."""
    if isinstance(x, dict):
        return {k: clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [clean(v) for v in x]
    if isinstance(x, (float, np.floating)):
        return None if math.isnan(x) or math.isinf(x) else float(x)
    if isinstance(x, np.integer):
        return int(x)
    return x


def label(market):
    return Z.LABELS.get(market, market).replace("&amp;", "&")


def returns_of(market):
    """Price change over 1, 7 and 30 days, in percent."""
    d = crypto_daily(market) if market in CRYPTO else daily(read("tradfi", safe(market)))
    c = d.close.dropna()
    back = lambda n: 100 * (float(c.iloc[-1]) / float(c.iloc[-1 - n]) - 1) if len(c) > n and c.iloc[-1 - n] > 0 else None
    return {"1g": back(1), "7g": back(7 if market in CRYPTO else 5), "30g": back(30 if market in CRYPTO else 21)}


def class_history(rows):
    """The class heat over time: the plain average of its markets on each day."""
    frame = pd.DataFrame({r["market"]: r["history"] for r in rows if r.get("history")})
    if frame.empty:
        return {"dates": [], "values": []}
    mean = frame.sort_index().ffill(limit=4).mean(axis=1).dropna()
    return {"dates": list(mean.index), "values": [float(x) for x in mean.values]}


def capitulation_of(market):
    try:
        return CP.of(market)
    except Exception:
        return None


def markets_part():
    rows = Z.all_readings()
    out = []
    for r in rows:
        p = Z.market_position(r["market"])
        out.append({**{k: v for k, v in r.items() if k != "history"}, "label": label(r["market"]), "band": Z.band(r["heat"]) if r["heat"] is not None else None, "position": p, "returns": returns_of(r["market"]), "plan_key": PLAN_KEY.get(r["market"]), "byz": capitulation_of(r["market"])})
    summaries = {}
    for c in CLASS_ORDER:
        g = [r for r in rows if r["class"] == c and r["heat"] is not None]
        if g:
            s = Z.class_summary(g)
            ordered = sorted(g, key=lambda r: -r["heat"])
            summaries[c] = {**s, "name": {**Z.CLASS_IT, **WATCH_CLASS_IT}[c], "why": Z.why_text(s), "history": class_history(g), "hottest": {"label": label(ordered[0]["market"]), "heat": ordered[0]["heat"]}, "coldest": {"label": label(ordered[-1]["market"]), "heat": ordered[-1]["heat"]}}
    return out, summaries, Z.overview(summaries) if summaries else ""


def price_series(market):
    d, bars = (crypto_daily(market), 365) if market in CRYPTO else (read("tradfi", safe(market)), 252)
    if d is None:
        return None
    c = (d if market in CRYPTO else daily(d)).close.dropna().tail(bars)
    return {"dates": [t.strftime("%Y-%m-%d") for t in c.index], "close": [float(x) for x in c.values]}


def known_market(m):
    return m in CRYPTO or m in MARKETS or m in WATCH


def one_month(iv):
    """A year of implied volatility scaled to one month: the rough move the options price in."""
    return iv / math.sqrt(12)


def explain(name, level, cost, term, skew):
    """Plain sentences built from today's numbers."""
    out = []
    if level:
        out.append(f"Rispetto al suo passato, la volatilità attesa è {O.level(level['pct'])}: oggi è più alta del {level['pct']:.0f}% dei giorni passati.")
    if cost:
        side = {"care": "Chi compra opzioni paga più di quanto il mercato si sia mosso di recente: gli serve un movimento più grande di quello visto finora.",
                "economiche": "Chi compra opzioni paga meno di quanto il mercato si sia mosso di recente. Può guadagnare se quel ritmo continua, ma se il mercato si calma perde comunque valore col tempo.",
                "nella norma": "Il prezzo è vicino a quanto il mercato si è mosso di recente. Di solito l'attesa sta un po' sopra la realizzata."}[cost["label"]]
        move = f"{100 * one_month(cost['iv']):.1f}".replace(".", ",")
        out.append(f"Le opzioni prezzano circa ±{move}% in un mese. {side}")
    if term:
        out.append("La paura è concentrata sui prossimi giorni: spesso capita attorno a un evento o durante uno scossone." if term["inverted"] else "La paura a breve non supera quella a più lungo termine: è la situazione normale.")
    if skew is not None:
        pts = skew * 100
        out.append("Proteggersi dai ribassi costa più che scommettere sui rialzi." if pts > 1 else "Scommettere sui rialzi costa più che proteggersi dai ribassi: è insolito, e spesso capita quando si teme uno scatto verso l'alto." if pts < -1 else "Put e call costano circa uguale.")
    return out


def vol_history(block):
    """A year of implied volatility from the index, and realized from the underlying, both in percent. Empty if the units don't match."""
    out = {"dates": [], "implied": [], "realized": [], "same_units": False, "implied_name": None}
    if "index" not in block:
        return out
    s = O.index_series(*block["index"][:2])
    if s is None:
        return out
    s = s.tail(252)
    out.update(dates=[t.strftime("%Y-%m-%d") for t in s.index], implied=[float(x) for x in s.values], implied_name=block["index"][2])
    if block["index"][2] == "MOVE" or not block.get("underlying"):  # MOVE is in basis points, so it can't share an axis with realized volatility in percent
        return out
    group, name, year_days = block["underlying"]
    u = O.close_series(group, name)
    if u is not None:
        r = np.log(u.where(u > 0)).diff().rolling(O.RV_DAYS).std() * np.sqrt(year_days) * 100
        out.update(realized=[None if np.isnan(x) else float(x) for x in r.reindex(s.index, method="ffill").values], same_units=True)
    return out


def options_part():
    blocks = []
    for b in O.BLOCKS:
        try:
            chain = I.latest_options(b["chain"]) if b.get("chain") else None
        except Exception:
            chain = None
        level = O.level_line(b)
        cost = O.price_of_options(b, chain)
        term = None
        if b.get("short"):
            x, y = O.index_series("vol", b["short"]), O.index_series("vol", b["long"])
            if x is not None and y is not None:
                term = {"short": float(x.iloc[-1]), "long": float(y.iloc[-1]), "short_name": b["short"], "long_name": b["long"], "inverted": bool(x.iloc[-1] > y.iloc[-1])}
        elif chain and chain.get("iv_7d") and chain.get("iv_30d"):
            term = {"short": 100 * chain["iv_7d"], "long": 100 * chain["iv_30d"], "short_name": "7 giorni", "long_name": "30 giorni", "inverted": bool(chain["term_inverted"])}
        skew = chain.get("skew_25d") if chain else None
        blocks.append({"name": b["name"], "level": {**level, "date": level["date"].strftime("%Y-%m-%d"), "band": O.level(level["pct"])} if level else None, "cost": cost, "term": term,
                       "skew_pts": 100 * skew if skew is not None else None, "snapshot": chain.get("snapshot") if chain else None,
                       "text": explain(b["name"], level, cost, term, skew), "history": vol_history(b)})
    return blocks


def top_words(picked, pattern, n=5):
    """The words behind a count, so you can judge it: "rally" on bonds isn't euphoria."""
    seen = {}
    for x in picked:
        for w in {m.group(0).lower() for m in re.finditer(pattern, x["text"], re.I)}:
            seen[w] = seen.get(w, 0) + 1
    return [{"word": w, "n": c} for w, c in sorted(seen.items(), key=lambda kv: -kv[1])[:n]]


def tilt_of(m):
    n = m["fear"] + m["greed"]
    return "pochi segnali" if n < MIN_MOOD_SIGNALS else "prevale la paura" if m["fear"] / n > .65 else "prevale l'euforia" if m["fear"] / n < .35 else "equilibrio"


def sentiment_part(now):
    items, errors = T.load_items(now=now, hours=24 * 7)
    classes = []
    for family, name, pattern in SENTIMENT_GROUPS:
        rx = re.compile(pattern, re.I)
        week, in_week = Z.mood_of(items, rx, now, hours=24 * 7)
        m, picked = Z.mood_of(in_week, rx, now)  # the last day is a slice of the week: no second pass over every text
        seen, sample = {}, []
        for x in picked:  # balanced across sources, so one busy forum can't fill the list
            source = x["source"].split("_")[1] if x["source"].startswith("soc_") else x["source"]
            if seen.get(source, 0) < 2 and len(sample) < 6:
                seen[source] = seen.get(source, 0) + 1
                sample.append({"source": x["source"], "time": x["time"], "url": x["url"], "text": x["text"][:220]})
        classes.append({"family": family, "name": name, "full": name if family == name else f"{family}: {name}", "tilt": tilt_of(m), **m, "week": {**week, "tilt": tilt_of(week)}, "fear_words": top_words(picked, Z.FEAR), "greed_words": top_words(picked, Z.GREED), "texts_sample": sample})
    return {"classes": classes, "fear_greed": Z.fear_greed(), "attention": Z.attention(), "trends": part(trends_part, errors, "trends", []), "total": sum(x["time"] >= (now - timedelta(hours=24)).isoformat() for x in items), "total_week": len(items), "source_errors": sorted(errors)}


TOPIC_ALL = re.compile("|".join(T.TOPICS.values()), re.I)
TRENDS_JOBS = {"trends_google_us": "USA", "trends_google_it": "Italia"}


def parse_trending(body):
    """Queries from Google's public trending feed, with their rough traffic."""
    out, ns = [], "{https://trends.google.com/trending/rss}"
    for it in ET.fromstring(body).iter("item"):
        title = (it.findtext("title") or "").strip()
        if title:
            out.append({"query": title[:120], "traffic": (it.findtext(ns + "approx_traffic") or "").strip()})
    return out


def trends_part(root=None):
    """Which searches are rising now, and whether any is about markets. It's a snapshot of today: keyword history isn't open to automated reading."""
    out = []
    for job, geo in TRENDS_JOBS.items():
        files = snapshot_files(job, root)
        if not files:
            continue
        rows = parse_trending(gzip.open(files[-1]).read())
        out.append({"geo": geo, "at": snapshot_time(files[-1]).isoformat(), "total": len(rows), "market": [r for r in rows if TOPIC_ALL.search(r["query"])][:6], "top": rows[:5]})
    return out


def read_jsonl(path, limit):
    if not path.exists():
        return []
    rows = []
    for line in path.read_text().splitlines()[-limit:]:
        try:
            rows.append(json.loads(line))
        except ValueError:
            continue
    return rows[::-1]


def since_trigger(plan, price):
    """Where the price is now against the plan, so an old alert can't look fresher than it is."""
    if not plan or not price:
        return {}
    return {"price_now": price, "since_pct": 100 * (price / plan["price"] - 1), "broken": price <= plan["stop"], "target_hit": price >= plan["target_3r"]}


def alerts_part(prices):
    out = []
    for a in read_jsonl(alert_dir() / "log.jsonl", 200):
        plan = a.get("plan") if a["setup"] != "overheating" else None
        out.append({**since_trigger(plan, prices.get(a["market"])), "plan_key": PLAN_KEY.get(a["market"]), "raw_setup": a["setup"], "market": label(a["market"]), "class": CLASS_IT.get(a["class"], a["class"]), "setup": SETUP_IT.get(a["setup"], a["setup"]), "means": SETUP_MEANS.get(a["setup"]),
                    "trigger": a["trigger"], "z": a.get("z"), "score": a.get("score"), "max_score": a.get("max_score"), "met": [COND_IT.get(n, n) for n in a.get("met", [])],
                    "not_met": [COND_IT.get(n, n) for n in a.get("not_met", [])], "unknown": [COND_IT.get(n, n) for n in a.get("unknown", [])],
                    "plan": plan, "entry_after_bars": a.get("entry_after_bars"), "verdict": test_verdict(a["class"], a["setup"])})
    moves = [{**m, "label": MOVE_NAMES.get(m["name"], m["name"]), "plan_key": PLAN_KEY.get(m.get("market"))} for m in read_jsonl(alert_dir() / "moves.jsonl", 100)]
    resets = [{**r, "label": label(r["market"]), "frame": K.FRAME_IT[r["tf"]], "plan_key": PLAN_KEY.get(r["market"])} for r in read_jsonl(alert_dir() / "resets.jsonl", 100)]
    return {"setups": out, "moves": moves, "resets": resets}


def lab_text(r):
    """The whole picture of one market's options, in plain sentences."""
    out = []
    n = r.get("near")
    if n and n.get("forecast"):
        out.append(f"Il mercato delle opzioni si aspetta una volatilità del {100 * n['atm']:.0f}% annuo, pari a circa ±{str(round(n['move_pct'], 1)).replace('.', ',')}% entro {n['days']:.0f} giorni. Il nostro modello prevede il {100 * n['forecast']:.0f}%.")
        out.append({"care": "Le opzioni costano più di quanto il modello giustifichi: chi le compra paga un premio, chi le vende lo incassa ma si prende il rischio.",
                    "economiche": "Le opzioni costano meno di quanto il modello giustifichi: per chi compra è il momento relativamente più favorevole, ma il modello può sbagliare.",
                    "nella norma": "Il prezzo è in linea con il movimento previsto: nel complesso né care né economiche."}.get(r.get("label"), ""))
    g = r.get("gex")
    if g:
        if g["regime"] == "positiva":
            out.append("Gamma positiva: se l'ipotesi sui dealer è giusta, le loro coperture tendono a frenare i movimenti del prezzo.")
        else:
            out.append("Gamma negativa: se l'ipotesi sui dealer è giusta, le loro coperture tendono ad amplificare i movimenti del prezzo.")
    return [x for x in out if x]


def lab_summary(r):
    """What the overview needs: the heavy parts stay for when a market is opened."""
    if r.get("error"):
        return r
    g = r.get("gex") or {}
    return {**{k: r.get(k) for k in ("key", "name", "ticker", "group", "spot", "snapshot", "source", "near", "ratio", "label", "realized", "n_cheap", "n_dear", "n_tradable", "note")},
            "cheap": r["cheap"][:6], "dear": r["dear"][:6], "gex": {k: g.get(k) for k in ("total", "regime", "flip", "call_wall", "put_wall", "max_pain", "put_call_oi")}, "text": lab_text(r)}


def lab_part():
    return [lab_summary(r) for r in L.all_markets()]


def lab_market(key, fresh=False):
    m = L.BY_KEY[key]
    r = L.fetch_live(m) if fresh else L.from_saved(m)
    return {**r, "text": lab_text(r)} if r else None


def sentiment_market(market):
    view = SM.market_view(market)
    return {**view, "label": label(market), "plan_key": PLAN_KEY.get(market)} if view else None


def flows_market(market):
    view = FL.level_now(market)
    return {"market": market, "label": label(market), "pos": view} if view else None


def flows_part():
    cls = {m: ("crypto" if m in CRYPTO else MARKETS[m][0]) for m in K.all_markets()}
    return [{**r, "label": label(r["market"]), "class": cls[r["market"]]} for r in FL.positioning()]


def technical_part():
    out = []
    for m in K.app_markets():
        try:
            out.append({**K.summary(m), "label": label(m), "plan_key": PLAN_KEY.get(m)})
        except Exception:  # noqa: BLE001 - a watched market not downloaded yet
            if m not in WATCH:
                raise
    return out


def technical_market(market):
    return {"label": label(market), "plan_key": PLAN_KEY.get(market), "frames": K.analyze(market)}


SETUP_RULE = {"panic": "il prezzo cade di almeno {z} deviazioni standard in una barra, rispetto alle ultime {w} barre", "squeeze": "il prezzo sale di almeno {z} deviazioni standard in una barra, rispetto alle ultime {w} barre",
              "overheating": "il prezzo è esteso verso l'alto di almeno {z} deviazioni standard rispetto alla sua media lunga"}
CLASS_MARKETS = {"crypto": "BTC, ETH, SOL, BNB, XRP, DOGE, ADA, AVAX, LINK", "equities": "S&P 500, Nasdaq, Russell", "bonds": "Treasury USA a 2, 5, 10 e 30 anni",
                 "commodities": "petrolio, gas, oro, argento, rame, mais, grano, soia", "fx": "EUR, JPY, GBP, AUD, CHF, CAD contro il dollaro"}


def test_reading(v, setup):
    """What one result means, in words, built from its own numbers."""
    it = lambda x: f"{x:+.2f}".replace(".", ",")
    pct = it(100 * v["mean"])
    if v["outcome"] == "supportata":
        out = [f"Dopo questo setup il mercato ha fatto in media {pct}% rispetto a ingressi casuali, e il risultato supera la soglia della sua famiglia di test."]
        out.append("Regge anche alla soglia più severa, quella che tiene conto di tutti i 15 test." if v.get("passes_global") else "Non regge però alla soglia più severa, quella che tiene conto di tutti i 15 test: può essere un falso positivo.")
    elif v["outcome"] == "non supportata":
        out = [f"La differenza media è {pct}% rispetto a ingressi casuali, e non basta per dire che il setup abbia un vantaggio. Con questi episodi un vantaggio di media grandezza si sarebbe visto {100 * v['power_d30']:.0f} volte su 100."]
    else:
        out = [f"La differenza media è {pct}%, ma gli episodi sono troppo pochi: un vantaggio di media grandezza si sarebbe visto solo {100 * v['power_d30']:.0f} volte su 100. Non si può concludere né che funzioni né che non funzioni."]
    lo, hi = 100 * v["ci90"][0], 100 * v["ci90"][1]
    out.append(f"Il vero effetto, con il 90% di confidenza, sta tra {it(lo)}% e {it(hi)}%." + (" L'intervallo comprende lo zero." if lo < 0 < hi else ""))
    link = v.get("score_link") or {}
    if link.get("spearman") is not None:
        out.append("Più conferme non hanno significato risultati migliori." if link.get("p", 1) >= .05 or link["spearman"] <= 0 else "Più conferme si sono accompagnate a risultati migliori.")
    return out


def tests_part():
    p = BASE / "config" / "validation_v1.json"
    if not p.exists():
        return None
    t = json.loads(p.read_text())
    config = json.loads((BASE / "config" / "setups_v1.json").read_text())
    rows = []
    for k, v in t["tests"].items():
        if "/" not in k or k.split("/")[1] not in SETUP_IT:
            continue
        c, setup = k.split("/")
        cc = config["classes"][c]
        z = cc[setup].get("z_long", abs(cc[setup].get("z", 0)))
        horizons = {int(n): {"mean": x["mean"], "p": x["p"]} for n, x in (v.get("other_horizons") or {}).items()}
        horizons[int(v["horizon_bars"])] = {"mean": v["mean"], "p": v["p"]}
        unit = "barre da 4 ore" if cc["bar"] == "4h" else "sedute"
        exit_part = v.get("exit_target_3R_descriptive") or {}
        rows.append({"class": c, "class_name": CLASS_IT.get(c, c), "setup": setup, "setup_name": SETUP_IT[setup], "means": SETUP_MEANS[setup], "markets": CLASS_MARKETS.get(c), "rule": SETUP_RULE[setup].format(z=z, w=cc["z_window"]), "conditions": [COND_IT.get(n, n) for n in config["scored"].get(c, {}).get(setup, [])],
                     "calibration_end": cc["calibration_end"], **{f: v.get(f) for f in ("mean", "p", "boot_p", "clusters", "events", "outcome", "passes_global", "ci90", "d", "power_d30", "share_up", "mean_net", "mean_net_stress_slippage", "skipped")},
                     "horizon_bars": v["horizon_bars"], "unit": unit, "unit_one": "barra da 4 ore" if cc["bar"] == "4h" else "seduta", "horizons": [{"bars": n, **horizons[n]} for n in sorted(horizons)], "score_link": v.get("score_link"), "reading": test_reading(v, setup),
                     "exit": {f: exit_part.get(f) for f in ("rule_R", "hold_R", "worst10_rule", "worst10_hold")} if exit_part else None})
    return rows


STUDIES = (  # every historical test, in the order they were run. Each was pre-registered and run once
    ("v3", "Le letture dell'app", "6 novembre 2026", "Ognuna delle 15 letture che l'app mostra, sulla storia 2008–2026: dopo la lettura, il prezzo ha fatto meglio di un giorno qualsiasi?", "docs/PREREGISTRAZIONE_v3.md", "docs/V3_STORICO.md"),
    ("v4", "Il momentum su mercati nuovi", "6 novembre 2026", "Dopo «scende forte» e «sale forte» (ex MOM↓ e MOM↑, e prima BYZ e SZT) il prezzo continua nella stessa direzione anche su 50 mercati mai usati?", "docs/PREREGISTRAZIONE_v4.md", "docs/V4_STORICO.md"),
    ("v5", "BYZ e SZT agli estremi e sul mensile", "6 novembre 2026", "Letti come il loro nome, agli estremi (±70) e sul mensile, su 99 azioni USA mai usate: dopo BYZ si sale, dopo SZT si scende?", "docs/PREREGISTRAZIONE_v5.md", "docs/V5_STORICO.md"),
    ("v6", "Liquidità e proiezioni della Fed", "24 novembre 2026", "Liquidità della Fed e stablecoin in forte aumento, dollaro in forte rialzo, impatto alto su un mercato, Fed più dura nelle proiezioni: dopo, i prezzi fanno meglio (o peggio) di un giorno qualsiasi?", "docs/PREREGISTRAZIONE_v6.md", "docs/V6_STORICO.md"),
)
WHERE = {"O": "Opzioni", "Z": "Oggi", "R": "Analisi tecnica", "T": "Oggi", "S": "Sentiment", "F": "Chi compra", "M": "Alert", "L": "Analisi tecnica", "N": "Oggi", "E": "Oggi"}


def study_row(rid, h, r):
    horizon = h.get("horizon_bars")
    return {"id": rid, "reading": h.get("reading"), "rule": h.get("rule"), "trade": h.get("trade"), "horizon": f"{horizon} barre" if horizon else h.get("horizon"),
            "where": WHERE.get(rid[0]), "mean": r.get("mean"), "mean_net": r.get("mean_net"), "p": r.get("p"), "clusters": r.get("clusters"), "power": r.get("power", r.get("power_d30")),
            "outcome": r.get("outcome"), "holm": r.get("holm_threshold")}


def copy_view():
    from .copia import view
    return view()


FAMILIES = [
    {"name": "Le letture dell'app e gli alert", "ids": ["B3", "v2", "v3", "v5", "v6", "v7", "v8"],
     "line": "Quasi nulla regge: le letture descrivono il mercato ma non dicono cosa farà. Regge solo O2, le opzioni «economiche», ma il netto resta negativo."},
    {"name": "Momentum", "ids": ["v4"], "line": "Il vantaggio c'è ma è piccolo: tolti i costi lo short perde e il long è in pari."},
    {"name": "Crolli cripto", "ids": ["v12", "v13"], "line": "Dopo un crollo oltre 3σ su ETH e SOL lo short a 5 giorni ha reso +6% netto (41 eventi). Il bot sulle opzioni non cambia dopo un crollo."},
    {"name": "Strategie famose e studi", "ids": ["v10", "v11", "v17", "v18"], "line": "Video YouTube, deputati USA, premi e anomalie accademiche: nessuna regge dopo essere diventata nota."},
    {"name": "Funding", "ids": ["v14", "v15", "v16", "v20"], "line": "Incassare il funding regge (BTC/ETH +9,8% l'anno dal 2019, azioni Hyperliquid +9,9%), ma su BTC/ETH il premio è sceso sotto i T-bill. Filtri e differenze tra exchange no."},
    {"name": "Trader e azioni di Hyperliquid", "ids": ["v9", "v21"], "line": "La classifica dei trader ha memoria su 19 giorni: la copia è in prova sulla carta. Il fine settimana delle azioni no."},
    {"name": "Monete nuove", "ids": ["v19", "v22", "v23", "v24"], "line": "Lo short regge su tre exchange contando ingresso e uscita, ma con le liquidazioni vere scende a +1–3%; lo stop a +50% (circa +5%) è in prova."},
]


def studies_part():
    """Every study with its hypotheses and results, read from the frozen files so the page can't drift from them."""
    out = []
    v2 = BASE / "config" / "validation_v2_storico.json"
    if v2.exists():
        r = json.loads(v2.read_text())
        out.append({"id": "v2", "title": "Il trend lungo", "date": "6 novembre 2026", "question": "Comprare dopo l'incrocio al rialzo della media a 200 sedute e tenere 20 sedute, su cambi e materie prime dal 2008, rende più di un giorno qualsiasi?",
                    "prereg": "docs/PREREGISTRAZIONE_v2.md", "report": "docs/V2_STORICO.md",
                    "rows": [study_row("P", {"reading": "incrocio al rialzo della SMA 200", "rule": "chiusura sopra la media a 200 sedute dopo una chiusura sotto", "trade": "long", "horizon_bars": 20}, r["primary"])]})
    for vid, title, date, question, prereg, report in STUDIES:
        cfg, res = BASE / "config" / f"setups_{vid}.json", BASE / "config" / f"validation_{vid}_storico.json"
        if not (cfg.exists() and res.exists()):
            continue
        hyp, results = json.loads(cfg.read_text())["hypotheses"], json.loads(res.read_text())["results"]
        out.append({"id": vid, "title": title, "date": date, "question": question, "prereg": prereg, "report": report,
                    "rows": [study_row(k, h, results.get(k, {})) if vid != "v6" else {**study_row(k, h, results.get(k, {})), "id": f"{k} (v6)", "where": "Oggi"}
                             for k, h in hyp.items()]})
    v8 = BASE / "config" / "validation_v8_storico.json"
    if v8.exists():
        from .v8 import forward_dir
        res = json.loads(v8.read_text())["results"]
        cfg8 = json.loads((BASE / "config" / "setups_v8.json").read_text())
        st = forward_dir() / "stato.json"
        fwd = json.loads(st.read_text())["state"] if st.exists() else {}
        rows = [{**study_row(k, cfg8["historical"]["hypotheses"][k], x), "id": f"{k} (v8)", "where": "Oggi"} for k, x in res.items()]
        for k, h in cfg8["forward"]["hypotheses"].items():
            s8 = fwd.get(k, {})
            nx = s8.get("next_look_clusters")
            r = s8.get("result") or {"outcome": f"in raccolta: {s8.get('clusters') or 0} cluster" + (f", prossimo sguardo a {nx}" if nx else "")}
            rows.append({**study_row(k, h, r), "id": f"{k} (v8, futuro)", "where": "Oggi"})
        out.append({"id": "v8", "title": "Paura ed euforia cripto, e prova sui dati futuri", "date": "24 novembre 2026",
                    "question": "Dopo la paura estrema le cripto si muovono di più? Dopo l'euforia estrema rendono meno? E le letture andate vicino in v6 e v7 reggono sui dati che arrivano da ora?",
                    "prereg": "docs/PREREGISTRAZIONE_v8.md", "report": "docs/V8_STORICO.md", "rows": rows})
    v9 = BASE / "config" / "validation_v9_storico.json"
    if v9.exists():
        from .copia import root as copy_dir
        res = json.loads(v9.read_text())["results"]
        cfg9 = json.loads((BASE / "config" / "setups_v9.json").read_text())
        st = copy_dir() / "stato.json"
        fwd = json.loads(st.read_text()) if st.exists() else {}
        rows = []
        for k, x in res.items():
            h = cfg9["historical"]["hypotheses"][k]
            gap = x["median"] - x["median_rest"] if "median" in x else None
            rows.append({**study_row(k, {"reading": h["reading"], "rule": h.get("group", h["test"]), "trade": "copia", "horizon": "19 giorni"},
                                     {**x, "mean": gap, "clusters": x["n"]}), "id": f"{k} (v9)", "where": "Chi compra"})
        F = cfg9["forward"]
        for k, h in F["hypotheses"].items():
            s9 = (fwd.get("hypotheses") or {}).get(k, {})
            nx = fwd.get("next_look") or {}
            when = f"prossimo sguardo a {nx['days']} giorni" if "days" in nx else f"giudizio il {F['judge_on']}"
            r = s9.get("result") or {"outcome": f"in raccolta: {fwd.get('days', 0)} giorni, {when}"}
            rows.append({**study_row(k, {"reading": h["reading"], "rule": h["test"], "trade": "copia sulla carta", "horizon": "giornaliero"}, r),
                         "id": f"{k} (v9, futuro)", "where": "Chi compra"})
        out.append({"id": "v9", "title": "Copiare i trader di Hyperliquid", "date": "25 novembre 2026",
                    "question": "Chi vinceva sulla classifica del 6 novembre ha continuato a vincere fino al 25? E copiare i 20 migliori sulla carta, ogni 5 minuti e con i costi, rende più che copiarne 20 a caso?",
                    "prereg": "docs/PREREGISTRAZIONE_v9.md", "report": "docs/V9_STORICO.md", "rows": rows})
    v10 = BASE / "config" / "validation_v10_storico.json"
    if v10.exists():
        res = json.loads(v10.read_text())["results"]
        cfg10 = json.loads((BASE / "config" / "setups_v10.json").read_text())
        rows = []
        for k, h in cfg10["strategies"].items():
            x = res.get(k, {})
            m = (x.get("mean_gross_r"), x.get("mean_net_r")) if k != "S3" else (x.get("mean_net_ret"), x.get("mean_excess"))
            rows.append({**study_row(k, {"reading": h["name"], "rule": h["name"], "trade": "long e short" if k != "S3" else "long", "horizon": h["tf"]},
                                     {**x, "mean": m[0], "mean_net": m[1], "clusters": x.get("trades")}), "id": f"{k} (v10)", "where": "YouTube",
                         "units": None if k == "S3" else "R"})
        out.append({"id": "v10", "title": "Le strategie dei video YouTube più visti", "date": "5 dicembre 2026",
                    "question": "Le strategie insegnate nei 15 video di trading più visti guadagnano, al netto dei costi, su cripto, oro ed EUR/USD dal 2021 (e Rayner Teo su SPY dal 1996)?",
                    "prereg": "docs/PREREGISTRAZIONE_v10.md", "report": "docs/V10_STORICO.md", "rows": rows})
    v11 = BASE / "config" / "validation_v11_storico.json"
    if v11.exists():
        res = json.loads(v11.read_text())["results"]
        cfg11 = json.loads((BASE / "config" / "setups_v11.json").read_text())
        rule_it = {"H1": "ogni acquisto di azioni o di call", "H2": "i 10 deputati con il risultato migliore l'anno prima, almeno 5 acquisti",
                   "H3": "Speaker, capigruppo, whip e presidenti di conferenza, mentre sono in carica"}
        rows = [{**study_row(k, {"reading": g["name"], "rule": rule_it.get(k, g["rule"]), "trade": "long, copiando dal giorno di pubblicazione", "horizon": "126 giorni"},
                             {**res.get(k, {}), "mean_net": res.get(k, {}).get("mean"), "mean": res.get(k, {}).get("mean_63"), "clusters": res.get(k, {}).get("events")}),
                 "id": f"{k} (v11)", "where": "Chi compra"} for k, g in cfg11["groups"].items()]
        out.append({"id": "v11", "title": "Copiare gli acquisti dei deputati USA", "date": "5 dicembre 2026",
                    "question": "Comprare le azioni che i deputati dichiarano di aver comprato, dal giorno in cui il rapporto è pubblico, rende più di SPY in 6 mesi? E copiando solo i migliori dell'anno prima, o i leader?",
                    "prereg": "docs/PREREGISTRAZIONE_v11.md", "report": "docs/V11_STORICO.md", "rows": rows})
    v12 = BASE / "config" / "validation_v12_storico.json"
    if v12.exists():
        r12 = json.loads(v12.read_text())
        P = r12["results"]["P"]
        rows = [{**study_row("P", {"reading": "crollo giornaliero oltre 3σ", "rule": "giorno sotto −3 volte la σ dei 30 giorni prima, ETH e SOL", "trade": "short", "horizon": "5 giorni"},
                             {**P, "mean_net": P["mean"], "clusters": P["n"]}), "id": "P (v12)", "where": "Oggi"}]
        out.append({"id": "v12", "title": "Dopo un crollo cripto oltre 3σ", "date": "9 dicembre 2026",
                    "question": "Dopo un giorno in cui una cripto scende più di 3 volte la sua volatilità normale, il prezzo continua a scendere nei 5 giorni dopo? Nata su BTC, provata su ETH e SOL.",
                    "prereg": "docs/PREREGISTRAZIONE_v12.md", "report": "docs/V12_STORICO.md", "rows": rows})
    v24 = BASE / "config" / "validation_v24_storico.json"
    if v24.exists():
        r = json.loads(v24.read_text())
        rule = {"H1": "short sulla moneta nuova e long su BTC, 30 giorni, liquidata a +90%", "H2": "chiudere lo short se la moneta sale del 25%",
                "H3": "chiudere lo short se la moneta sale del 50%", "H4": "entrare al quinto giorno invece che al secondo"}
        rows = [{**study_row(k, {"reading": f"{r[k]['name']}, {name}", "rule": rule[k], "trade": "short coperto", "horizon": "30 giorni"},
                             {"mean": r[ex][k]["mean_month"], "mean_net": r[ex][k]["mean_month"], "p": r[ex][k]["p"], "clusters": r[ex][k]["months"], "outcome": r[k]["outcome"]}),
                 "id": f"{k} {name} (v24)", "where": "Chi compra"} for k in ("H1", "H2", "H3", "H4") for ex, name in (("bybit", "Bybit"), ("binance", "Binance"))]
        F = {"outcome": "in raccolta dal 10 dicembre 2026, sguardi il 10 luglio 2027 e il 10 gennaio 2028"}
        for look in ("final", "first"):
            f = BASE / "config" / f"validation_v24_futuro_{look}.json"
            if f.exists():
                F = json.loads(f.read_text())
                break
        rows.append({**study_row("H", {"reading": "stop a +50% sulle monete quotate su Binance e Bybit dal 10 dicembre 2026, dati futuri", "rule": "short con stop a +50% e liquidazione vera, solo sulla carta", "trade": "short coperto sulla carta", "horizon": "30 giorni"},
                                 {"mean": F.get("mean_event"), "mean_net": F.get("mean_week"), "p": F.get("p"), "clusters": F.get("weeks"), "outcome": F["outcome"]}),
                     "id": "H (v24, futuro)", "where": "Chi compra"})
        out.append({"id": "v24", "title": "Le code dello short sulle monete nuove", "date": "9 dicembre 2026",
                    "question": "Seguendo i prezzi giorno per giorno, uno short a leva 1 sulle monete nuove guadagna ancora quando le salite forti lo liquidano? E uno stop o un ingresso più tardi lo migliorano? Regge solo se regge su Bybit e su Binance.",
                    "prereg": "docs/PREREGISTRAZIONE_v24.md", "report": "docs/V24_STORICO.md", "rows": rows})
    v23 = BASE / "config" / "validation_v23_storico.json"
    if v23.exists():
        r = json.loads(v23.read_text())
        rows = [{**study_row(k, {"reading": r[k]["name"], "rule": "short sulla moneta nuova e long su BTC, 30 giorni", "trade": "short coperto", "horizon": "30 giorni"},
                             {"mean": r[k]["mean_event"], "mean_net": r[k]["mean_month"], "p": r[k]["p"], "clusters": r[k]["months"], "outcome": r[k]["outcome"]}), "id": f"{k} (v23)", "where": "Chi compra"} for k in ("H1", "H2")]
        rows += [{**study_row(k, {"reading": r[k]["name"], "rule": "un gruppo di monete nuove contro le altre", "trade": "short coperto", "horizon": "30 giorni"},
                              {"mean": r[k]["diff"], "mean_net": r[k]["diff"], "p": r[k]["p"], "clusters": r[k]["n_a"] + r[k]["n_b"], "outcome": r[k]["outcome"]}), "id": f"{k} (v23)", "where": "Chi compra"} for k in ("H3", "H4", "H5")]
        F = {"outcome": "in raccolta dal 10 dicembre 2026, sguardi il 10 luglio 2027 e il 10 gennaio 2028"}
        for look in ("final", "first"):
            f = BASE / "config" / f"validation_v23_futuro_{look}.json"
            if f.exists():
                F = json.loads(f.read_text())
                break
        rows.append({**study_row("H", {"reading": "monete quotate su Bybit dal 10 dicembre 2026, dati futuri", "rule": "la stessa regola, solo sulla carta", "trade": "short coperto sulla carta", "horizon": "30 giorni"},
                                 {"mean": F.get("mean_event"), "mean_net": F.get("mean_week"), "p": F.get("p"), "clusters": F.get("weeks"), "outcome": F["outcome"]}),
                     "id": "H (v23, futuro)", "where": "Chi compra"})
        out.append({"id": "v23", "title": "Le monete appena quotate su Bybit", "date": "9 dicembre 2026",
                    "question": "Lo short sulle monete nuove regge su Bybit, anche su quelle che Binance non ha quotato? E scendono di più quelle salite di più all'inizio, con il funding alto o dei programmi Binance?",
                    "prereg": "docs/PREREGISTRAZIONE_v23.md", "report": "docs/V23_STORICO.md", "rows": rows})
    v22 = BASE / "config" / "validation_v22_storico.json"
    if v22.exists():
        r = json.loads(v22.read_text())
        meta = {"H1": "quotazioni 2021-2026", "H2": "quotazioni 2024-2026"}
        rows = [{**study_row(k, {"reading": f"perpetuo appena quotato su Binance, {meta[k]}", "rule": "due giorni dopo la quotazione short sulla moneta e long su BTC, 30 giorni", "trade": "short coperto", "horizon": "30 giorni"},
                             {"mean": r[k]["mean_event"], "mean_net": r[k]["mean_month"], "p": r[k]["p"], "clusters": r[k]["months"], "outcome": r[k]["outcome"]}), "id": f"{k} (v22)", "where": "Chi compra"} for k in ("H1", "H2")]
        F = {"outcome": "in raccolta dal 10 dicembre 2026, sguardi il 10 luglio 2027 e il 10 gennaio 2028"}
        for look in ("final", "first"):
            f = BASE / "config" / f"validation_v22_futuro_{look}.json"
            if f.exists():
                F = json.loads(f.read_text())
                break
        rows.append({**study_row("H", {"reading": "monete quotate su Binance dal 10 dicembre 2026, dati futuri", "rule": "la stessa regola, solo sulla carta", "trade": "short coperto sulla carta", "horizon": "30 giorni"},
                                 {"mean": F.get("mean_event"), "mean_net": F.get("mean_week"), "p": F.get("p"), "clusters": F.get("weeks"), "outcome": F["outcome"]}),
                     "id": "H (v22, futuro)", "where": "Chi compra"})
        out.append({"id": "v22", "title": "Short sulle monete appena quotate su Binance", "date": "9 dicembre 2026",
                    "question": "La regola di v19 (short sulla moneta nuova e long su BTC per 30 giorni) funziona anche sui futures di Binance, dove si quotano molte più monete?",
                    "prereg": "docs/PREREGISTRAZIONE_v22.md", "report": "docs/V22_STORICO.md", "rows": rows})
    v21 = BASE / "config" / "validation_v21_storico.json"
    if v21.exists():
        r = json.loads(v21.read_text())
        rows = [{**study_row("P", {"reading": "mossa del perpetuo di un'azione nel fine settimana, almeno 2%", "rule": "dall'apertura alla chiusura del lunedì, nella direzione del fine settimana", "trade": "long o short", "horizon": "1 giorno"},
                             {"mean": r["mean_event"], "mean_net": r["mean_weekend"], "p": r["p"], "clusters": r["weekends"], "outcome": r["outcome"]}), "id": "P (v21)", "where": "Chi compra"}]
        out.append({"id": "v21", "title": "Il fine settimana delle azioni su Hyperliquid", "date": "9 dicembre 2026",
                    "question": "Quando il perpetuo di un'azione si muove nel fine settimana, il lunedì dopo l'apertura il titolo continua o torna indietro?",
                    "prereg": "docs/PREREGISTRAZIONE_v21.md", "report": "docs/V21_STORICO.md", "rows": rows})
    v20 = BASE / "config" / "validation_v20_storico.json"
    if v20.exists():
        r = json.loads(v20.read_text())
        rows = [{**study_row("P", {"reading": "funding di Hyperliquid contro Binance, 7 giorni", "rule": "differenza oltre il 10% l'anno: short dove paga di più, long dove paga di meno", "trade": "carry, neutrale", "horizon": "giornaliero"},
                             {"mean": r["mean_month"], "mean_net": r["year"], "p": r["p"], "clusters": r["months"], "outcome": r["outcome"]}), "id": "P (v20)", "where": "Chi compra"}]
        out.append({"id": "v20", "title": "Il funding tra Hyperliquid e Binance", "date": "9 dicembre 2026",
                    "question": "Quando la stessa moneta paga un funding diverso su Hyperliquid e su Binance, prendere la differenza rende più dei T-bill, al netto dei costi?",
                    "prereg": "docs/PREREGISTRAZIONE_v20.md", "report": "docs/V20_STORICO.md", "rows": rows})
    v19 = BASE / "config" / "validation_v19_storico.json"
    if v19.exists():
        r = json.loads(v19.read_text())
        rows = [{**study_row("P", {"reading": "perpetuo appena quotato su Hyperliquid", "rule": "due giorni dopo la quotazione short sulla moneta e long su BTC, 30 giorni", "trade": "short coperto", "horizon": "30 giorni"},
                             {"mean": r["mean_event"], "mean_net": r["mean_month"], "p": r["p"], "clusters": r["months"], "outcome": r["outcome"]}), "id": "P (v19)", "where": "Chi compra"}]
        fut19 = BASE / "config" / "validation_v19_futuro.json"
        F = json.loads(fut19.read_text()) if fut19.exists() else {"outcome": "in raccolta dal 10 dicembre 2026, giudizio dal 10 giugno 2027 con almeno 12 mesi di quotazioni"}
        rows.append({**study_row("H", {"reading": "monete quotate dal 10 dicembre 2026, dati futuri", "rule": "la stessa regola, solo sulla carta", "trade": "short coperto sulla carta", "horizon": "30 giorni"},
                                 {"mean": F.get("mean_event"), "mean_net": F.get("mean_month"), "p": F.get("p"), "clusters": F.get("months"), "outcome": F["outcome"]}),
                     "id": "H (v19, futuro)", "where": "Chi compra"})
        out.append({"id": "v19", "title": "Short sulle monete appena quotate", "date": "9 dicembre 2026",
                    "question": "Le monete appena quotate su Hyperliquid scendono nel primo mese rispetto a BTC, abbastanza da pagare funding e costi?",
                    "prereg": "docs/PREREGISTRAZIONE_v19.md", "report": "docs/V19_STORICO.md", "rows": rows})
    v18 = BASE / "config" / "validation_v18_storico.json"
    if v18.exists():
        r18 = json.loads(v18.read_text())
        A, B = r18["H1"], r18["H2"]
        rows = [{**study_row("H1", {"reading": "momentum di trend su 16 ETF", "rule": "long se l'ultimo anno batte i T-bill, short se no, 10% di volatilità per asset", "trade": "long-short", "horizon": "mensile"},
                             {"mean": A["mean"], "mean_net": A["year"], "p": A["p"], "clusters": A["months"], "outcome": A["outcome"]}), "id": "H1 (v18)", "where": "Chi compra"},
                {**study_row("H2", {"reading": "fine mese sull'S&P 500", "rule": "ultimo giorno del mese e primi tre del mese dopo, contro gli altri giorni", "trade": "long", "horizon": "1 giorno"},
                             {"mean": B["diff"], "mean_net": B["diff"], "p": B["p"], "clusters": B["days_window"], "outcome": B["outcome"]}), "id": "H2 (v18)", "where": "Chi compra"}]
        out.append({"id": "v18", "title": "Due anomalie accademiche, dopo gli studi", "date": "9 dicembre 2026",
                    "question": "Il momentum di trend tra classi di asset e l'effetto di fine mese sull'S&P 500 pagano ancora negli anni dopo gli studi che li hanno scoperti?",
                    "prereg": "docs/PREREGISTRAZIONE_v18.md", "report": "docs/V18_STORICO.md", "rows": rows})
    v17 = BASE / "config" / "validation_v17_storico.json"
    if v17.exists():
        r17 = json.loads(v17.read_text())
        meta = {"H1": ("carry delle valute G10", "long le 3 valute col tasso più alto, short le 3 col più basso", "long-short", "mensile", "months", "year", "mean"),
                "H2": ("vendere put sull'S&P 500 (indice Cboe PUT)", "alpha contro SPY", "short put", "mensile", "months", "alpha_year", "alpha_month"),
                "H3": ("base dei future trimestrali BTC ed ETH (Deribit)", "spot comprato, future venduto fino alla scadenza", "carry, neutrale", "trimestrale", "quarters", "year", "mean_quarter")}
        rows = [{**study_row(k, {"reading": m[0], "rule": m[1], "trade": m[2], "horizon": m[3]},
                             {"mean": r17[k][m[6]], "mean_net": r17[k][m[5]], "p": r17[k]["p"], "clusters": r17[k][m[4]], "outcome": r17[k]["outcome"]}),
                 "id": f"{k} (v17)", "where": "Chi compra"} for k, m in meta.items()]
        out.append({"id": "v17", "title": "Tre premi al rischio conosciuti", "date": "9 dicembre 2026",
                    "question": "Il carry delle valute, la vendita di put sull'S&P 500 e la base dei future cripto pagano ancora, sui periodi dopo gli studi che li hanno resi famosi?",
                    "prereg": "docs/PREREGISTRAZIONE_v17.md", "report": "docs/V17_STORICO.md", "rows": rows})
    v16 = BASE / "config" / "validation_v16_storico.json"
    if v16.exists():
        r16 = json.loads(v16.read_text())
        meta = {"H1": ("short xyz:SP500 e long SPY", "S&P 500"), "H2": ("short sui perpetui xyz e long sul titolo, paniere a peso uguale", "tutte le azioni ed ETF USA")}
        rows = [{**study_row(k, {"reading": f"funding contro T-bill, {meta[k][1]}", "rule": meta[k][0], "trade": "carry, neutrale", "horizon": "settimanale"},
                             {"mean": r16[k]["mean_week"], "mean_net": r16[k]["year"], "p": r16[k]["p"], "clusters": r16[k]["weeks"], "outcome": r16[k]["outcome"]}),
                 "id": f"{k} (v16)", "where": "Chi compra"} for k in ("H1", "H2") if k in r16]
        fut16 = BASE / "config" / "validation_v16_futuro.json"
        F = json.loads(fut16.read_text())["H"] if fut16.exists() else {"outcome": "in raccolta dal 10 dicembre 2026, giudizio il 10 giugno 2027"}
        rows.append({**study_row("H", {"reading": "funding contro T-bill, azioni ed ETF USA, dati futuri", "rule": meta["H2"][0], "trade": "carry sulla carta", "horizon": "settimanale"},
                                 {"mean": F.get("mean_week"), "mean_net": F.get("year"), "p": F.get("p"), "clusters": F.get("weeks"), "outcome": F["outcome"]}),
                     "id": "H (v16, futuro)", "where": "Chi compra"})
        out.append({"id": "v16", "title": "Il funding sui perpetui di azioni di Hyperliquid", "date": "9 dicembre 2026",
                    "question": "Short sui perpetui di azioni del mercato xyz di Hyperliquid e long sullo stesso titolo vero da un broker: il funding incassato rende più dei T-bill?",
                    "prereg": "docs/PREREGISTRAZIONE_v16.md", "report": "docs/V16_STORICO.md", "rows": rows})
    v15 = BASE / "config" / "validation_v15_storico.json"
    if v15.exists():
        A = json.loads(v15.read_text())["H1"]
        fut = BASE / "config" / "validation_v15_futuro.json"
        B = json.loads(fut.read_text())["H2"] if fut.exists() else {"outcome": "in raccolta dal 10 dicembre 2026, giudizio il 10 giugno 2027"}
        rule = "carry BTC + ETH aperto solo se il funding dei 7 giorni prima supera il T-bill"
        rows = [{**study_row("H1", {"reading": "filtro contro carry sempre aperto, Binance", "rule": rule, "trade": "carry, neutrale", "horizon": "mensile"},
                             {"mean": A["mean"], "mean_net": A["filtered_year"], "p": A["p"], "clusters": A["months"], "outcome": A["outcome"]}), "id": "H1 (v15)", "where": "Chi compra"},
                {**study_row("H2", {"reading": "carry filtrato contro T-bill, Hyperliquid", "rule": rule, "trade": "carry sulla carta", "horizon": "settimanale"},
                             {"mean": B.get("mean"), "mean_net": B.get("filtered_year"), "p": B.get("p"), "clusters": B.get("weeks"), "outcome": B["outcome"]}), "id": "H2 (v15, futuro)", "where": "Chi compra"}]
        out.append({"id": "v15", "title": "Il carry sul funding, aperto solo quando paga", "date": "9 dicembre 2026",
                    "question": "Tenere il carry aperto solo quando il funding recente paga più dei T-bill batte il carry sempre aperto? E sui dati futuri di Hyperliquid batte i T-bill?",
                    "prereg": "docs/PREREGISTRAZIONE_v15.md", "report": "docs/V15_STORICO.md", "rows": rows})
    v14 = BASE / "config" / "validation_v14_storico.json"
    if v14.exists():
        res = json.loads(v14.read_text())["results"]
        cfg14 = json.loads((BASE / "config" / "setups_v14.json").read_text())
        meta = {"H1": ("long spot e short perpetuo, BTC + ETH, sempre aperto", "carry, neutrale", "mensile"),
                "H2": ("funding ETH sotto zero e sotto il 10° percentile dei 180 giorni prima", "long", "24 ore")}
        rows = [{**study_row(k, {"reading": h["name"], "rule": meta[k][0], "trade": meta[k][1], "horizon": meta[k][2]},
                             {**res[k], "mean_net": res[k].get("excess_year", res[k].get("mean_net")), "clusters": res[k]["events"]}), "id": f"{k} (v14)", "where": "Chi compra"}
                for k, h in cfg14["hypotheses"].items()]
        out.append({"id": "v14", "title": "Il funding dei perpetui cripto", "date": "9 dicembre 2026",
                    "question": "Incassare il funding (long spot, short perpetuo) rende più dei T-bill? E dopo un funding molto negativo il prezzo sale nelle 24 ore?",
                    "prereg": "docs/PREREGISTRAZIONE_v14.md", "report": "docs/V14_STORICO.md", "rows": rows})
    v13 = BASE / "config" / "validation_v13_storico.json"
    if v13.exists():
        P = json.loads(v13.read_text())["results"]["P"]
        rows = [{**study_row("P", {"reading": "crollo di BTC oltre 3σ nei 7 giorni prima", "rule": "strangle 25Δ coperto (DH2m) venduto dopo un crollo, contro le altre settimane", "trade": "vendita di strangle", "horizon": "fino a scadenza, ~30 giorni"},
                             {"mean": P["gap"], "mean_net": P["A"]["mean"], "clusters": P["A"]["n"], "outcome": P["outcome"]}), "id": "P (v13)", "where": "Bots"}]
        out.append({"id": "v13", "title": "Lo strangle del bot dopo un crollo di BTC", "date": "9 dicembre 2026",
                    "question": "Lo strangle BTC del bot, venduto nella settimana dopo un crollo oltre 3σ, rende diversamente dalle altre settimane?",
                    "prereg": "docs/PREREGISTRAZIONE_v13.md", "report": "docs/V13_STORICO.md", "rows": rows})
    v7 = BASE / "config" / "validation_v7_esame.json"
    if v7.exists():
        res = json.loads(v7.read_text())["results"]
        out.append({"id": "v7", "title": "Tutte le coppie di letture", "date": "24 novembre 2026",
                    "question": "Fra 484 regole (ogni lettura e ogni coppia, long e short), cercate sul 2008–2018 e controllate sul 2019–2022, qualcuna regge all'esame 2023–2026?",
                    "prereg": "docs/PREREGISTRAZIONE_v7.md", "report": "docs/V7_ESAME.md",
                    "rows": [{**study_row(k, {"reading": x["label"], "rule": x["label"], "trade": x["label"].rsplit("→ ", 1)[-1], "horizon_bars": 10}, x), "id": f"{k} (v7)", "where": "Oggi"}
                             for k, x in res.items()]})
    return sorted(out, key=lambda x: int(x["id"][1:]))


def freshness(now):
    files = snapshot_files("hl_ctx_main")
    minutes = max(0, int((now - snapshot_time(files[-1])).total_seconds() // 60)) if files else None  # a file stamped a moment ahead reads as now
    return {"recorder_minutes": minutes, "ok": minutes is not None and minutes <= 40}


def add_zones(markets, sentiment):
    """The momentum tags for every market, each theme's mood coming from the sentiment part."""
    moods = {c["name"]: c for c in sentiment["classes"]} if sentiment else {}
    fear_greed = (sentiment.get("fear_greed") or {}).get("value") if sentiment else None
    for m in markets:
        m["zones"] = ZN.market_zones(m["market"], moods, fear_greed)
        m["theme"] = ZN.SENTIMENT_OF.get(m["market"], (None, 1))[0]


def briefing(markets, classes, lab, tech, alerts):
    """What matters today, in sentences. Each one is built from the numbers on the page."""
    out = []
    by_tag = lambda tag: [m["label"] for m in markets if (m.get("zones") or {}).get("1d", {}).get("tag") == tag]
    down, up = by_tag("GIU"), by_tag("SU")
    if down or up:
        parts = [f"{len(v)} in {w}" for v, w in ((down, "calo"), (up, "salita")) if v]
        parts[0] = parts[0].replace(" in ", " mercato in " if parts[0].startswith("1 ") else " mercati in ", 1)
        out.append({"tone": "zone", "text": "Momentum giornaliero forte: " + ", ".join(parts) + "; l'elenco è nella mappa della forza.", "test": "momentum"})
    moved = [m for m in markets if (m.get("returns") or {}).get("7g") is not None]
    if moved:
        up, down = max(moved, key=lambda m: m["returns"]["7g"]), min(moved, key=lambda m: m["returns"]["7g"])
        out.append({"tone": "move", "text": "In una settimana il rialzo più forte è di " + up["label"] + " (" + f"{up['returns']['7g']:+.1f}".replace(".", ",") + "%), il calo più forte di " + down["label"] + " (" + f"{down['returns']['7g']:+.1f}".replace(".", ",") + "%)."})
    change = [(c, s) for c, s in classes.items() if s.get("change_7d") is not None]
    if change:
        c, s = max(change, key=lambda x: abs(x[1]["change_7d"]))
        verb = "si è spostato verso l'alto" if s["change_7d"] > 0 else "si è spostato verso il basso"
        out.append({"tone": "hot" if s["change_7d"] > 0 else "cold", "text": f"Il gruppo che cambia di più è {s['name']}: {verb} di {abs(s['change_7d']):.0f} punti in 7 giorni. {s['why']}"})
    extreme = [t for t in tech if (t["rsi"].get("1d") or 50) <= 30]
    high = [t for t in tech if (t["rsi"].get("1d") or 50) >= 70]
    if extreme or high:
        bits = ([f"ipervenduto su {', '.join(t['label'] for t in extreme)}"] if extreme else []) + ([f"ipercomprato su {', '.join(t['label'] for t in high)}"] if high else [])
        out.append({"tone": "warn", "text": "RSI giornaliero agli estremi: " + "; ".join(bits) + ".", "test": "RSI"})
    frames = {"1M": "mensile", "1w": "settimanale", "1d": "giornaliero"}
    resets = {tf: [t["label"] for t in tech if t["reset"].get(tf)] for tf in frames}
    resets = {tf: names for tf, names in resets.items() if names}
    if resets:
        where = "; ".join(f"{frames[tf]} su {', '.join(names)}" for tf, names in resets.items())
        out.append({"tone": "warn", "text": f"Reset in corso, {where}: l'RSI è a un estremo mentre il trend di fondo resta quello.",
                    "test": "RESET" if set(resets) == {"1d"} else "RESET_W"})  # v3 tested the daily reset only
    rated = [b for b in lab if b.get("ratio")]
    if rated:
        top, low = max(rated, key=lambda b: b["ratio"]), min(rated, key=lambda b: b["ratio"])
        out.append({"tone": "options", "text": "Le opzioni più care sono su " + top["name"] + " (" + f"{top['ratio']:.1f}".replace(".", ",") + " volte il movimento previsto), le più economiche su " + low["name"] + " (" + f"{low['ratio']:.1f}".replace(".", ",") + " volte).", "test": "OPT"})
    return out


def part(fn, errors, name, default):
    """One broken source must not take the whole page down: the page says which part is missing."""
    try:
        return fn()
    except Exception as e:
        errors[name] = type(e).__name__
        return default


def build(now=None):
    now = now or datetime.now(timezone.utc)
    errors = {}
    markets, summaries, overview = part(markets_part, errors, "markets", ([], {}, ""))
    lab = part(lab_part, errors, "lab", [])
    tech = part(technical_part, errors, "technical", [])
    sentiment = part(lambda: sentiment_part(now), errors, "sentiment", None)
    part(lambda: add_zones(markets, sentiment), errors, "zones", None)
    alerts = part(lambda: alerts_part({m["market"]: m["price"] for m in markets}), errors, "alerts", {"setups": [], "moves": [], "resets": []})
    return clean({"at": now.isoformat(timespec="seconds"), "markets": markets, "classes": summaries, "overview": overview, "briefing": part(lambda: briefing(markets, summaries, lab, tech, alerts), errors, "briefing", []),
                  "options": part(options_part, errors, "options", []), "lab": lab, "sentiment": sentiment, "zone_info": {"past": ZN.PAST}, "verdicts": part(VD.all_lines, errors, "verdicts", {}),
                  "alerts": alerts, "tests": part(tests_part, errors, "tests", None), "studies": part(studies_part, errors, "studies", []), "families": FAMILIES, "technical": tech, "flows": part(flows_part, errors, "flows", []), "wallets": part(WL.view, errors, "wallets", None), "copy": part(copy_view, errors, "copy", None),
                  "liquidity": part(LQ.view, errors, "liquidity", None),
                  "freshness": part(lambda: freshness(now), errors, "freshness", {"recorder_minutes": None, "ok": False}), "errors": errors})
