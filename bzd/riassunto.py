"""Riassunto: every two weeks (Monday morning) a short Telegram summary of what happened on the main crypto, equities,
credit (private credit too, through BIZD, the BDC ETF), bond and commodity markets, with daily price and RSI charts.

    python -m bzd.riassunto run --paga     one summary: charts, text from the model, Telegram (the server's timer runs it every Monday;
                                           it goes ahead only every other week, counted from FIRST_MONDAY; --ora skips that check)
    python -m bzd.riassunto grafici        only the charts, free, saved in data/riassunto/
    python -m bzd.riassunto invia          send the latest summary again, to the owner only (--gruppo: to the group)

Tests never reach the group: a run forced with --ora and `invia` go to the owner's chat unless --gruppo is given.
Only the timer's run on a cycle Monday goes to the group.

It goes to the Telegram group the bot was added to by the owner (`group_chat`, saved by the alerts poller when that happens),
and only there; with no group, to the usual chat. The group receives nothing else.

The code computes every number (changes, RSI) and draws the charts. A cheap model (Haiku) reads what the app's tabs show
(markets, groups, technicals, positioning, options, sentiment, liquidity, recent alerts, the AIsetups board) and writes a few
short lines per group: what happened and what to watch. Each number it writes must be one the app shows, as in AIsetups.
It describes, it doesn't advise: no levels, no trades, no test results.
"""
import io, json, os, re, sys, urllib.error, urllib.request, uuid
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from . import agents as G
from . import aisetups as A
from . import commands as C
from . import research as R
from .recorder import BASE, load_env

PURPOSE = "riassunto"
# Group -> (title, emoji, the markets drawn and named first). The model also sees the rest of each class.
GROUPS = {
    "cripto": ("Cripto", "🪙", ["BTC", "ETH", "SOL"]),
    "azioni": ("Azioni", "📈", ["ES=F", "NQ=F", "^STOXX50E"]),
    "credito": ("Credito e credito privato", "🏦", ["HYG", "BKLN", "BIZD"]),
    "bond": ("Bond", "🏛", ["ZN=F", "ZB=F", "EXX6.DE"]),
    "materie": ("Materie prime", "🛢", ["GC=F", "CL=F", "HG=F"]),
}
CLASSES = {"cripto": ("crypto",), "azioni": ("equities", "world"), "credito": ("credit",), "bond": ("bonds", "bonds_eu"), "materie": ("commodities",)}
DAYS = 120  # calendar days on the charts
FIRST_MONDAY = date(2026, 12, 14)  # the cycle: this Monday and every second one after it (user's choice on 5 Dec 2026: once every 2 weeks)


def due(today):
    """True on the Mondays of the cycle, or the two days after (the timer catches up a missed Monday). Counted in days,
    so year ends with 53 ISO weeks don't shift it."""
    return (today - FIRST_MONDAY).days % 14 < 3


def group_file():
    return store() / "gruppo.json"


def group_chat():
    """The group's chat id, or None. Written by `set_group` when the owner adds the bot to a group."""
    p = group_file()
    try:
        return json.loads(p.read_text())["id"] if p.exists() else None
    except (ValueError, KeyError):
        return None


def set_group(chat, added):
    """Remember (or forget, when the bot is removed) the group the summary goes to."""
    if added:
        group_file().write_text(json.dumps({"id": chat["id"], "title": chat.get("title"), "ts": datetime.now(timezone.utc).isoformat(timespec="seconds")}, ensure_ascii=False))
    elif str(group_chat()) == str(chat["id"]):
        group_file().unlink()

SYSTEM = """Sei l'analista di un'app sui mercati. Ogni due settimane scrivi un riassunto breve per Telegram: cosa è successo nelle ultime settimane su cripto, azioni, credito (compreso il credito privato, che l'app segue con BIZD, l'ETF delle BDC), bond e materie prime (oro, petrolio, rame e le altre che l'app segue).

In <dati> c'è tutto ciò che le schede dell'app mostrano adesso, già calcolato dal codice: prezzi e variazioni, forza rispetto alla storia, trend, RSI, posizionamento di retail e grossi, opzioni, sentiment, liquidità, alert recenti, le idee in bacheca. In <grafici> i mercati di cui il messaggio mostra il grafico.

Scrivi:
- «titolo»: il quadro in una frase, al massimo 90 caratteri.
- per ogni gruppo («cripto», «azioni», «credito», «bond», «materie») un «testo» di al massimo due frasi brevi: cosa è successo e cosa conta. Cita i mercati dei grafici e solo ciò che è rilevante; se un gruppo è fermo, dillo in poche parole.
- «da_guardare»: da 1 a 3 cose da tenere d'occhio nei prossimi giorni, una riga breve ciascuna, prese da ciò che i dati mostrano (es. un RSI estremo, un divario tra gruppi, la liquidità che cambia).

Regole:
- Breve: tutto il messaggio si legge in 30 secondi. Niente elenchi di numeri: al massimo due numeri per gruppo.
- Usa solo numeri presenti in <dati>, arrotondati come vuoi. Non inventare notizie, cause o eventi che non sono nei dati.
- Niente livelli di prezzo (supporti, resistenze, obiettivi), niente consigli di comprare o vendere, niente esiti dei test.
- Italiano semplice, frasi corte, niente gergo non spiegato."""

SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["titolo", "gruppi", "da_guardare"],
    "properties": {
        "titolo": {"type": "string"},
        "gruppi": {"type": "array", "items": {"type": "object", "additionalProperties": False, "required": ["gruppo", "testo"],
                                              "properties": {"gruppo": {"type": "string", "enum": list(GROUPS)}, "testo": {"type": "string"}}}},
        "da_guardare": {"type": "array", "items": {"type": "string"}}}}


def store():
    p = Path(os.environ.get("BZD_DATA", BASE / "data")) / "riassunto"
    p.mkdir(parents=True, exist_ok=True)
    return p


def runs():
    p = store() / "runs.jsonl"
    return [json.loads(x) for x in p.read_text().splitlines() if x.strip()] if p.exists() else []


def group_of(cls):
    return next((g for g, cs in CLASSES.items() if cls in cs), None)


def context(snap, now):
    """What the model reads: the AIsetups view of the app (every market, group, option, alert) plus liquidity, sentiment and the board,
    with each market tagged by summary group and the charted ones listed."""
    data, _ = A.context(snap)
    cls = {m["label"]: m.get("class") for m in snap.get("markets", [])}
    for m in data["mercati"]:
        m["gruppo_riassunto"] = group_of(cls.get(m["mercato"]))
        for k in ("supporto", "resistenza"):
            m.pop(k, None)  # no levels on Telegram
    since = (now - timedelta(days=4)).isoformat()
    al = snap.get("alerts") or {}
    data["alert_recenti"] = [f"{a['at'][:10]} {a['label']} {a['pct']:+.1f}% in {a['window']}" for a in al.get("moves", []) if a.get("at", "") >= since][:12] + \
                            [f"{a['trigger'][:10]} {a['setup']} su {a['market']}" for a in al.get("setups", []) if a.get("trigger", "") >= since][:8]
    liq = snap.get("liquidity") or {}
    data["liquidita"] = [{"cosa": r["label"], "valore": r.get("value"), "unita": (r.get("unit") or "").strip(), "variazione": r.get("change"),
                          "in_giorni": r.get("days"), "percentile_3_anni": A.r(r.get("pct_3y"), 0)} for r in (liq.get("macro") or {}).get("rows", [])]
    data["sentiment_per_gruppo"] = [{"gruppo": c.get("name"), "oggi": c.get("tilt"), "settimana": (c.get("week") or {}).get("tilt")} for c in (snap.get("sentiment") or {}).get("classes", [])]
    data.pop("opzioni_per_mercato", None)
    try:
        data["idee_in_bacheca"] = [f"{e['mercato']} {e['direzione']} ({e['orizzonte']}): {e.get('titolo', '')}" for e in A.load_board()]
    except Exception:
        data["idee_in_bacheca"] = []
    return data


def chart_rows(snap):
    """For each group, the charted markets that the app has: label, last price, 7-day and 30-day change, daily RSI."""
    by = {m["market"]: m for m in snap.get("markets", [])}
    tech = {t["market"]: t for t in snap.get("technical", [])}
    out = {}
    for g, (_, _, keys) in GROUPS.items():
        out[g] = [{"market": k, "label": by[k]["label"], "price": by[k].get("price"), "d7": (by[k].get("returns") or {}).get("7g"),
                   "d30": (by[k].get("returns") or {}).get("30g"), "rsi": ((tech.get(k) or {}).get("rsi") or {}).get("1d")} for k in keys if k in by]
    return out


# ---- charts

THEME = {"bg": "#0d1117", "panel": "#11161d", "grid": "#232a33", "text": "#d7dde4", "dim": "#8b949e", "up": "#3fb950", "down": "#f85149", "rsi": "#d2a8ff"}


def fonts():
    from matplotlib import font_manager
    here = Path(__file__).parent / "fonts"
    for f in ("Rajdhani-SemiBold.ttf", "Rajdhani-Medium.ttf"):
        if (here / f).exists():
            font_manager.fontManager.addfont(str(here / f))
    return "Rajdhani" if (here / "Rajdhani-Medium.ttf").exists() else "DejaVu Sans"


def series(market, days=DAYS):
    """Daily closes and their 14-day RSI, last `days` bars. RSI is computed on the full year so the start of the chart is warm."""
    import pandas as pd
    from . import indicators as I
    from . import snapshot as S
    s = S.price_series(market)
    if not s or len(s["close"]) < 30:
        return None
    c = pd.Series(s["close"], index=pd.to_datetime(s["dates"]))
    keep = c.index >= c.index[-1] - pd.Timedelta(days=days)  # calendar days, so crypto and markets that close at weekends cover the same span
    return c[keep], I.rsi(c)[keep]


def draw(group, rows, get=None):
    """One PNG per group: a column per market, price on top, RSI below with the 30 and 70 lines."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.dates as mdates
    import matplotlib.pyplot as plt
    family = fonts()
    t = THEME
    get = get or series
    cols = [(r, get(r["market"])) for r in rows]
    cols = [(r, s) for r, s in cols if s]
    if not cols:
        return None
    import logging
    logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)
    from matplotlib.ticker import FuncFormatter
    plt.rcParams.update({"font.family": family, "font.weight": "medium", "font.size": 13, "axes.edgecolor": t["grid"], "axes.labelcolor": t["dim"],
                         "xtick.color": t["dim"], "ytick.color": t["dim"]})
    fig, axes = plt.subplots(2, len(cols), figsize=(4.6 * len(cols), 5.6), gridspec_kw={"height_ratios": [3, 1.2], "hspace": .08, "wspace": .22},
                             squeeze=False, facecolor=t["bg"])
    for i, (r, (close, rsi)) in enumerate(cols):
        top, low = axes[0][i], axes[1][i]
        for ax in (top, low):
            ax.set_facecolor(t["panel"])
            ax.grid(color=t["grid"], lw=.6)
            ax.tick_params(length=0, labelsize=11)
            for sp in ax.spines.values():
                sp.set_visible(False)
        up = close.iloc[-1] >= close.iloc[0]
        col = t["up"] if up else t["down"]
        top.plot(close.index, close.values, color=col, lw=1.8)
        top.fill_between(close.index, close.values, close.min(), color=col, alpha=.08)
        top.yaxis.tick_right()
        top.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:,.0f}".replace(",", ".") if abs(v) >= 1000 else f"{v:g}".replace(".", ",")))
        top.set_xticklabels([])
        d7 = f"{r['d7']:+.1f}% 7g".replace(".", ",").replace("-", "−") if r.get("d7") is not None else ""
        top.set_title(r["label"], loc="left", color=t["text"], fontsize=16, fontweight="semibold")
        top.set_title(d7, loc="right", color=t["up"] if (r.get("d7") or 0) >= 0 else t["down"], fontsize=14)
        low.axhspan(70, 100, color=t["down"], alpha=.08)
        low.axhspan(0, 30, color=t["up"], alpha=.08)
        for y in (30, 70):
            low.axhline(y, color=t["dim"], lw=.7, ls="--")
        low.plot(rsi.index, rsi.values, color=t["rsi"], lw=1.4)
        low.set_ylim(0, 100)
        low.set_yticks([30, 70])
        low.yaxis.tick_right()
        last = rsi.dropna()
        if len(last):
            low.text(.01, .82, f"RSI {last.iloc[-1]:.0f}", transform=low.transAxes, color=t["rsi"], fontsize=12)
        low.xaxis.set_major_locator(mdates.MonthLocator())
        low.xaxis.set_major_formatter(mdates.DateFormatter("%m/%y"))
    title, emoji, _ = GROUPS[group]
    fig.suptitle(f"{title} · giornaliero, ultimi {DAYS // 30} mesi", x=.012, ha="left", color=t["text"], fontsize=18, fontweight="semibold")
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=110, facecolor=t["bg"], bbox_inches="tight", pad_inches=.25)
    plt.close(fig)
    return buf.getvalue()


def charts(snap, ts):
    """Draw and save one chart per group. Returns {group: path}."""
    rows = chart_rows(snap)
    out = {}
    day = store() / ts[:10]
    day.mkdir(exist_ok=True)
    for g in GROUPS:
        png = draw(g, rows.get(g) or [])
        if png:
            p = day / f"{g}.png"
            p.write_bytes(png)
            out[g] = str(p)
    return out


# ---- the model

def check(out, allowed):
    texts = [out.get("titolo", "")] + [g.get("testo", "") for g in out.get("gruppi", [])] + list(out.get("da_guardare") or [])
    bad = sorted({b for t in texts for b in A.numbers_ok(t, allowed)})
    problems = [f"numeri che non sono nei dati: {', '.join(bad)}"] if bad else []
    if {g.get("gruppo") for g in out.get("gruppi", [])} != set(GROUPS):
        problems.append(f"serve un testo per ognuno dei gruppi: {', '.join(GROUPS)}")
    return problems


def ask(client, data, rows):
    body = f"<dati>\n{json.dumps(data, ensure_ascii=False)}\n</dati>\n<grafici>\n{json.dumps({g: [r['label'] for r in rs] for g, rs in rows.items()}, ensure_ascii=False)}\n</grafici>"
    allowed = A.allowed_numbers(data, {})
    note = None
    for _ in range(2):
        out, err = R.call_json(client, SYSTEM, SCHEMA, body + (f"\n\nLa risposta precedente non ha passato i controlli: {note}. Correggi." if note else ""), PURPOSE)
        if err:
            return None, err
        problems = check(out, allowed)
        if not problems:
            return out, None
        note = "; ".join(problems)
    return None, f"non ha passato i controlli: {note}"


def run(client=None, get=C.fetch, now=None):
    now = now or datetime.now(timezone.utc)
    ts = now.isoformat(timespec="seconds")
    snap = get("/api/snapshot")
    data, rows = context(snap, now), chart_rows(snap)
    files = charts(snap, ts)
    if client is None:
        import anthropic
        client = anthropic.Anthropic()
    out, err = ask(client, data, rows)
    rec = {"ts": ts, "model": R.model_for(PURPOSE), "status": "ok" if out else "error", "detail": err, "grafici": files,
           "mercati": {g: [{k: r[k] for k in ("label", "d7", "rsi")} for r in rs] for g, rs in rows.items()}}
    if out:
        rec.update(titolo=out["titolo"], gruppi={g["gruppo"]: g["testo"] for g in out["gruppi"]}, da_guardare=out["da_guardare"][:3])
    with open(store() / "runs.jsonl", "a") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return rec


# ---- Telegram

def format_telegram(rec):
    from . import tg
    when = datetime.fromisoformat(rec["ts"])
    out = [f"🗞 <b>RIASSUNTO</b> · {when:%d/%m}", f"<i>{tg.esc(rec['titolo'])}</i>"]
    for g, (title, emoji, _) in GROUPS.items():
        marks = " · ".join(f"{tg.esc(m['label'].split(' (')[0])} {tg.pct(m['d7'], 1)}" for m in rec["mercati"].get(g, []) if m.get("d7") is not None)
        out += ["", f"{emoji} <b>{title}</b>" + (f"  <i>{marks}</i>" if marks else ""), tg.esc(rec["gruppi"].get(g, ""))]
    if rec.get("da_guardare"):
        out += ["", "👀 <b>Da guardare</b>", *(f"• {tg.esc(x)}" for x in rec["da_guardare"])]
    out += ["", "<i>Variazioni a 7 giorni. Grafici: prezzo giornaliero e RSI.</i>", tg.app_link("")]
    return "\n".join(out)


def send_album(paths, chat):
    """The charts as one Telegram album (multipart upload). The token stays out of any error message."""
    token = os.environ["TELEGRAM_BOT_TOKEN"]
    boundary = uuid.uuid4().hex
    media, parts = [], []
    for i, p in enumerate(paths):
        name = f"f{i}"
        media.append({"type": "photo", "media": f"attach://{name}"})
        parts.append((name, Path(p).name, Path(p).read_bytes()))
    body = io.BytesIO()
    for k, v in (("chat_id", chat), ("media", json.dumps(media))):
        body.write(f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
    for name, fn, data in parts:
        body.write(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"; filename="{fn}"\r\nContent-Type: image/png\r\n\r\n'.encode() + data + b"\r\n")
    body.write(f"--{boundary}--\r\n".encode())
    req = urllib.request.Request(f"https://api.telegram.org/bot{token}/sendMediaGroup", data=body.getvalue(),
                                 headers={"Content-Type": f"multipart/form-data; boundary={boundary}", "User-Agent": "bzd"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"telegram http {e.code}") from None
    except urllib.error.URLError as e:
        raise RuntimeError(f"telegram unreachable: {type(e.reason).__name__}") from None


def send(rec, to_group=True):
    """Text first, then the charts. Saved before sending, so a failure loses nothing. `to_group` False: the owner's chat only (tests)."""
    from .alerts import send_text, sending_enabled, split_message
    if rec.get("status") != "ok" or not sending_enabled():
        return False
    chat = (group_chat() if to_group else None) or os.environ["TELEGRAM_CHAT_ID"]
    for part in split_message(format_telegram(rec)):
        send_text(part, chat)
    paths = [p for p in (rec.get("grafici") or {}).values() if Path(p).exists()]
    if len(paths) >= 2:
        send_album(paths, chat)
    return True


def main(argv):
    load_env()
    cmd = argv[0] if argv else ""
    if cmd == "grafici":
        now = datetime.now(timezone.utc)
        for g, p in charts(C.fetch("/api/snapshot"), now.isoformat(timespec="seconds")).items():
            print(g, p)
        return 0
    if cmd == "invia":
        last = next((x for x in reversed(runs()) if x["status"] == "ok"), None)
        print("inviato" if last and send(last, to_group="--gruppo" in argv) else "niente da inviare (nessun riassunto riuscito o Telegram spento)")
        return 0
    if cmd == "run":
        if "--paga" not in argv:
            print("comando a pagamento: aggiungi --paga")
            return 1
        if "--ora" not in argv and not due(datetime.now(timezone.utc).date()):
            print("non è il lunedì del ciclo di due settimane: niente riassunto (--ora per forzarlo)")
            return 0
        if not os.environ.get("ANTHROPIC_API_KEY"):
            print("nessuna chiave API in .env")
            return 1
        if G.spent_this_month() >= G.budget():
            print(f"tetto mensile di {G.budget():.2f} $ raggiunto: niente riassunto fino al mese prossimo")
            return 1
        rec = run()
        try:
            send(rec, to_group="--ora" not in argv or "--gruppo" in argv)
        except Exception as e:
            print(f"invio Telegram fallito: {type(e).__name__}: {e}")
        print(rec["status"], rec.get("detail") or "", rec.get("titolo", ""))
        return 0 if rec["status"] == "ok" else 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
