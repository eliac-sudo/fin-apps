"""Classic chart drawing by code, the way the books define it, so the AI analyst only picks and explains and never invents coordinates.

Sources of the rules (15 Dec 2026, after the user found the model's free-hand lines poor):
    Edwards & Magee, Technical Analysis of Stock Trends: trendlines through reaction lows (highs), a third touch validates, a close
        clearly through breaks them; support turns into resistance once broken; reversal and consolidation patterns.
    Murphy, Technical Analysis of the Financial Markets: channels as a parallel through the opposite extreme; measuring objectives.
    Bulkowski, Encyclopedia of Chart Patterns: the numeric identification guidelines used below (tops within a few percent, a
        meaningful valley between, confirmation on a close past the valley or neckline, target = pattern height from the breakout).

Everything works on the last bars of one timeframe:
    pivots      zigzag turning points: a high (low) confirmed once price moves PIVOT_ATR ATRs away from it
    trendlines  through two pivots of the same kind, no close beyond in between, scored by touches, length and recency
    channels    the best trendline plus a parallel through the opposite extreme, kept only if that side is touched twice
    zones       clusters of pivots at one price (within ZONE_ATR ATRs): support below the price, resistance above
    patterns    double top/bottom, head and shoulders (and inverse), triangles, wedges, rectangles, flags, from the pivot sequence
Each item carries the bars and prices to draw, its touches, its state (in formazione / confermata / fallita / rotta) and, for
patterns, the measured objective. Nothing here is tested as a signal.
"""
import numpy as np

PIVOT_ATR = 2.0      # zigzag reversal, in ATRs of the window
TOUCH_ATR = .3       # a pivot this close to a line touches it
BREAK_ATR = .5       # a close this far through a line breaks it
ZONE_ATR = .6        # pivots this close are one zone
TOP_PCT = .04        # double top/bottom: the two extremes within 4% (Bulkowski uses about 3% on stocks; crypto is wider)
SHOULDER_PCT = .08   # head and shoulders: shoulders within 8% of each other
MIN_DEPTH_ATR = 2.5  # the valley of a double top (or head above shoulders) must be this deep


def atr(h, l, c, n=14):
    tr = np.maximum(h[1:] - l[1:], np.maximum(abs(h[1:] - c[:-1]), abs(l[1:] - c[:-1])))
    return float(np.median(tr[-min(len(tr), 100):])) if len(tr) else float(h.max() - l.min()) / 50


def pivots(h, l, a):
    """Alternating turning points [{i, p, kind 'H'|'L'}], each confirmed by a PIVOT_ATR move away; the last one may be unconfirmed."""
    step = PIVOT_ATR * a
    out, kind, ext_i = [], None, 0
    for i in range(1, len(h)):
        if kind == "H":
            if h[i] >= h[ext_i]:
                ext_i = i
            elif h[ext_i] - l[i] >= step:
                out.append({"i": ext_i, "p": float(h[ext_i]), "kind": "H"})
                kind, ext_i = "L", i
        elif kind == "L":
            if l[i] <= l[ext_i]:
                ext_i = i
            elif h[i] - l[ext_i] >= step:
                out.append({"i": ext_i, "p": float(l[ext_i]), "kind": "L"})
                kind, ext_i = "H", i
        else:  # the first move decides the first pivot
            hi_i, lo_i = int(np.argmax(h[:i + 1])), int(np.argmin(l[:i + 1]))
            if h[hi_i] - l[i] >= step and hi_i < i:
                out.append({"i": hi_i, "p": float(h[hi_i]), "kind": "H"})
                kind, ext_i = "L", i
            elif h[i] - l[lo_i] >= step and lo_i < i:
                out.append({"i": lo_i, "p": float(l[lo_i]), "kind": "L"})
                kind, ext_i = "H", i
    if kind:  # the extreme still running: drawn, but marked as not confirmed
        out.append({"i": ext_i, "p": float(h[ext_i] if kind == "H" else l[ext_i]), "kind": kind, "open": True})
    for k, p in enumerate(out):
        p["id"] = f"P{k + 1}"
    return out


def line_at(x1, y1, x2, y2, x):
    return y1 + (y2 - y1) * (x - x1) / (x2 - x1)


def trendlines(pv, c, a, n):
    """Lines through two pivots of the same kind with no close through them in between, best first."""
    out = []
    for kind, sign in (("L", 1), ("H", -1)):
        pts = [p for p in pv if p["kind"] == kind and not p.get("open")]
        for x in range(len(pts)):
            for y in range(x + 1, len(pts)):
                p, q = pts[x], pts[y]
                if q["i"] - p["i"] < 5:
                    continue
                f = lambda i: line_at(p["i"], p["p"], q["i"], q["p"], i)
                between = range(p["i"] + 1, q["i"])
                if any(sign * (c[i] - f(i)) < -BREAK_ATR * a for i in between):
                    continue  # a close through it before the second point: not a trendline
                touches = [r for r in pts if r["i"] >= p["i"] and abs(r["p"] - f(r["i"])) <= TOUCH_ATR * a]
                broke = next((i for i in range(q["i"] + 1, n) if sign * (c[i] - f(i)) < -BREAK_ATR * a), None)
                slope = (q["p"] - p["p"]) / (q["i"] - p["i"])
                if kind == "L" and slope <= 0 or kind == "H" and slope >= 0:
                    tipo = "supporto discendente" if kind == "L" else "resistenza ascendente"  # lows falling / highs rising: drawn only if strong
                else:
                    tipo = "trendline rialzista" if kind == "L" else "trendline ribassista"
                last = max(r["i"] for r in touches)
                score = 3 * len(touches) + (last - p["i"]) / n * 4 + (2 if broke is None else 0) + last / n * 3 - (3 if tipo.startswith(("supporto", "resistenza")) else 0)
                out.append({"type": "linea", "tipo": tipo, "from": p["i"], "p_from": p["p"], "to": n - 1 if broke is None else broke,
                            "p_to": f(n - 1 if broke is None else broke), "pivots": [r["id"] for r in touches], "touches": len(touches),
                            "state": "valida" if broke is None else "rotta", "broke_at": broke, "slope_atr": slope / a, "score": round(score, 2)})
    out.sort(key=lambda r: -r["score"])
    keep = []
    for r in out:  # drop near copies: same kind, overlapping pivots
        if any(k["tipo"] == r["tipo"] and (len(set(k["pivots"]) & set(r["pivots"])) >= 2
               or k["pivots"][-1] == r["pivots"][-1] and (abs(k["slope_atr"] - r["slope_atr"]) <= .35 * max(abs(k["slope_atr"]), .02) or abs(k["from"] - r["from"]) <= 15)) for k in keep):
            continue  # near copies: two shared touches, or the same last touch at almost the same slope
        keep.append(r)
    return keep


def channel(tl, pv, a, n):
    """A parallel through the opposite extreme between the line's first and last touch; kept if the parallel is touched twice."""
    if not tl or tl["touches"] < 2 or not tl["tipo"].startswith("trendline"):
        return None
    opp = "H" if tl["tipo"].endswith("rialzista") else "L"
    slope = (tl["p_to"] - tl["p_from"]) / (tl["to"] - tl["from"])
    f = lambda i: tl["p_from"] + slope * (i - tl["from"])
    pts = [p for p in pv if p["kind"] == opp and tl["from"] <= p["i"] and not p.get("open")]
    if not pts:
        return None
    far = max(pts, key=lambda p: (p["p"] - f(p["i"])) * (1 if opp == "H" else -1))
    off = far["p"] - f(far["i"])
    if abs(off) < 2 * a:
        return None  # a channel needs room between its sides
    touches = [p for p in pts if abs(p["p"] - (f(p["i"]) + off)) <= TOUCH_ATR * a * 1.5]
    if len(touches) < 2:
        return None
    return {"type": "canale", "tipo": "canale " + ("rialzista" if slope > 0 else "ribassista" if slope < 0 else "orizzontale"),
            "from": tl["from"], "to": tl["to"], "lower": [tl["p_from"] + min(0, off), tl["p_to"] + min(0, off)],
            "upper": [tl["p_from"] + max(0, off), tl["p_to"] + max(0, off)], "pivots": tl["pivots"] + [p["id"] for p in touches],
            "touches": tl["touches"] + len(touches), "state": tl["state"]}


def zones(pv, price, a, c):
    """Price zones where pivots cluster. Strength = number of pivots; a zone with both highs and lows has changed role."""
    pts = sorted((p for p in pv if not p.get("open")), key=lambda p: p["p"])
    groups = []
    for p in pts:
        if groups and p["p"] - groups[-1][-1]["p"] <= ZONE_ATR * a:
            groups[-1].append(p)
        else:
            groups.append([p])
    out = []
    for g in groups:
        if len(g) < 2:
            continue
        lo, hi = min(p["p"] for p in g), max(p["p"] for p in g)
        mid = (lo + hi) / 2
        pad = .15 * a
        out.append({"type": "zona", "tipo": "supporto" if mid < price else "resistenza", "lo": lo - pad, "hi": hi + pad, "from": min(p["i"] for p in g),
                    "pivots": [p["id"] for p in g], "touches": len(g), "polarity": len({p["kind"] for p in g}) == 2,
                    "dist_atr": round((mid - price) / a, 1)})
    out.sort(key=lambda z: (-z["touches"], abs(z["dist_atr"])))
    return out


def _confirm(c, start, level, below, n):
    """First bar after start that closes beyond the level (a function of the bar), or None."""
    for i in range(start + 1, n):
        if (c[i] < level(i)) if below else (c[i] > level(i)):
            return i
    return None


def double_tops(pv, c, a, n):
    out = []
    for k in range(len(pv) - 2):
        x, v, y = pv[k], pv[k + 1], pv[k + 2]
        if x["kind"] != v["kind"] and x["kind"] == y["kind"] and not x.get("open"):
            top = x["kind"] == "H"
            if k == 0 or (pv[k - 1]["p"] >= v["p"] if top else pv[k - 1]["p"] <= v["p"]):
                continue  # a top needs a rise into it (a bottom a fall): the reaction before the first extreme lies beyond the valley
            ext = max(x["p"], y["p"]) if top else min(x["p"], y["p"])
            if abs(x["p"] - y["p"]) / ext > TOP_PCT or abs(ext - v["p"]) < MIN_DEPTH_ATR * a or not 8 <= y["i"] - x["i"] <= 90:
                continue
            conf = _confirm(c, y["i"], lambda i: v["p"], top, n)
            fail = _confirm(c, y["i"], lambda i: ext + (.0 if top else -.0), not top, n)
            state = "confermata" if conf is not None and (fail is None or conf < fail) else "fallita" if fail is not None else "in formazione"
            h = abs(ext - v["p"])
            out.append({"type": "figura", "tipo": "doppio massimo" if top else "doppio minimo", "points": [x["id"], v["id"], y["id"]],
                        "labels": ["1", "", "2"], "neck": [x["i"], v["p"], n - 1 if conf is None else conf, v["p"]], "state": state,
                        "breakout": conf, "target": v["p"] - h if top else v["p"] + h, "from": x["i"], "to": y["i"] if conf is None else conf,
                        "bias": "ribassista" if top else "rialzista"})
    return out


def head_shoulders(pv, c, a, n):
    out = []
    for k in range(len(pv) - 4):
        s1, n1, hd, n2, s2 = pv[k:k + 5]
        if s1.get("open") or s1["kind"] != hd["kind"] or hd["kind"] != s2["kind"] or n1["kind"] == s1["kind"]:
            continue
        top = hd["kind"] == "H"
        sg = 1 if top else -1
        if k == 0 or sg * (min(n1["p"], n2["p"]) if top else max(n1["p"], n2["p"])) < sg * pv[k - 1]["p"]:
            continue  # the trend into the left shoulder must come from beyond the neckline
        if not (sg * (hd["p"] - s1["p"]) >= .5 * a and sg * (hd["p"] - s2["p"]) >= .5 * a):
            continue
        if abs(s1["p"] - s2["p"]) / abs(hd["p"]) > SHOULDER_PCT:
            continue
        if abs(hd["p"] - (n1["p"] + n2["p"]) / 2) < MIN_DEPTH_ATR * a:
            continue
        w1, w2 = hd["i"] - s1["i"], s2["i"] - hd["i"]
        if max(w1, w2) > 3 * min(w1, w2):
            continue  # badly out of proportion in time
        neck = lambda i: line_at(n1["i"], n1["p"], n2["i"], n2["p"], i)
        conf = _confirm(c, s2["i"], neck, top, n)
        fail = _confirm(c, s2["i"], lambda i: hd["p"], not top, n)
        state = "confermata" if conf is not None and (fail is None or conf < fail) else "fallita" if fail is not None else "in formazione"
        height = abs(hd["p"] - neck(hd["i"]))
        end = n - 1 if conf is None else conf
        out.append({"type": "figura", "tipo": "testa e spalle" if top else "testa e spalle rovesciata", "points": [s1["id"], n1["id"], hd["id"], n2["id"], s2["id"]],
                    "labels": ["SS", "", "T", "", "SD"], "neck": [n1["i"], n1["p"], end, neck(end)], "state": state, "breakout": conf,
                    "target": neck(end) - height if top else neck(end) + height, "from": s1["i"], "to": end, "bias": "ribassista" if top else "rialzista"})
    return out


def converging(pv, c, a, n, window=70):
    """Triangles, wedges and rectangles in the last `window` bars: a line through the highs and one through the lows of the
    latest pivots (at least two of each), classified by their slopes."""
    pts = [p for p in pv if p["i"] >= n - window and not p.get("open")]  # a turning point still running is not a side yet
    hs, ls = [p for p in pts if p["kind"] == "H"], [p for p in pts if p["kind"] == "L"]
    if len(hs) < 2 or len(ls) < 2:
        return []
    (h1, h2), (l1, l2) = (hs[0], hs[-1]), (ls[0], ls[-1])  # the first and the latest reaction on each side
    if h2["i"] - h1["i"] < 4 or l2["i"] - l1["i"] < 4:
        return []
    up = lambda i: line_at(h1["i"], h1["p"], h2["i"], h2["p"], i)
    dn = lambda i: line_at(l1["i"], l1["p"], l2["i"], l2["p"], i)
    start = min(h1["i"], l1["i"])
    if any(c[i] > up(i) + BREAK_ATR * a or c[i] < dn(i) - BREAK_ATR * a for i in range(max(h1["i"], l1["i"]), max(h2["i"], l2["i"]) + 1)):
        return []
    su, sd = (h2["p"] - h1["p"]) / (h2["i"] - h1["i"]) / a, (l2["p"] - l1["p"]) / (l2["i"] - l1["i"]) / a
    flat = lambda s: abs(s) < .03
    w0, w1 = up(start) - dn(start), up(n - 1) - dn(n - 1)
    if w0 <= 0:
        return []
    if flat(su) and flat(sd):
        tipo, bias = "rettangolo", "neutra"
    elif flat(su) and sd > 0:
        tipo, bias = "triangolo ascendente", "rialzista"
    elif su < 0 and flat(sd):
        tipo, bias = "triangolo discendente", "ribassista"
    elif su < 0 < sd:
        tipo, bias = "triangolo simmetrico", "neutra"
    elif su > 0 and sd > 0 and sd > su and w1 < w0:
        tipo, bias = "cuneo rialzista", "ribassista"
    elif su < 0 and sd < 0 and su < sd and w1 < w0:
        tipo, bias = "cuneo ribassista", "rialzista"
    else:
        return []
    last = max(h2["i"], l2["i"])
    out_up = _confirm(c, last, lambda i: up(i) + .2 * a, False, n)
    out_dn = _confirm(c, last, lambda i: dn(i) - .2 * a, True, n)
    brk = min((x for x in (out_up, out_dn) if x is not None), default=None)
    direction = None if brk is None else "su" if brk == out_up else "giù"
    end = n - 1 if brk is None else brk
    height = w0
    target = None if brk is None else (up(brk) + height if direction == "su" else dn(brk) - height)
    return [{"type": "figura", "tipo": tipo, "points": [h1["id"], h2["id"], l1["id"], l2["id"]], "labels": [], "upper": [start, up(start), end, up(end)],
             "lower": [start, dn(start), end, dn(end)], "state": "in formazione" if brk is None else f"rotta verso {direction}", "breakout": brk,
             "target": target, "from": start, "to": end, "bias": bias}]


def flags(h, l, c, a, n):
    """A sharp pole (at least 5 ATRs in at most 12 bars) then a tight pause against it, in the last 40 bars."""
    out = []
    for end_pole in range(max(12, n - 40), n - 4):
        for k in (6, 9, 12):
            s = end_pole - k
            move = c[end_pole] - c[s]
            if abs(move) < 5 * a:
                continue
            up = move > 0
            pause = slice(end_pole + 1, min(n, end_pole + 16))
            ph, pl = h[pause].max(), l[pause].min()
            if (ph - pl) > .5 * abs(move) or (up and pl < c[end_pole] - .5 * move) or (not up and ph > c[end_pole] - .5 * move):
                continue
            last = min(n, end_pole + 16) - 1
            brk = _confirm(c, end_pole + 3, lambda i: ph if up else pl, not up, n) if n > end_pole + 4 else None
            fail = _confirm(c, end_pole + 3, lambda i: pl if up else ph, up, n) if n > end_pole + 4 else None
            if brk is not None and (fail is None or brk < fail):
                state = "confermata"
            elif fail is not None:
                state = "fallita"  # out of the wrong side of the pause
            elif n - 1 > end_pole + 20:
                continue  # a pause that never broke out is no longer a flag
            else:
                state = "in formazione"
            out.append({"type": "figura", "tipo": "bandiera rialzista" if up else "bandiera ribassista", "points": [], "labels": [],
                        "pole": [s, float(c[s]), end_pole, float(c[end_pole])], "box": [end_pole, float(pl), last, float(ph)],
                        "state": state, "breakout": brk if state == "confermata" else fail if state == "fallita" else None,
                        "target": ((ph + abs(move)) if up else (pl - abs(move))) if state != "fallita" else None,
                        "from": s, "to": last, "bias": "rialzista" if up else "ribassista"})
            break
        if out:
            break
    return out[-1:]


def draw(o, h, l, c):
    """Everything the code finds on these bars, with ids the model can pick from."""
    o, h, l, c = (np.asarray(x, float) for x in (o, h, l, c))
    n = len(c)
    a = atr(h, l, c)
    pv = pivots(h, l, a)
    price = float(c[-1])
    tls = trendlines(pv, c, a, n)
    valid = [t for t in tls if t["state"] == "valida"]
    items = []
    for t in (valid[:3] + [t for t in tls if t["state"] == "rotta" and t["broke_at"] >= n - 30][:1]):
        items.append(t)
    trend = [t for t in valid if t["tipo"].startswith("trendline")]
    ch = channel(trend[0], pv, a, n) if trend else None
    if ch:
        items.append(ch)
    zs = [z for z in zones(pv, price, a, c) if abs(z["dist_atr"]) <= 8]  # the zones the price can reach soon
    items += sorted([z for z in zs if z["tipo"] == "supporto"], key=lambda z: -z["dist_atr"])[:2] + sorted([z for z in zs if z["tipo"] == "resistenza"], key=lambda z: z["dist_atr"])[:2]
    pats = double_tops(pv, c, a, n) + head_shoulders(pv, c, a, n) + converging(pv, c, a, n) + flags(h, l, c, a, n)
    # what matters now: a figure still forming, or confirmed or failed in the last 30 bars; the latest first, at most 3
    pats = [p for p in pats if p["state"] == "in formazione" or (p.get("breakout") or p["to"]) >= n - 30]
    pats.sort(key=lambda p: -(p.get("breakout") or p["to"]))
    seen, keep = set(), []
    for p in pats:
        if p["points"] and set(p["points"]) & seen:
            continue  # two figures sharing turning points: keep the newer
        seen |= set(p["points"])
        keep.append(p)
    items += keep[:3]
    for k, it in enumerate(items):
        it["id"] = f"D{k + 1}"
    return {"atr": a, "pivots": pv, "items": items}


def describe(d, fmt=lambda x: f"{x:.5g}"):
    """One line per item, for the model."""
    out = []
    for it in d["items"]:
        if it["type"] == "linea":
            s = f"{it['id']} {it['tipo']} da barra {it['from']} ({fmt(it['p_from'])}) con {it['touches']} tocchi ({', '.join(it['pivots'])}), {it['state']}" + (f" alla barra {it['broke_at']}" if it["broke_at"] is not None else f", oggi a {fmt(it['p_to'])}")
        elif it["type"] == "canale":
            s = f"{it['id']} {it['tipo']}: bordi oggi a {fmt(it['lower'][1])} e {fmt(it['upper'][1])}, {it['touches']} tocchi, {it['state']}"
        elif it["type"] == "zona":
            s = f"{it['id']} zona di {it['tipo']} {fmt(it['lo'])}–{fmt(it['hi'])}, {it['touches']} punti di svolta" + (", ha cambiato ruolo" if it["polarity"] else "") + f", a {it['dist_atr']} ATR dal prezzo"
        else:
            s = f"{it['id']} {it['tipo']} (barre {it['from']}–{it['to']}, punti {', '.join(it['points']) or '–'}), {it['state']}" + (f", obiettivo di misura {fmt(it['target'])}" if it.get("target") else "") + f", lettura classica {it['bias']}"
        out.append(s)
    return out
