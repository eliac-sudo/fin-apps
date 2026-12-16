"""The statistical literature behind the reviewer (config/letteratura_revisore.json) and its one rule: nothing is quoted that isn't in the text.

    python -m bzd.revisore_lit check    # every quote must be found, word for word, in the paper's text in data/literature/revisore/txt
    python -m bzd.revisore_lit docs     # write docs/letteratura/revisore/CATALOGO.md from the config

Metadata come from OpenAlex, Crossref or arXiv, never from memory. The full texts stay in data/ (the repository is public and the
papers aren't ours to republish); the repository keeps titles, links and short quotes. The paid reviewer (later) will use the same
check on every sentence it cites, so a quote that isn't in a text never reaches a report.
"""
import json, re, sys, unicodedata
from pathlib import Path

from .recorder import BASE

CONFIG = BASE / "config" / "letteratura_revisore.json"
TEXTS = BASE / "data" / "literature" / "revisore" / "txt"
DOC = BASE / "docs" / "letteratura" / "revisore" / "CATALOGO.md"


def squash(s):
    """Letters and digits only, lower case, after Unicode folding: PDF text breaks lines, hyphenates words and uses ligatures (ﬁ),
    so a quote is compared on what is left once those are gone."""
    s = unicodedata.normalize("NFKC", s).lower()
    return re.sub(r"[^0-9a-zαβγδ]", "", s)


def load(path=CONFIG):
    return json.loads(Path(path).read_text())["works"]


def found(quote, text):
    return squash(quote) in squash(text)


def check(works=None, texts=TEXTS):
    """The quotes that can't be found. Each item: (key, quote, reason)."""
    bad = []
    for w in works if works is not None else load():
        for q in w["quotes"]:
            f = Path(texts) / f"{w['key']}.txt"
            if not f.exists():
                bad.append((w["key"], q["text"], "testo mancante"))
            elif not found(q["text"], f.read_text(errors="replace")):
                bad.append((w["key"], q["text"], "citazione non trovata"))
    return bad


def cite(w):
    who = w["authors"]
    names = ", ".join(a.split()[-1] for a in who[:3]) + (" e altri" if len(who) > 3 else "")
    link = w.get("doi") or (f"https://arxiv.org/abs/{w['arxiv']}" if w.get("arxiv") else w.get("openalex"))
    return f"{names} ({w['year']}), *{w['title']}*, {w['venue']}" + (f". {link}" if link else "")


def markdown(works):
    read = sum(w["read"] == "testo completo" for w in works)
    out = ["# Letteratura statistica per il revisore", "",
           f"{len(works)} lavori, ognuno controllato su OpenAlex, Crossref o arXiv (titolo, autori, anno, rivista, DOI). "
           f"{read} letti nel testo completo; gli altri solo nell'abstract o nella scheda, perché il testo è a pagamento o il sito blocca i programmi "
           "(SSRN, NBER, Wiley): per quelli non citiamo frasi. Le citazioni qui sotto sono controllate parola per parola sul testo con "
           "`python -m bzd.revisore_lit check`. I testi stanno in `data/literature/revisore/`, fuori dal repository.", "",
           "Il progetto del revisore che ne esce è in [PROGETTO.md](PROGETTO.md).", ""]
    theme = None
    for w in works:
        if w["theme"] != theme:
            theme = w["theme"]
            out += [f"## {theme}", ""]
        out.append(f"- {cite(w)}. Letto: {w['read']}.")
        for q in w["quotes"]:
            out.append(f"  - «{q['text']}» → {q['use']}")
    return "\n".join(out) + "\n"


def main(argv):
    cmd = argv[0] if argv else "check"
    if cmd == "check":
        bad = check()
        for k, q, why in bad:
            print(f"{k}: {why}: {q[:80]}")
        n = sum(len(w["quotes"]) for w in load())
        print(f"{n - len(bad)} di {n} citazioni trovate nel testo")
        return 1 if bad else 0
    if cmd == "docs":
        DOC.parent.mkdir(parents=True, exist_ok=True)
        DOC.write_text(markdown(load()))
        print(DOC)
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
