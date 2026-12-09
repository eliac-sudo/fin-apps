"""Esplorativo (9 dicembre 2026, non pre-registrato): carry sistematico sui perpetui Hyperliquid. Ogni settimana si tengono gli N con
funding più alto nei 7 giorni prima, short sul perpetuo coperto da spot, capitale = nozionale x 1,25, 0,2% a ogni cambio di moneta.

    .venv/bin/python scripts/research/hl_carry.py OUT_DIR      # OUT_DIR scritto da hl_funding_fetch.py
"""
import glob, json, os, sys, numpy as np, pandas as pd
D = sys.argv[1]; LEV = 1.25; COST = 0.002   # cambio di moneta: entrata+uscita, due gambe
F = {}
for f in glob.glob(os.path.join(D, "*.json")):
    r = json.load(open(f))
    if len(r) < 24 * 60: continue
    s = pd.Series([x[1] for x in r], index=pd.to_datetime([x[0] for x in r], unit="ms", utc=True).floor("h"))
    F[os.path.basename(f)[:-5]] = s.groupby(level=0).sum()
fund = pd.DataFrame(F).sort_index()
wk = fund.resample("W-THU", label="left", closed="left").sum(min_count=100)   # somma settimanale per moneta
print(f"monete {wk.shape[1]}, settimane {len(wk)} ({wk.index[0].date()} → {wk.index[-1].date()})")
wk = wk.iloc[:-1]
ann = lambda x: x.mean() * 52 / LEV * 100
# persistenza: correlazione di rango tra funding di una settimana e della successiva
rho = [wk.iloc[i].rank().corr(wk.iloc[i + 1].rank()) for i in range(len(wk) - 1) if wk.iloc[i].notna().sum() > 8]
print(f"persistenza (rango, settimana dopo): media {np.mean(rho):+.2f}")
print(f"\nfunding all'anno sul capitale, media 2024→oggi, per moneta (le prime 25 per OI di oggi):")
print("  " + "  ".join(f"{c} {ann(wk[c]):.0f}%" for c in wk.mean().sort_values(ascending=False).index))
def rotate(N, pool=None):
    prev, out, held = None, [], set()
    cols = pool or list(wk.columns)
    for i in range(1, len(wk)):
        last = wk.iloc[i - 1][cols].dropna()
        pick = set(last.sort_values(ascending=False).index[:N])
        cost = COST * len(pick ^ held) / (2 * N) if held else COST / 2
        r = wk.iloc[i][list(pick)].fillna(0).mean() / LEV - cost / LEV
        out.append(r); held = pick
    return pd.Series(out, index=wk.index[1:])
def show(name, r):
    y = r.groupby(r.index.year).apply(lambda x: x.mean() * 52 * 100)
    print(f"{name:34} {r.mean()*52*100:+6.1f}% l'anno | sett. peggiore {r.min()*100:+.2f}% | " + "  ".join(f"{k}:{v:+.0f}%" for k, v in y.items()))
print()
show("BTC sempre (sul capitale)", wk["BTC"].iloc[1:] / LEV - 0.002 / 52 / LEV)
if "HYPE" in wk: show("HYPE sempre", wk["HYPE"].dropna().iloc[1:] / LEV - 0.002 / 52 / LEV)
show("BTC + HYPE (margine di portafoglio)", rotate(2, ["BTC", "HYPE"]))
show("Tutte le 25, peso uguale", wk.iloc[1:].mean(axis=1) / LEV - 0.002 / 52 / LEV)
for N in (3, 5, 10): show(f"Le {N} con funding più alto", rotate(N))
