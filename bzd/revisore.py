"""Statistical reviewer, level 1: free checks in code on every frozen historical result (config/validation_*.json).

    python -m bzd.revisore            # writes data/revisore/registro.json and docs/REVISIONE.md, prints the summary

What it does, and where each rule comes from (docs/letteratura/revisore/PROGETTO.md, CATALOGO.md):
- a register of every hypothesis the programme tested, confirmatory and descriptive, so the number of tries is counted (Arnott, Harvey and
  Markowitz 2019: "keep track of what is tried");
- Holm at 5% and Benjamini-Hochberg-Yekutieli at 1% over all confirmatory hypotheses of the programme together, not inside each test
  (Harvey, Liu and Zhu 2016);
- the t > 3 hurdle (Harvey, Liu and Zhu 2016);
- the minimum Bayes factor exp(-Z²/2) and the probability that the null is true at prior odds 1:1 and 4:1 (Harvey 2017);
- each p-value recomputed from its t and sample size, as statcheck does (Nuijten et al. 2016);
- tests of the same idea on other venues counted as one family, not as separate confirmations.

It never changes a frozen verdict: it adds a second opinion, "regge", "con riserva" or "non più", with the reasons. Deflated Sharpe and
bootstrap need the trade-by-trade series, which the frozen files don't keep: that is step two.
"""
import json, math, re, sys
from datetime import datetime, timezone
from pathlib import Path

from scipy import stats

from .recorder import BASE

CONFIG = BASE / "config"
OUT = BASE / "data" / "revisore" / "registro.json"
DOC = BASE / "docs" / "REVISIONE.md"

ALPHA_HOLM, ALPHA_BHY, T_HURDLE = 0.05, 0.01, 3.0  # Harvey, Liu and Zhu (2016): "αw at 5% (Holm, FWER) and αd at 1% (BHY, FDR)"; t > 3.0
PRIOR_ODDS = (1, 4)  # null : alternative, both used in Harvey (2017), Table IV
# sub-results that are robustness views or descriptive cuts of a hypothesis, not hypotheses of their own
SKIP = {"excluded", "worst", "by_year", "by_pair", "by_quote", "by_kind", "by_chokepoint", "variants", "markets", "coins", "exit_only", "half",
        "events", "pairs"}
DESCRIPTIVE = {"score_link", "other_horizons", "exit_target_3R_descriptive", "exit_selected", "descriptive", "descriptive_h2", "secondary",
               "independence", "concentration", "reference_btc", "eth_minute", "XYZ100"}
HELD = {"supportata"}
# the same idea tried again on another venue or sample: one family, so three "holds" are one finding, not three
FAMILIES = {
    "short sulle nuove quotazioni": [r"^v19/", r"^v22/", r"^v23/", r"^v24/"],
    "momentum BYZ/SZT": [r"^v3/results/Z", r"^v4/", r"^v5/"],
    "copia dei trader Hyperliquid": [r"^v9/"],
}
N_KEYS = ("clusters", "months", "weeks", "n", "events", "trades")  # the unit the t-test ran on comes first


def _version(path):
    m = re.search(r"validation_(v\d+)", path.name)
    return m.group(1) if m else path.stem


def _walk(x, path, out, descriptive=False):
    if not isinstance(x, dict):
        return
    p, t = x.get("p"), x.get("t")
    has_verdict = "outcome" in x or "holds" in x
    if isinstance(p, (int, float)) or (isinstance(t, (int, float)) and has_verdict):
        out.append((path, x, descriptive or not has_verdict))
    for k, v in x.items():
        if k in SKIP:
            continue
        _walk(v, f"{path}/{k}", out, descriptive or k in DESCRIPTIVE)


def family(hid):
    for name, pats in FAMILIES.items():
        if any(re.search(p, hid) for p in pats):
            return name
    return hid.split("/")[0]


def collect(config=CONFIG):
    """Every tested hypothesis in the frozen result files, one row each."""
    rows = []
    for f in sorted(Path(config).glob("validation_*.json"), key=lambda f: int(re.search(r"v(\d+)", f.name).group(1))):
        d = json.loads(f.read_text())
        ver, found = _version(f), []
        _walk(d, "", found)
        verdict = d.get("verdict") or {}
        for path, x, desc in found:
            hid = ver + (path or "/main")
            if ver == "v26" and path == "/main":  # v26 keeps its verdict apart: H1 is this t-test, the theory needed H2 too
                desc, outcome = False, "supportata" if verdict.get("holds") else "non supportata"
            else:
                outcome = x.get("outcome") or ({True: "supportata", False: "non supportata"}.get(x.get("holds")))
            n_key = next((k for k in N_KEYS if isinstance(x.get(k), (int, float))), None)
            n = x.get(n_key) if n_key else None
            p, p_source = x.get("p"), "file"
            if not isinstance(p, (int, float)) and isinstance(x.get("t"), (int, float)):  # only t saved: one-sided p from t
                p, p_source = float((stats.t(n - 1) if n and n > 2 else stats.norm()).sf(x["t"])), "ricalcolato da t"
            rows.append({"id": hid, "version": ver, "family": family(hid), "kind": "descrittiva" if desc else "confermativa",
                         "p": p, "p_source": p_source, "t": x.get("t"), "n": n, "n_unit": n_key,
                         "outcome": outcome, "held": outcome in HELD, "name": x.get("name"),
                         "mean_net": x.get("mean_net") if isinstance(x.get("mean_net"), (int, float)) else None})
        if not found and verdict:  # a test judged by rules with no p-value (v25: profit and capital): still a try, still counted
            for k, v in verdict.items():
                if isinstance(v, bool) and k.startswith("H"):
                    rows.append({"id": f"{ver}/{k}", "version": ver, "family": family(f"{ver}/{k}"), "kind": "confermativa", "p": None,
                                 "p_source": None, "t": None, "n": None, "n_unit": None,
                                 "outcome": "supportata" if v else "non supportata", "held": v, "name": None})
    return rows


def holm(ps, alpha=ALPHA_HOLM):
    """Holm (1979) step-down: which of ps are rejected at family-wise level alpha."""
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    rejected, m = [False] * len(ps), len(ps)
    for rank, i in enumerate(order):
        if ps[i] > alpha / (m - rank):
            break
        rejected[i] = True
    return rejected


def bhy(ps, alpha=ALPHA_BHY):
    """Benjamini-Yekutieli (2001) step-up, valid under any dependence: threshold alpha*k / (m * sum 1/i)."""
    m = len(ps)
    c = sum(1 / i for i in range(1, m + 1))
    order = sorted(range(m), key=lambda i: ps[i])
    k_max = 0
    for rank, i in enumerate(order, start=1):
        if ps[i] <= alpha * rank / (m * c):
            k_max = rank
    rejected = [False] * m
    for i in order[:k_max]:
        rejected[i] = True
    return rejected


def z_of(row):
    """The test's z: its t when there is one, else the normal quantile of its one-sided p."""
    if isinstance(row["t"], (int, float)):
        return row["t"]
    if isinstance(row["p"], (int, float)) and 0 < row["p"] < 1:
        return float(stats.norm.isf(row["p"]))
    return None


def mbf(z):
    """Minimum Bayes factor, Harvey (2017): 'the MBF is simply exp(–Z2/2)'."""
    return math.exp(-z * z / 2)


def null_probability(m, odds):
    """Probability that the null is true after the data, with prior odds null:alternative = odds (Harvey 2017)."""
    return m * odds / (1 + m * odds)


def statcheck(row, rel=0.02, abs_tol=5e-4):
    """Recompute the p-value from t and n (Student t with n-1 df, or normal), one- or two-sided: 'ok', 'non torna' or None (can't check)."""
    p, t, n = row["p"], row["t"], row["n"]
    if row.get("p_source") != "file":
        return None
    if not all(isinstance(v, (int, float)) for v in (p, t, n)) or n < 3:
        return None
    cands = []
    for dist in (stats.t(n - 1), stats.norm()):
        cands += [dist.sf(t), dist.cdf(t), 2 * dist.sf(abs(t))]
    ok = any(abs(c - p) <= max(abs_tol, rel * p) for c in cands)
    return "ok" if ok else "non torna"


def review(rows):
    conf = [r for r in rows if r["kind"] == "confermativa" and isinstance(r["p"], (int, float))]
    ps = [r["p"] for r in conf]
    for r, h, b in zip(conf, holm(ps), bhy(ps)):
        r["holm_program"], r["bhy_program"] = h, b
    for r in rows:
        z = z_of(r)
        r["z"] = z
        r["mbf"] = mbf(z) if z is not None and z > 0 else None
        r["null_prob"] = {f"{o}:1": null_probability(r["mbf"], o) for o in PRIOR_ODDS} if r["mbf"] is not None else None
        r["statcheck"] = statcheck(r)
        r["review"], r["reasons"] = judge(r)
    held_by_family = {}
    for r in rows:
        if r["held"] and r["kind"] == "confermativa":
            held_by_family.setdefault(r["family"], []).append(r["id"])
    for r in rows:
        mates = held_by_family.get(r["family"], [])
        if r["held"] and r["kind"] == "confermativa" and len(mates) > 1:
            others = "un'altra conferma" if len(mates) == 2 else f"altre {len(mates) - 1} conferme"
            r["reasons"].append(f"stessa famiglia di {others} ({r['family']}): contano come una")
    return rows


def judge(r):
    """Second opinion on a confirmatory result that held. Nothing here changes the frozen verdict."""
    if r["kind"] != "confermativa":
        return "descrittiva", []
    if not r["held"]:
        return "non reggeva", []
    reasons = []
    if r.get("p") is None:
        return "non controllabile", ["nessun p-value nel file: verdetto da regole (es. utile e capitale), non da un test"]
    holm_ok, bhy_ok = r.get("holm_program"), r.get("bhy_program")
    t_ok = r["z"] is not None and r["z"] > T_HURDLE
    if not holm_ok:
        reasons.append("non passa Holm al 5% su tutto il programma")
    if not bhy_ok:
        reasons.append("non passa BHY all'1% su tutto il programma")
    if not t_ok:
        reasons.append(f"t {r['z']:.2f} sotto la soglia 3" if r["z"] is not None else "t non disponibile")
    if r["statcheck"] == "non torna":
        reasons.append("il p-value non torna con t e numero di casi")
    if r.get("mean_net") is not None and r["mean_net"] <= 0:
        reasons.append(f"netto dei costi negativo ({100 * r['mean_net']:+.2f}% medio): regge la statistica, non il guadagno")
    if r["null_prob"] and r["null_prob"]["4:1"] > 0.05:
        reasons.append(f"con probabilità a priori 4:1 contro, la probabilità che non ci sia effetto resta {100 * r['null_prob']['4:1']:.0f}%")
    net_ok = r.get("mean_net") is None or r["mean_net"] > 0
    if holm_ok and t_ok and r["statcheck"] != "non torna" and net_ok:
        return ("regge" if not reasons else "regge, con note"), reasons
    if holm_ok or bhy_ok:
        return "con riserva", reasons
    return "non più", reasons


def summary(rows):
    conf = [r for r in rows if r["kind"] == "confermativa"]
    held = [r for r in conf if r["held"]]
    return {"hypotheses": len(rows), "confirmatory": len(conf), "descriptive": len(rows) - len(conf),
            "with_p": sum(isinstance(r["p"], (int, float)) for r in conf), "held": len(held),
            "families_held": len({r["family"] for r in held}),
            "review": {k: sum(r["review"] == k for r in held) for k in ("regge", "regge, con note", "con riserva", "non più", "non controllabile")},
            "statcheck_bad": [r["id"] for r in rows if r["statcheck"] == "non torna"]}


def fmt_p(p):
    if p is None:
        return "–"
    return f"{p:.2g}" if p >= 0.001 else f"{p:.1e}"


def markdown(rows, s, now):
    held = [r for r in rows if r["held"] and r["kind"] == "confermativa"]
    out = ["# Revisione statistica dei test storici", "",
           f"Calcolata il {now:%d/%m/%Y} da `python -m bzd.revisore` (livello 1, nel codice, gratis). Le regole e le fonti sono in "
           "`docs/letteratura/revisore/PROGETTO.md`. Non cambia i verdetti congelati: dà un secondo parere.", "",
           "## In breve", "",
           f"- Ipotesi registrate: **{s['hypotheses']}** ({s['confirmatory']} confermative, {s['descriptive']} descrittive). "
           f"Sono le prove fatte dal programma: ogni prova in più alza la soglia per tutte.",
           f"- Confermative con un p-value: {s['with_p']}. Corrette insieme con Holm al 5% e Benjamini-Hochberg-Yekutieli all'1% "
           "(Harvey, Liu e Zhu 2016).",
           f"- Reggevano nei test: **{s['held']}**, in {s['families_held']} famiglie di idee diverse.",
           f"- Secondo parere: regge {s['review']['regge'] + s['review']['regge, con note']}, con riserva {s['review']['con riserva']}, "
           f"non più {s['review']['non più']}, non controllabile {s['review']['non controllabile']}.",
           "- p-value che non tornano con t e numero di casi: " + (", ".join(s["statcheck_bad"]) or "nessuno") + ".", "",
           "## I risultati che reggevano", "",
           "| Ipotesi | Famiglia | t (≈ z dal p) | p | Holm programma | BHY programma | P(nessun effetto) 1:1 / 4:1 | Parere | Perché |",
           "|---|---|---|---|---|---|---|---|---|"]
    for r in sorted(held, key=lambda r: (r["family"], r["id"])):
        npb = r["null_prob"]
        np_txt = f"{100 * npb['1:1']:.1f}% / {100 * npb['4:1']:.1f}%" if npb else "–"
        z_txt = "–" if r["z"] is None else f"{r['z']:.2f}" if isinstance(r["t"], (int, float)) else f"≈ {r['z']:.1f}"
        out.append(f"| {r['id']} | {r['family']} | {z_txt} | {fmt_p(r['p'])} | {'sì' if r.get('holm_program') else 'no'} | "
                   f"{'sì' if r.get('bhy_program') else 'no'} | {np_txt} | **{r['review']}** | {'; '.join(r['reasons']) or '–'} |"
                   if r["z"] is not None else
                   f"| {r['id']} | {r['family']} | – | {fmt_p(r['p'])} | – | – | – | **{r['review']}** | {'; '.join(r['reasons'])} |")
    out += ["", "«P(nessun effetto)» è il p-value «bayesiano» di Harvey (2017): con il fattore di Bayes minimo exp(−Z²/2), la probabilità "
            "che l'effetto non ci sia, partendo da pari probabilità (1:1) o da 4 a 1 contro. È un limite favorevole all'idea: il valore vero è più alto. "
            "«≈ z» vuol dire che il file non ha un t e lo z viene dal p (v9 usa correlazioni e mediane, non un t-test).", "",
            "Dove il file del test ha il guadagno netto dei costi, il revisore lo guarda: un risultato che perde dopo i costi non «regge» "
            "(v4 e O2 reggono come statistica, non come guadagno). Questo livello non sa se i casi sono davvero indipendenti "
            "(v9 conta 4.434 trader su periodi che si sovrappongono).", "",
            "## Passo due", "",
            "Sharpe deflazionato, bootstrap a blocchi e Newey-West servono le serie, che i file congelati non tengono: le ricostruisce "
            "`bzd/revisione_serie.py` con il codice dei test, senza toccare i verdetti. Risultati in `docs/REVISIONE_SERIE.md`.", "",
            "## Tutte le ipotesi confermative", "",
            "| Ipotesi | t | p | n | Esito nel test | Controllo p |", "|---|---|---|---|---|---|"]
    for r in rows:
        if r["kind"] != "confermativa":
            continue
        t = f"{r['t']:.2f}" if isinstance(r["t"], (int, float)) else "–"
        n = f"{r['n']:.0f} {r['n_unit']}" if r["n"] is not None else "–"
        out.append(f"| {r['id']} | {t} | {fmt_p(r['p'])} | {n} | {r['outcome'] or '–'} | {r['statcheck'] or '–'} |")
    return "\n".join(out) + "\n"


def run(config=CONFIG, out=OUT, doc=DOC, now=None):
    now = now or datetime.now(timezone.utc)
    rows = review(collect(config))
    s = summary(rows)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"run_at": now.isoformat(timespec="seconds"), "summary": s, "rows": rows}, indent=1, ensure_ascii=False))
    doc.write_text(markdown(rows, s, now))
    return rows, s


def main(argv):
    rows, s = run()
    print(json.dumps(s, indent=1, ensure_ascii=False))
    for r in rows:
        if r["held"] and r["kind"] == "confermativa":
            print(f"{r['id']:28} {r['review']:18} {'; '.join(r['reasons'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
