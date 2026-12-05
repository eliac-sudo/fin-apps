"""Stock trades of US House members, from the Clerk's free public disclosures (Periodic Transaction Reports, STOCK Act).

    python -m bzd.congress indice             the yearly indexes (who filed what, when)
    python -m bzd.congress scarica [ANNO...]  the electronically filed PTR PDFs, one a second, resumable
    python -m bzd.congress leggi              parse the PDFs into data/hist/congress/trades.csv

Only electronic filings (DocID starting with 2, about 75% of reports) carry text; paper filings are scanned images and are
left out. Each row: member, state/district, the date the report was filed (when the public could first see it), owner,
asset, ticker, asset type, transaction (P purchase, S sale, S (partial), E exchange), trade date, notification date and the
amount band. Amounts are bands ($1,001–$15,000 ...), never exact.
"""
import csv, io, re, sys, time, urllib.error, urllib.request, zipfile, xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path

import os

from .recorder import BASE

YEARS = range(2014, datetime.now().year + 1)
INDEX_URL = "https://disclosures-clerk.house.gov/public_disc/financial-pdfs/{y}FD.zip"
PDF_URL = "https://disclosures-clerk.house.gov/public_disc/ptr-pdfs/{y}/{d}.pdf"
UA = {"User-Agent": "bzd research (free public data)"}


def root():
    p = Path(os.environ.get("BZD_DATA", BASE / "data")) / "hist" / "congress"
    (p / "index").mkdir(parents=True, exist_ok=True)
    (p / "ptr").mkdir(parents=True, exist_ok=True)
    return p


def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return r.read()


def index(years=YEARS, refresh_current=True):
    """All PTR filings: {doc_id, year, last, first, state, filed}. The current year's index is downloaded again."""
    out = []
    for y in years:
        p = root() / "index" / f"{y}FD.zip"
        if not p.exists() or (refresh_current and y == datetime.now().year):
            p.write_bytes(fetch(INDEX_URL.format(y=y)))
            time.sleep(1)
        x = ET.fromstring(zipfile.ZipFile(p).read(f"{y}FD.xml"))
        for m in x.iter("Member"):
            if (m.findtext("FilingType") or "") != "P":
                continue
            out.append({"doc_id": m.findtext("DocID"), "year": y, "last": m.findtext("Last"), "first": m.findtext("First"),
                        "state": m.findtext("StateDst"), "filed": datetime.strptime(m.findtext("FilingDate"), "%m/%d/%Y").strftime("%Y-%m-%d")})
    return out


def electronic(rows):
    return [r for r in rows if (r["doc_id"] or "").startswith("2")]


def download(years=YEARS, log=print, workers=4, gap=1.0):
    """Several at a time (the Clerk's server takes seconds per file), each worker pausing between files. A partial file is never left."""
    from concurrent.futures import ThreadPoolExecutor
    rows = electronic(index(years))
    todo = [r for r in rows if not (root() / "ptr" / f"{r['doc_id']}.pdf").exists()]
    log(f"{len(rows)} rapporti elettronici, {len(todo)} da scaricare", flush=True)

    def one(r):
        p = root() / "ptr" / f"{r['doc_id']}.pdf"
        try:
            data = fetch(PDF_URL.format(y=r["year"], d=r["doc_id"]))
            tmp = p.with_suffix(".part")
            tmp.write_bytes(data)
            tmp.rename(p)
        except (urllib.error.URLError, OSError) as e:
            log(f"{r['doc_id']}: {e}", flush=True)
        time.sleep(gap)

    with ThreadPoolExecutor(workers) as ex:
        for k, _ in enumerate(ex.map(one, todo)):
            if k % 250 == 0:
                log(f"{k}/{len(todo)}", flush=True)


# ---- parsing

# One pattern for both layouts, on the text upper-cased and on one line: the older reports (2014–) print in small caps that
# pypdf reads as mixed case ("(gIMO) s") and carry no asset-type code; the newer ones have "[ST]", "[OP]".
ROW = re.compile(r"\(([A-Z][A-Z0-9.\- ]{0,9})\)\s*(?:\[([A-Z]{2})\])?\s*(P|S \(PARTIAL\)|S|E)\s+(\d{1,2}/\d{1,2}/\d{4})\s+(\d{1,2}/\d{1,2}/\d{4})\s+(\$[\d,]+(?:\s*-\s*\$[\d,]+)?|OVER \$[\d,]+)")
OWNER = re.compile(r"\b(SP|JT|DC)\b")
NOISE = re.compile(r"F\s*ILING\s*S\s*TATUS\s*:\s*\w+|S\s*UBHOLDING\s*O\s*F\s*:.*|L\s*OCATION\s*:.*|D\s*ESCRIPTION\s*:.*|^.*ID\s*OWNER\s*ASSET.*?\$200\?|^.*?AMOUNT")
DESC = re.compile(r"\bD\s*(?:ESCRIPTION)?\s*:\s*(.{0,200})")  # newer reports lose the letters: "D          : Purchased..."


def text_of(path):
    from pypdf import PdfReader
    try:
        return "\n".join(pg.extract_text() or "" for pg in PdfReader(path).pages)
    except Exception:
        return ""


def band(s):
    nums = [int(x.replace(",", "")) for x in re.findall(r"\$([\d,]+)", s)]
    return (nums[0], nums[1] if len(nums) > 1 else None)


def day(s):
    return datetime.strptime(s, "%m/%d/%Y").strftime("%Y-%m-%d")


def parse(text):
    """The transactions with a ticker in one report. Options keep their description, to read call/put later."""
    t = re.sub(r"\s+", " ", text.upper())
    out, prev = [], 0
    ms = list(ROW.finditer(t))
    for i, m in enumerate(ms):
        ticker, kind, tx, d_trade, d_note, amount = m.groups()
        ticker = ticker.replace(" ", "")
        if len(ticker) > 6:
            prev = m.end()
            continue
        head = t[prev:m.start()]
        own = list(OWNER.finditer(head))
        owner = own[-1].group(1) if own else "self"
        asset = head[own[-1].end():] if own else head
        asset = NOISE.sub(" ", asset).strip(" :")[-120:].strip()
        tail = t[m.end(): ms[i + 1].start() if i + 1 < len(ms) else len(t)]
        dm = DESC.search(tail)
        lo, hi = band(amount)
        out.append({"owner": owner, "asset": asset, "ticker": ticker, "type": kind or "", "tx": tx.replace(" (PARTIAL)", "p"),
                    "trade_date": day(d_trade), "notified": day(d_note), "amount_lo": lo, "amount_hi": hi,
                    "description": dm.group(1).strip() if dm else ""})
        prev = m.end()
    return out


def read_all(log=print):
    rows = electronic(index(refresh_current=False))
    fields = ["doc_id", "year", "last", "first", "state", "filed", "owner", "asset", "ticker", "type", "tx", "trade_date", "notified", "amount_lo", "amount_hi", "description"]
    n_doc = n_empty = 0
    with open(root() / "trades.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in rows:
            p = root() / "ptr" / f"{r['doc_id']}.pdf"
            if not p.exists():
                continue
            n_doc += 1
            tr = parse(text_of(p))
            n_empty += not tr
            for t in tr:
                w.writerow({**r, **t})
    log(f"{n_doc} rapporti letti, {n_empty} senza operazioni riconosciute")


def main(argv):
    cmd = argv[0] if argv else ""
    if cmd == "indice":
        rows = index()
        print(len(rows), "rapporti,", len(electronic(rows)), "elettronici")
        return 0
    if cmd == "scarica":
        download([int(a) for a in argv[1:]] or YEARS)
        return 0
    if cmd == "leggi":
        read_all()
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
