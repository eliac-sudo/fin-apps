"""Download hourly funding since 2024-01-01 for the 25 Hyperliquid perps with the largest open interest today.

    python3 scripts/research/hl_funding_fetch.py OUT_DIR
"""
import json, time, urllib.request, sys, os
OUT = sys.argv[1]
def q(b):
    for k in range(6):
        try:
            r = urllib.request.Request("https://api.hyperliquid.xyz/info", json.dumps(b).encode(), {"Content-Type": "application/json"})
            return json.loads(urllib.request.urlopen(r, timeout=30).read())
        except Exception as e:
            time.sleep(10 * (k + 1))
    raise SystemExit("fallito")
meta, ctx = q({"type": "metaAndAssetCtxs"})
coins = sorted([(float(c["openInterest"]) * float(c["markPx"]), u["name"]) for u, c in zip(meta["universe"], ctx) if not u.get("isDelisted")], reverse=True)[:25]
for _, coin in coins:
    f = os.path.join(OUT, f"{coin}.json")
    if os.path.exists(f): continue
    rows, s = [], 1704067200000
    while True:
        x = q({"type": "fundingHistory", "coin": coin, "startTime": s})
        if not x: break
        rows += [(k["time"], float(k["fundingRate"]), float(k["premium"])) for k in x]
        if len(x) < 500: break
        s = x[-1]["time"] + 1
        time.sleep(2.2)
    json.dump(rows, open(f, "w"))
    print(coin, len(rows), flush=True)
