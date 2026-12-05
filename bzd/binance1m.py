"""One-minute candles from Binance's free public archive (data.binance.vision), for intraday backtests (v10).

    python -m bzd.binance1m get [SYMBOL ...]     download the monthly files missing since START (resumable)

Saved as one compressed numpy file per symbol and month in data/hist/binance1m/: open time (seconds, UTC), open, high, low, close, volume.
Binance switched spot timestamps from milliseconds to microseconds in 2025; both are read.
"""
import io, os, sys, time, urllib.error, urllib.request, zipfile
from datetime import date
from pathlib import Path

import numpy as np

from .recorder import BASE

SYMBOLS = ["BTCUSDT", "ETHUSDT", "PAXGUSDT", "EURUSDT"]
START = date(2021, 1, 1)
URL = "https://data.binance.vision/data/spot/monthly/klines/{s}/1m/{s}-1m-{y}-{m:02d}.zip"


def root():
    p = Path(os.environ.get("BZD_DATA", BASE / "data")) / "hist" / "binance1m"
    p.mkdir(parents=True, exist_ok=True)
    return p


def months(until):
    y, m = START.year, START.month
    while (y, m) < (until.year, until.month):
        yield y, m
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)


def parse(raw):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        a = np.loadtxt(z.open(z.namelist()[0]), delimiter=",", usecols=range(6), ndmin=2)
    if a.size and not (a[0, 0] > 1e9):  # a header row would have been read as nan
        a = a[1:]
    t = a[:, 0]
    a[:, 0] = np.where(t > 1e14, t / 1e6, t / 1e3)
    return a


def get(symbols=SYMBOLS, today=None, log=print):
    today = today or date.today()
    for s in symbols:
        for y, m in months(today):
            p = root() / f"{s}_{y}-{m:02d}.npz"
            if p.exists():
                continue
            try:
                with urllib.request.urlopen(urllib.request.Request(URL.format(s=s, y=y, m=m), headers={"User-Agent": "bzd"}), timeout=120) as r:
                    a = parse(r.read())
            except urllib.error.HTTPError as e:
                log(f"{s} {y}-{m:02d}: http {e.code}")  # not listed yet that month
                continue
            np.savez_compressed(p, a=a)
            log(f"{s} {y}-{m:02d}: {len(a)} minuti")
            time.sleep(.3)


def load(symbol):
    """All saved minutes of a symbol, sorted, as an array [t, o, h, l, c, v]."""
    parts = [np.load(p)["a"] for p in sorted(root().glob(f"{symbol}_*.npz"))]
    a = np.concatenate(parts) if parts else np.empty((0, 6))
    return a[np.argsort(a[:, 0], kind="stable")]


def main(argv):
    if argv and argv[0] == "get":
        get(argv[1:] or SYMBOLS)
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
