"""Ships through the chokepoints, day by day (IMF PortWatch, from 2019), and the New York Fed's Global Supply Chain Pressure Index.

Both are kept on disk under data/stretti/ by `python -m bzd.stretti aggiorna` (timer every 6 hours): PortWatch is read
again only from a few days before the last saved day, the GSCPI file is small and read whole. The app only reads the files.
"""
import json
import os
import sys
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from . import mappa as MP

SERVICE = "Daily_Chokepoints_Data"
FIELDS = ("n_total", "n_tanker", "n_container", "n_dry_bulk", "capacity")
GSCPI_URL = "https://www.newyorkfed.org/medialibrary/research/interactives/gscpi/downloads/gscpi_data.xlsx"
REREAD_DAYS = 10  # PortWatch revises its last days
SHOWN = ("Strait of Hormuz", "Bab el-Mandeb Strait", "Suez Canal", "Panama Canal", "Malacca Strait", "Bosporus Strait",
         "Taiwan Strait", "Cape of Good Hope", "Gibraltar Strait", "Dover Strait", "Korea Strait", "Lombok Strait")


def folder(root=None):
    from .recorder import BASE
    return Path(root or os.environ.get("BZD_DATA", BASE / "data")) / "stretti"


def load(name, root=None):
    try:
        return json.loads((folder(root) / name).read_text())
    except (OSError, ValueError):
        return None


def save(name, obj, root=None):
    f = folder(root) / name
    f.parent.mkdir(parents=True, exist_ok=True)
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, separators=(",", ":")))
    tmp.replace(f)


def merge(old, rows):
    """{chokepoint: {"dates": [...], field: [...]}} with the new rows put in by date (a new row wins over a saved one)."""
    by = {}
    for name, s in (old or {}).items():
        d = by.setdefault(name, {})
        for i, day in enumerate(s["dates"]):
            d[day] = [s[k][i] for k in FIELDS]
    for r in rows:
        by.setdefault(r["portname"], {})[r["date"]] = [r.get(k) for k in FIELDS]
    out = {}
    for name, d in by.items():
        days = sorted(d)
        out[name] = {"dates": days, **{k: [d[x][i] for x in days] for i, k in enumerate(FIELDS)}}
    return out


def update_transits(root=None):
    old = load("transiti.json", root)
    last = max((s["dates"][-1] for s in (old or {}).values() if s["dates"]), default=None)
    where = "1=1" if not last else f"date >= DATE '{(date.fromisoformat(last) - timedelta(days=REREAD_DAYS)).isoformat()}'"
    rows = MP.query(SERVICE, where, "date,portname," + ",".join(FIELDS), "date")
    data = merge(old, rows)
    save("transiti.json", data, root)
    return len(rows), max((s["dates"][-1] for s in data.values()), default=None)


def parse_gscpi(raw):
    from . import xls
    cells = next(iter(xls.sheets(raw).values()))
    out = []
    for r in range(max(r for r, _ in cells) + 1):
        d, v = cells.get((r, 0)), cells.get((r, 1))
        if isinstance(d, str) and isinstance(v, (int, float)):
            try:
                out.append([datetime.strptime(d.strip(), "%d-%b-%Y").date().isoformat()[:7], round(v, 3)])
            except ValueError:
                pass
    return out


def update_gscpi(root=None):
    raw = urllib.request.urlopen(urllib.request.Request(GSCPI_URL, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read()
    rows = parse_gscpi(raw)
    if len(rows) < 300:
        raise RuntimeError(f"GSCPI: only {len(rows)} months read")
    save("gscpi.json", {"at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "months": rows}, root)
    return rows[-1]


def mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def summary(s, i=None):
    """For one chokepoint at day index i (the last by default): ships a day over 7 days, over the 90 days that end a week before,
    and over the same 7 days a year before."""
    i = len(s["dates"]) - 1 if i is None else i
    n = s["n_total"]
    week, base = mean(n[max(0, i - 6):i + 1]), mean(n[max(0, i - 97):max(0, i - 7)])
    day = date.fromisoformat(s["dates"][i])
    ago = s["dates"].index((day - timedelta(days=364)).isoformat()) if (day - timedelta(days=364)).isoformat() in s["dates"] else None
    year = mean(n[ago - 6:ago + 1]) if ago and ago >= 6 else None
    ratio = lambda a, b: round(a / b - 1, 4) if a is not None and b else None
    return {"week": week, "base": base, "year": year, "vs_base": ratio(week, base), "vs_year": ratio(week, year)}


def view(root=None, days=365):
    """What the map tab shows: each chokepoint's last week against its recent level and a year before, its last year by week,
    and the GSCPI by month for ten years."""
    tr, g = load("transiti.json", root), load("gscpi.json", root)
    out = {"chokepoints": [], "gscpi": None, "last": None}
    if tr:
        for name, s in tr.items():
            if not s["dates"]:
                continue
            sm = summary(s)
            n = s["n_total"][-days:]
            weekly = [round(mean(n[k:k + 7]), 1) for k in range(len(n) % 7, len(n), 7)]
            mix = {k: round(mean(s[k][-7:]) or 0, 1) for k in ("n_tanker", "n_container", "n_dry_bulk")}
            out["chokepoints"].append({"name": name, "last": s["dates"][-1], **{k: (round(v, 1) if isinstance(v, float) and k in ("week", "base", "year") else v) for k, v in sm.items()},
                                       "weekly": weekly, "mix": mix, "shown": name in SHOWN})
        out["chokepoints"].sort(key=lambda c: -(c["base"] or 0))
        out["last"] = max(c["last"] for c in out["chokepoints"]) if out["chokepoints"] else None
    if g:
        m = g["months"][-120:]
        out["gscpi"] = {"months": [x[0] for x in m], "values": [x[1] for x in m], "at": g["at"]}
    return out


def aggiorna(root=None):
    res = {}
    for k, fn in (("transiti", update_transits), ("gscpi", update_gscpi)):
        try:
            res[k] = fn(root)
        except Exception as e:  # one source down must not stop the other
            res[k] = f"errore: {type(e).__name__}: {e}"
    return res


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "aggiorna"
    if cmd == "aggiorna":
        print(datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M"), json.dumps(aggiorna(), default=str), flush=True)
    elif cmd == "vista":
        v = view()
        for c in v["chokepoints"]:
            print(f'{c["name"][:24]:24} {c["last"]} 7g {c["week"]} base {c["base"]} vs base {c["vs_base"]} vs anno {c["vs_year"]}')
        print("gscpi", v["gscpi"] and v["gscpi"]["values"][-3:])
