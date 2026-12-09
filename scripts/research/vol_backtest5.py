"""Fifth pass, pre-registered as v13 (docs/PREREGISTRAZIONE_v13.md): does DH2m earn differently in the week after a BTC crash beyond 3 sigma?

    .venv/bin/python scripts/research/vol_backtest5.py DIR --confirm     # DIR holds BTC/*.json.gz, px0800.json, funding_1h.json

    .venv/bin/python scripts/research/vol_backtest5.py DIR resoconto     # rewrite docs/V13_STORICO.md from the saved results

Writes config/validation_v13_storico.json and docs/V13_STORICO.md, once.
"""
import hashlib, json, sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(ROOT))
import vol_backtest2 as T2
from vol_backtest3 import gap
from bzd import v12

CONFIG, DOC = ROOT / "config" / "setups_v13.json", ROOT / "docs" / "PREREGISTRAZIONE_v13.md"
RESULTS, REPORT = ROOT / "config" / "validation_v13_storico.json", ROOT / "docs" / "V13_STORICO.md"
VARIANT = "DH2m strangle 25Δ coperto, maker"


def zscores():
    d = v12.daily("BTC", "2026-12-08")
    r = np.log(d.close).diff()
    return r / r.rolling(30).std().shift(1)


def after_crash(t0, z, k):
    m = pd.Timestamp(t0).tz_convert("UTC").normalize() if pd.Timestamp(t0).tzinfo else pd.Timestamp(t0, tz="UTC").normalize()
    w = z[(z.index >= m - pd.Timedelta(days=7)) & (z.index < m)]
    return bool((w < -k).any())


def stats_of(x):
    x = np.sort(np.array(x))
    return {"n": int(len(x)), "mean": float(x.mean()), "worst": float(x[0]), "worst5": float(x[: max(1, int(round(len(x) * .05)))].mean()), "hit_rate": float((x > 0).mean())}


def compare(rows, z, k):
    a = [r["pnl_n"] for r in rows if after_crash(r["t"], z, k)]
    b = [r["pnl_n"] for r in rows if not after_crash(r["t"], z, k)]
    return {"A": stats_of(a), "B": stats_of(b), "gap": float(np.mean(a) - np.mean(b)), "t": float(gap(a, b)),
            "A_years": pd.Series([pd.Timestamp(r["t"]).year for r in rows if after_crash(r["t"], z, k)]).value_counts().sort_index().to_dict()}


def pct(x, d=2):
    return f"{100 * x:+.{d}f}%".replace(".", ",").replace("-", "−")


def num(x):
    return f"{x:+.2f}".replace(".", ",").replace("-", "−")


def report(res):
    P, S = res["results"]["P"], res["secondary_2sigma"]
    L = ["# v13: lo strangle del bot dopo un crollo di BTC, sulla storia", "",
         f"Eseguito una volta sola il {res['run_at'][:10]} con `scripts/research/vol_backtest5.py --confirm`, sulla configurazione `config/setups_v13.json` (SHA-256 `{res['config_sha256']}`) fissata prima in `docs/PREREGISTRAZIONE_v13.md`.", "",
         f"Operazioni: {P['A']['n'] + P['B']['n']} entrate DH2m su BTC (strangle 25Δ venduto da maker ogni lunedì e coperto ogni giorno), in % del nozionale, con costi e funding.", "",
         "| | Entrate | Medio | Vinte | Peggiore | 5% peggiori |", "|---|---:|---:|---:|---:|---:|"]
    for name, g in (("A: crollo oltre 3σ nei 7 giorni prima", P["A"]), ("B: le altre", P["B"])):
        L.append(f"| {name} | {g['n']} | {pct(g['mean'])} | {pct(g['hit_rate'], 0).lstrip('+')} | {pct(g['worst'], 1)} | {pct(g['worst5'], 1)} |")
    L += ["", f"**Differenza A − B: {pct(P['gap'])}, t {num(P['t'])}.** Esito: {P['outcome']}.", "",
          f"Entrate di A per anno: {', '.join(f'{y}: {n}' for y, n in P['A_years'].items())}.", "",
          "## Descrittivo: con −2σ", "",
          f"A {S['A']['n']} entrate, {pct(S['A']['mean'])}; B {S['B']['n']}, {pct(S['B']['mean'])}; differenza {pct(S['gap'])}, t {num(S['t'])}.", "", "## Come leggerlo", "",
          "Le entrate dopo un crollo sono troppo poche per dire che rendono di più o di meno. Se una direzione c'è, è quella del filtro F3 del 24 novembre: "
          "chi vende volatilità è pagato di più proprio quando c'è paura. Il filtro «dopo un crollo non vendere», suggerito da v12, non ha appoggio: il bot continua a vendere ogni settimana."]
    return "\n".join(L) + "\n"


def main():
    if "resoconto" in sys.argv:
        REPORT.write_text(report(json.loads(RESULTS.read_text())))
        return
    if "--confirm" not in sys.argv:
        raise SystemExit("aggiungi --confirm: il test si fa una volta sola")
    h = hashlib.sha256(CONFIG.read_bytes()).hexdigest()
    if h not in DOC.read_text():
        raise SystemExit("lo SHA della configurazione non è nella pre-registrazione: niente test")
    if RESULTS.exists():
        raise SystemExit("v13 è già stato eseguito: si fa una volta sola")
    rows = sorted([t for t in T2.run("BTC") if t["v"] == VARIANT], key=lambda t: t["t"])
    z = zscores()
    P = compare(rows, z, 3)
    P["outcome"] = ("dopo un crollo conviene stare fermi (candidata)" if P["t"] <= -2 else
                    "dopo un crollo si vende meglio (candidata)" if P["t"] >= 2 else "nessuna differenza: il bot resta com'è")
    res = {"config_sha256": h, "run_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "results": {"P": P}, "secondary_2sigma": compare(rows, z, 2)}
    RESULTS.write_text(json.dumps(res, indent=1, ensure_ascii=False, default=str))
    REPORT.write_text(report(res))
    print(report(res))


if __name__ == "__main__":
    main()
