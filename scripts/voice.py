# /// script
# requires-python = ">=3.10"
# dependencies = ["pymupdf>=1.24"]
# ///
"""Author voice: profile | compare | guard | retain. Local only, nothing is uploaded."""
import argparse, collections, json, re, statistics as st, sys, zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
ABBR = r"\b(?:vd|vb|vs|et al|e\.g|i\.e|cf|fig|dr|prof|s|p|pp|no|bkz|örn|çev|ed|eds)\."
PHRASES = {"tr": ["bununla birlikte", "bu nedenle", "bu yüzden", "öte yandan", "sonuç olarak", "bunun yanında", "ancak", "fakat", "ama", "ayrıca", "dolayısıyla", "böylece", "örneğin", "çünkü", "oysa", "üstelik", "yani"],
           "en": ["in addition", "as a result", "for example", "on the other hand"] + "however therefore moreover furthermore thus hence although because but also instead indeed consequently additionally nevertheless while".split()}


def read(p):
    p = Path(p); x = p.suffix.lower()
    if x == ".docx":
        z = zipfile.ZipFile(p)
        if z.getinfo("word/document.xml").file_size > 50_000_000: sys.exit("document too large")
        root = ET.fromstring(z.read("word/document.xml"))
        return "\n".join("".join(t.text or "" for t in q.iter(W + "t")) for q in root.iter(W + "p"))
    if x == ".pdf":
        import pymupdf
        return "\n".join(b[4].replace("-\n", "").replace("\n", " ") for pg in pymupdf.open(p) for b in pg.get_text("blocks"))
    if x in (".txt", ".md", ".tex"): return p.read_text(encoding="utf-8-sig")
    sys.exit(f"unsupported file type {x}: use docx, pdf, txt, md or tex")


def sents(t):
    t = re.sub(ABBR, lambda m: m[0].replace(".", "\0"), t, flags=re.I)
    t = re.sub(r"(?<=\d)\.(?=\d)", "\0", t)
    out = [s.strip() for q in re.split(r"\n\s*\n|\n", t) for s in re.split(r"(?<=[.!?])[\"”’)\]]*\s+(?=[\"“(]?[A-ZÇĞİÖŞÜ0-9])", q)]
    return [s.replace("\0", ".") for s in out if len(re.findall(r"\w+", s)) >= 4]


def low(s): return s.replace("İ", "i").replace("I", "ı").lower() if re.search("[ğşıİ]", s) else s.lower()


def features(t):
    S = sents(t); words = re.findall(r"\w+", t); n = max(1, len(words)); L = [len(re.findall(r"\w+", s)) for s in S] or [0]
    lang = "tr" if len(re.findall("[ğşıİçöü]", t)) / max(1, len(t)) > .02 else "en"
    k = 1000 / n; l = low(t)
    f = dict(sentence_mean=st.mean(L), sentence_sd=st.pstdev(L), short_pct=100 * sum(x <= 10 for x in L) / len(L), long_pct=100 * sum(x >= 30 for x in L) / len(L),
             word_len=st.mean(map(len, words)) if words else 0)
    for name, rx in dict(commas=r",(?!\d)", semicolons=";", colons=":", dashes="[—–]", parens=r"\(", questions=r"\?").items(): f[name + "_per_1000"] = len(re.findall(rx, t)) * k
    if lang == "tr":
        f["passive_per_1000"] = len(re.findall(r"\b\w+(?:ıl|il|ul|ül|ın|in|un|ün)(?:mıştır|miştir|muştur|müştür|maktadır|mektedir|acaktır|ecektir|abilir|ebilir|dı|di|du|dü)\b", l)) * k
        f["first_person_per_1000"] = len(re.findall(r"\b(?:ben|biz|bence|bizim|\w+(?:dık|dik|duk|dük|ıyoruz|iyoruz|uyoruz|üyoruz))\b", l)) * k
    else:
        f["passive_per_1000"] = len(re.findall(r"\b(?:is|are|was|were|been|be|being)\s+(?:\w+ly\s+)?\w+(?:ed|en)\b", l)) * k
        f["first_person_per_1000"] = len(re.findall(r"\b(?:i|we|our|my|us)\b", l)) * k
    c = collections.Counter({p: len(re.findall(r"\b" + p + r"\b", l)) for p in PHRASES[lang]})
    return dict(language=lang, words=len(words), sentences=len(S), metrics={a: round(b, 2) for a, b in f.items()},
                connectives={a: round(b * k, 2) for a, b in c.most_common() if b})


def cmd_profile(a):
    t = "\n\n".join(read(p) for p in a.samples); f = features(t)
    if f["words"] < 300: sys.exit(f"{f['words']} words: too little to learn a voice (minimum 300, 1500+ recommended)")
    Path(a.out).write_text(json.dumps(f, indent=1, ensure_ascii=False)); print(json.dumps(f, indent=1, ensure_ascii=False))
    if f["words"] < 1500: print(f"WEAK SAMPLE: {f['words']} words; treat the numbers as hints")


def cmd_compare(a):
    v = json.loads(Path(a.profile).read_text()); d = features(read(a.draft))
    if v["language"] != d["language"]: print("WARNING: sample and draft are in different languages; numbers are not comparable")
    print(f"{'metric':24}{'author':>9}{'draft':>9}")
    for k, x in v["metrics"].items():
        y = d["metrics"][k]; far = abs(x - y) > max(.3 * abs(x), 1.5)
        print(f"{k:24}{x:9}{y:9}{'  <- differs' if far else ''}")
    print("author uses, draft does not:", [c for c in v["connectives"] if c not in d["connectives"]])
    print("draft uses, author does not:", [c for c in d["connectives"] if c not in v["connectives"]])
    print("These numbers describe habit. They are not an authorship or AI-detection score.")


CITE = r"\[\d+(?:\s*[,–-]\s*\d+)*\]|\\cite\w*\{[^}]+\}|\([^()]*\b(?:19|20)\d\d[a-z]?[^()]*\)|[A-ZÇĞİÖŞÜ][\w’'-]+(?:\s+(?:et al\.|vd\.|(?:and|ve|&)\s+[A-ZÇĞİÖŞÜ][\w’'-]+))?\s+\((?:19|20)\d\d[a-z]?\)"
NEG = r"\b(?:not|no|never|without|cannot|n't|değil\w*|yok\w*|hiçbir|olmadan)\b|n't\b|\b\w+(?:mamış|memiş|mamak|memek|maz|mez|madı|medi|mıyor|miyor|muyor|müyor|mayacak|meyecek)\w*"
HEDGE = r"\b(?:may|might|could|suggest\w*|appear\w*|likely|possibly|probably|often|some|partly|only|yalnızca|sadece|olası|muhtemel\w*|olabil\w+|\w+(?:abilir|ebilir)\w*|sıklıkla|bazı|kısmen|işaret et\w+|yaklaşık)\b"


def facts(t):
    q = [re.sub(r"\s+", " ", m).strip() for m in re.findall(r"[\"“«]([^\"”»\n]{8,})[\"”»]", t)]
    cites = [re.sub(r"\s+", " ", m) for m in re.findall(CITE, t)]
    return {"number": collections.Counter(re.sub(r"\s", "", m) for m in re.findall(r"[%<>≥≤±]?\s?\d+(?:[.,]\d+)*\s?%?", t)),
            "citation": collections.Counter(cites), "quote": collections.Counter(q),
            "doi/url": collections.Counter(m.rstrip(".,;)") for m in re.findall(r"10\.\d{4,9}/\S+|https?://\S+", t))}


def cmd_guard(a):
    x, y = read(a.before), read(a.after); bad = 0
    for k, A in facts(x).items():
        B = facts(y)[k]
        for m, n in (A - B).items(): print(f"LOST {k}: {m!r} x{n}"); bad += 1
        for m, n in (B - A).items(): print(f"ADDED {k}: {m!r} x{n}"); bad += 1
    for name, rx in (("negation", NEG), ("hedge", HEDGE)):
        i, j = len(re.findall(rx, low(x))), len(re.findall(rx, low(y)))
        if i != j: print(f"REVIEW {name} words: {i} -> {j} (did a claim flip or get stronger?)")
    print("FAIL: facts changed" if bad else "ok: numbers, citations, quotes and links are unchanged (meaning still needs a human read)")
    sys.exit(1 if bad else 0)


def cmd_retain(a):
    """How much of the edited text is the author's own. Word stems (first 5 letters); rough by design."""
    import difflib
    stem = lambda t: [w[:5] for w in re.findall(r"\w+", low(t))]
    src, y = read(a.draft), read(a.edited); A, B = stem(src), stem(y); V = set(A)
    if not A or not B: sys.exit("empty text")
    print(f"author wrote {len(src)} characters" + (" (under 1500: short for a section)" if len(src) < 1500 else ""))
    print(f"shared word stems {100 * sum(w in V for w in B) / len(B):.0f}%   same order {100 * sum(b.size for b in difflib.SequenceMatcher(None, B, A, autojunk=False).get_matching_blocks()) / len(B):.0f}%")
    for s in sents(y):
        k = stem(s); p = sum(w in V for w in k) / len(k)
        if p < a.floor: print(f"ASK {p * 100:.0f}% : {s[:140]}")
    print("ASK = mostly not the author's words: confirm with the author or cut. Not an authorship or AI-detection score.")


ap = argparse.ArgumentParser(description=__doc__); s = ap.add_subparsers(required=True)
p = s.add_parser("profile"); p.add_argument("samples", nargs="+"); p.add_argument("--out", default="voice.json"); p.set_defaults(f=cmd_profile)
p = s.add_parser("compare"); p.add_argument("profile"); p.add_argument("draft"); p.set_defaults(f=cmd_compare)
p = s.add_parser("guard"); p.add_argument("before"); p.add_argument("after"); p.set_defaults(f=cmd_guard)
p = s.add_parser("retain"); p.add_argument("draft"); p.add_argument("edited"); p.add_argument("--floor", type=float, default=.5); p.set_defaults(f=cmd_retain)
a = ap.parse_args(); a.f(a)
