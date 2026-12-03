# /// script
# requires-python = ">=3.10"
# dependencies = ["pymupdf>=1.24"]
# ///
"""cite-proof: refs | fetch | check | overlap | report.  Run: uv run citeproof.py <cmd> -h"""
import argparse, difflib, html, json, re, sys, time, unicodedata, urllib.error, urllib.parse, urllib.request
from pathlib import Path
import pymupdf

UA = {"User-Agent": "cite-proof/0.1 (citation checker)"}
DOI = re.compile(r"10\.\d{4,9}/[^\s\"<>,;]+", re.I)
VERDICTS = ("SUPPORTED", "PARTIAL", "UNSUPPORTED", "ABSTRACT_ONLY", "NO_FULLTEXT")


# ---------- text ----------
def norm(s):
    s = unicodedata.normalize("NFKC", s).replace("İ", "i").replace("I", "i").replace("ı", "i").lower()
    s = unicodedata.normalize("NFKC", s)
    return "".join(c for c in s if c.isalnum())


class Doc:
    """PDF text layer where a passage is located letter by letter, ignoring spacing, case and hyphenation."""
    def __init__(self, path):
        self.doc = pymupdf.open(path)
        self.words, self.s, self.idx = [], "", []
        for p in self.doc:
            for w in p.get_text("words"):
                self.words.append((p.number, pymupdf.Rect(w[:4]), w[4], w[5], w[6]))
        chunks = []
        for i, w in enumerate(self.words):
            n = norm(w[2]); chunks.append(n); self.idx += [i] * len(n)
        self.s = "".join(chunks)

    def span(self, page):
        c = [k for k, i in enumerate(self.idx) if self.words[i][0] == page]
        return (c[0], c[-1] + 1) if c else (0, 0)

    def find(self, start, end=None, page=None, maxlen=4000):
        lo, hi = (0, len(self.s)) if page is None else self.span(page)
        ns = norm(start)
        if not ns: return None
        a = self.s.find(ns, lo, hi)
        if a < 0: return None
        b = a + len(ns)
        if end:
            ne = norm(end); e = self.s.find(ne, a, min(hi, a + maxlen))
            if not ne or e < 0: return None
            b = max(b, e + len(ne))
        return self.idx[a], self.idx[b - 1]

    def rects(self, r):
        out = []
        for pg, q, _, bl, ln in self.words[r[0]:r[1] + 1]:
            if out and out[-1][0] == (pg, bl, ln) and abs(q.y0 - out[-1][1].y0) < 3: out[-1][1] |= q
            else: out.append([(pg, bl, ln), pymupdf.Rect(q)])
        return [(k[0], q) for k, q in out]

    def text(self, r): return " ".join(w[2] for w in self.words[r[0]:r[1] + 1])
    def has_text(self): return len(self.s) > 400


def ref_start(d):
    """Word index where the reference list begins (last heading-like line), else end of document."""
    pat = {"references", "bibliography", "kaynaklar", "kaynakca", "kaynakça", "literaturecited", "workscited"}
    hit, i, W = None, 0, d.words
    while i < len(W):
        j = i
        while j < len(W) and W[j][0] == W[i][0] and W[j][3:] == W[i][3:]: j += 1
        if norm(re.sub(r"^\W*[\dIVX]*[.)]?\s*", "", " ".join(w[2] for w in W[i:j]))) in {norm(p) for p in pat}: hit = i
        i = j
    return hit if hit is not None else len(W)


# ---------- network ----------
def get(url, n=3):
    for k in range(n):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r: return r.read()
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503) and k < n - 1: time.sleep(2 ** (k + 1)); continue
            raise
        except (urllib.error.URLError, TimeoutError):
            if k == n - 1: raise
            time.sleep(1)


def getj(url):
    """Returns (json or None, state) where state is ok | missing | error: a network failure is never 'missing'."""
    try: return json.loads(get(url)), "ok"
    except urllib.error.HTTPError as e: return None, "missing" if e.code == 404 else "error"
    except Exception: return None, "error"


def clean(x):
    x = x.lower().rstrip(".,;:'\u201d\u2019")
    while x and x[-1] in ")]}" and x.count(x[-1]) > x.count({")": "(", "]": "[", "}": "{"}[x[-1]]): x = x[:-1].rstrip(".")
    return x


def cmd_refs(a):
    d = Doc(a.manuscript)
    tail = " ".join(w[2] for w in d.words[ref_start(d):]) or " ".join(w[2] for w in d.words)
    raw = "".join((p.get_text() for p in d.doc))
    found = {}   # doi as printed on one line -> same doi continued on the next line (tried only if the first is unknown)
    for m in DOI.finditer(raw):
        nx = re.match(r"\s*\n\s*(\S+)", raw[m.end():])
        found.setdefault(clean(m.group()), clean(m.group() + nx[1]) if nx else None)
    out = []
    mtxt = norm(tail)
    for doi, longer in found.items():
        if longer and getj("https://doi.org/api/handles/" + urllib.parse.quote(doi, safe="/"))[1] == "missing" \
           and getj("https://doi.org/api/handles/" + urllib.parse.quote(longer, safe="/"))[1] == "ok": doi = longer
        q = urllib.parse.quote(doi, safe="/")
        j, st = getj(f"https://api.crossref.org/works/{q}")
        title, year, upd, reg = "", None, [], "crossref"
        if j:
            m = j["message"]; title = (m.get("title") or [""])[0]
            year = (m.get("issued", {}).get("date-parts") or [[None]])[0][0]
            upd = [u.get("type") for u in m.get("updated-by", [])]
        elif st == "missing":
            j, st = getj(f"https://api.datacite.org/dois/{q}"); reg = "datacite"
            if j: x = j["data"]["attributes"]; title = x["titles"][0]["title"]; year = x.get("publicationYear")
        o, ost = getj(f"https://api.openalex.org/works/doi:{q}")
        title = re.sub(r"\s+", " ", re.sub("<[^>]+>", "", title)).strip()
        t = norm(re.sub(r"(?i)^(retracted|withdrawn)( article)?:\s*", "", title))
        status = {"missing": "DOI_NOT_REGISTERED", "error": "LOOKUP_FAILED"}.get(st, "OK")
        if status == "OK":
            if t and t[:60] not in mtxt: status = "TITLE_MISMATCH"
        retr = bool((o or {}).get("is_retracted")) or any(u in ("retraction", "withdrawal", "removal") for u in upd)
        checked = st == "ok" or ost == "ok"
        out.append(dict(doi=doi, title=title, year=year, registry=reg, status=status,
                        retracted=retr if checked else None, updates=upd))
        print(f"{status:19}{'RETRACTED ' if retr else ''}{doi}  {title[:70]}")
    Path(a.out).write_text(json.dumps(out, indent=1, ensure_ascii=False))
    print(len(out), "DOIs ->", a.out, "| entries without a DOI are NOT covered; check them by hand")


def cmd_fetch(a):
    """Open-access copies only. Never works around a paywall or a bot check."""
    dest = Path(a.dest); dest.mkdir(parents=True, exist_ok=True); todo = []
    for r in json.loads(Path(a.refs).read_text()):
        doi = r["doi"]; f = dest / (re.sub(r"[^a-z0-9.]+", "_", doi) + ".pdf")
        if f.exists(): r["file"] = f.name; print("have   ", doi); continue
        urls = []
        if m := re.match(r"10\.48550/arxiv\.(.+)", doi): urls.append(f"https://arxiv.org/pdf/{m[1]}")
        if m := re.match(r"10\.18653/v1/(.+)", doi): urls.append(f"https://aclanthology.org/{m[1]}.pdf")
        o, _ = getj("https://api.openalex.org/works/doi:" + urllib.parse.quote(doi, safe="/"))
        for l in (o or {}).get("locations") or []:
            if l.get("is_oa") and l.get("pdf_url"): urls.append(l["pdf_url"])
        ok = False
        for u in dict.fromkeys(urls):
            try: b = get(u, 1)
            except Exception: continue
            if b[:1024].lstrip()[:4] != b"%PDF": continue
            tmp = f.with_suffix(".part"); tmp.write_bytes(b)
            try:
                dd = Doc(str(tmp)); pg = [w for w in dd.words if w[0] < 4]
                head = norm(" ".join(w[2] for w in pg)); match = norm(r["title"])[:40] in head
            except Exception: tmp.unlink(); continue
            if not match: tmp.unlink(); print("wrong  ", doi, "title not in", u); continue
            tmp.rename(f); r.update(file=f.name, source_url=u); ok = True; print("fetched", doi); break
        if not ok: todo.append(r); print("MANUAL ", doi)
    Path(a.refs).write_text(json.dumps(_merge(a.refs, dest), indent=1, ensure_ascii=False))
    (dest / "MANUAL.md").write_text("# Download these yourself (library access or the author)\n" +
        "".join(f"- [ ] {r['title']} https://doi.org/{r['doi']}\n" for r in todo))
    print(len(todo), "need manual download ->", dest / "MANUAL.md")


def _merge(refs, dest):
    rs = json.loads(Path(refs).read_text())
    for r in rs:
        n = re.sub(r"[^a-z0-9.]+", "_", r["doi"]) + ".pdf"
        if (dest / n).exists(): r["file"] = n
    return rs


# ---------- audit ----------
class Audit:
    def __init__(self, path):
        self.path = Path(path).resolve(); self.a = json.loads(self.path.read_text()); self.base = self.path.parent
        self.ms = Doc(self.base / self.a["manuscript"]); self.docs = {}

    def src(self, k):
        if k not in self.docs:
            f = self.base / self.a["sources"][k]["file"]
            self.docs[k] = Doc(f)
        return self.docs[k]

    def resolve(self):
        errs, res, ids = [], [], set()
        for u in self.a["units"]:
            uid = u["id"]
            if uid in ids: errs.append(f"{uid}: duplicate id")
            ids.add(uid)
            if u["verdict"] not in VERDICTS: errs.append(f"{uid}: unknown verdict {u['verdict']}")
            r = self.ms.find(u["start"], u.get("end"))
            if not r: errs.append(f"{uid}: sentence not found in manuscript")
            ev = []
            for e in u.get("evidence", []):
                if e["source"] not in self.a["sources"]: errs.append(f"{uid}: unknown source {e['source']}"); continue
                try: d = self.src(e["source"])
                except Exception as x: errs.append(f"{uid}: cannot open {e['source']}: {x}"); continue
                q = d.find(e["start"], e.get("end"), e["page"] - 1)
                if not q:
                    w = d.find(e["start"], e.get("end"))
                    errs.append(f"{uid}: quote not on {e['source']} p.{e['page']}" + (f" (it is on p.{d.words[w[0]][0]+1})" if w else " and nowhere in the file") + f": {e['start'][:60]!r}")
                else: ev.append((e, d, q))
            if u["verdict"] in ("SUPPORTED", "PARTIAL", "ABSTRACT_ONLY") and not ev: errs.append(f"{uid}: {u['verdict']} without a located quote")
            if ev and max(q[1] - q[0] for _, _, q in ev) < 4: errs.append(f"{uid}: no evidence quote of 5+ words")
            if not u.get("note", "").strip(): errs.append(f"{uid}: missing note")
            res.append((u, r, ev))
        return errs, res


def cmd_check(a):
    A = Audit(a.audit); errs, res = A.resolve()
    for e in errs: print("FAIL", e)
    body = " ".join(w[2] for w in A.ms.words[:ref_start(A.ms)])
    n = {v: sum(u["verdict"] == v for u, _, _ in res) for v in VERDICTS}
    cites = len(re.findall(r"\((?:[^()]*?\D)?(?:19|20)\d\d[a-z]?(?:[^()]*)\)|\[\d+(?:\s*[,–-]\s*\d+)*\]", body))
    print(len(res), "units", n, f"| about {cites} citation markers in the body (compare: did you skip any?)")
    sys.exit(1 if errs else 0)


# ---------- too-close wording ----------
def toks(d, a=0, b=None):
    out = []
    for i, w in enumerate(d.words[a:b], a):
        n = norm(w[2])
        if n: out.append((n, i))
    return out


def cmd_overlap(a):
    A = Audit(a.audit); ms = A.ms; end = ref_start(ms); T = toks(ms, 0, end); N = a.run
    quoted, inq = set(), False
    for i, w in enumerate(ms.words[:end]):
        if re.match(r"[\"“«„]", w[2]): inq = i
        if inq is not False:
            if re.search(r"[\"”»][.,;:)]*$", w[2]) and (i > inq or len(w[2]) > 1):
                quoted.update(range(inq, i + 1)); inq = False
            elif i - inq > 80: inq = False        # unbalanced mark: never swallow the rest of the text
    hits = []
    for k in A.a["sources"]:
        try: d = A.src(k)
        except Exception as e: print("SKIP", k, e); continue
        if not d.has_text(): print("SKIP", k, "no text layer: OCR first, not checked"); continue
        S = toks(d, 0, ref_start(d)); g = {}
        for i in range(len(S) - N + 1): g.setdefault(tuple(x[0] for x in S[i:i + N]), []).append(i)
        i = 0
        while i <= len(T) - N:
            best = (0, 0)
            for s in g.get(tuple(x[0] for x in T[i:i + N]), []):
                L = N
                while i + L < len(T) and s + L < len(S) and T[i + L][0] == S[s + L][0]: L += 1
                best = max(best, (L, s))
            if best[0]:
                L, s = best; w0, w1 = T[i][1], T[i + L - 1][1]
                unq = [x for x in T[i:i + L] if x[1] not in quoted]
                if len(unq) >= N:
                    hits.append(dict(kind="COPIED_RUN", source=k, words=L, page=ms.words[w0][0] + 1,
                        source_page=d.words[S[s][1]][0] + 1, text=ms.text((w0, w1))))
                i += L
            else: i += 1
        # close paraphrase: same-language, most of a sentence's words in the same order in one source window
        vocab = {x[0] for x in S}; compared = samelang = 0
        for a0, b0 in sentences(T, ms):
            seg = [x[0] for x in T[a0:b0]]
            if len(seg) < 10 or sum(T[j][1] in quoted for j in range(a0, b0)) > len(seg) / 2: continue
            best = (0, 0); ss = set(seg)
            compared += 1
            if len(ss & vocab) / len(ss) < .6: continue
            samelang += 1
            W = int(len(seg) * 1.3)
            for s in range(0, max(1, len(S) - W), max(3, W // 5)):
                win = [x[0] for x in S[s:s + W]]
                if sum(x in set(win) for x in ss) / len(ss) < .55: continue
                m = sum(b.size for b in difflib.SequenceMatcher(None, seg, win, autojunk=False).get_matching_blocks())
                best = max(best, (m / len(seg), s))
            if best[0] >= a.paraphrase:
                if any(h["source"] == k and h["kind"] == "COPIED_RUN" and norm(h["text"]) in "".join(seg) and h["words"] > .8 * len(seg) for h in hits): continue
                s = best[1]
                hits.append(dict(kind="CLOSE_PARAPHRASE", source=k, ratio=round(best[0], 2), page=ms.words[T[a0][1]][0] + 1,
                    source_page=d.words[S[s][1]][0] + 1, text=ms.text((T[a0][1], T[b0 - 1][1])),
                    source_text=d.text((S[s][1], S[min(s + W, len(S)) - 1][1]))))
        if compared and samelang / compared < .1: print("OTHER LANGUAGE?", k, "shares almost no vocabulary with the manuscript: 0 flags here means nothing, compare by eye")
    Path(a.out).write_text(json.dumps(hits, indent=1, ensure_ascii=False))
    for h in hits: print(h["kind"], h["source"], "p.%d<-p.%d" % (h["page"], h["source_page"]), h.get("words") or h.get("ratio"), "|", h["text"][:110])
    print(len(hits), "flags. Only the listed sources were compared; translated copying is not detectable here.")


def sentences(T, d):
    a = 0
    for j, (n, i) in enumerate(T):
        w = d.words[i][2]
        if re.search(r"[.!?][\"”’)\]]*$", w) and not re.match(r"(?i)^\W*(vd|vb|et|al|e\.g|i\.e|fig|dr|cf|\w)\.\W*$", w):
            yield a, j + 1; a = j + 1
    if a < len(T): yield a, len(T)


# ---------- clickable report ----------
COL = {"SUPPORTED": (1, .92, .2), "PARTIAL": (1, .6, .1), "UNSUPPORTED": (1, .35, .35), "ABSTRACT_ONLY": (.6, .8, 1), "NO_FULLTEXT": (.8, .8, .8)}
CSS = "*{font-family:sans-serif} body{font-size:8.5pt;line-height:1.25} p{margin:0 0 3pt 0}"
E = html.escape


def cmd_report(a):
    A = Audit(a.audit); errs, res = A.resolve()
    if errs: print("\n".join("FAIL " + e for e in errs)); sys.exit("fix the audit first: no report from unverified quotes")
    bad = pymupdf.open(); bp = bad.new_page(width=900, height=4000)
    def height(w, h): return 4000 - bp.insert_htmlbox(pymupdf.Rect(0, 0, w, 4000), h, css=CSS)[0] + 4
    out = pymupdf.open(); out.insert_pdf(A.ms.doc); groups = {}
    for u, r, ev in res:
        for e, d, q in ev: groups.setdefault((e["source"], e["page"]), []).append((u, r, d, q))
    dest, back, P = {}, [], 240
    for (k, pg), L in groups.items():
        sp = L[0][2].doc[pg - 1]; w, h = sp.rect.width, sp.rect.height; y = 40; boxes = []
        uniq = {}
        for u, r, d, q in L: uniq.setdefault(u["id"], (u, r, []))[2].append((d, q))
        for u, r, qs in uniq.values():
            x = f"<p><b>{E(u['id'])} {u['verdict']}</b></p><p><b>Manuscript p.{A.ms.words[r[0]][0]+1}:</b> <i>{E(A.ms.text(r))}</i></p><p>{E(u['note'])}</p><p><b>&laquo; back</b></p>"
            hh = height(P - 20, x); boxes.append((u, r, qs, x, y, hh)); y += hh + 12
        page = out.new_page(width=w + P, height=max(h, y)); page.show_pdf_page(pymupdf.Rect(0, 0, w, h), L[0][2].doc, pg - 1)
        page.insert_htmlbox(pymupdf.Rect(w + 8, 6, w + P - 6, 36), f"<b>{E(k)}</b> PDF p.{pg}", css=CSS)
        for u, r, qs, x, y, hh in boxes:
            R = pymupdf.Rect(w + 10, y, w + P - 10, y + hh); page.insert_htmlbox(R, x, css=CSS); back.append((page.number, R, u["id"]))
            for d, q in qs:
                for _, rc in d.rects(q):
                    rc = rc * sp.rotation_matrix if sp.rotation else rc
                    page.draw_rect(rc, color=None, fill=COL[u["verdict"]], fill_opacity=.42)
                    dest.setdefault(u["id"], (page.number, max(0, rc.y0 - 40)))
    home = {}
    for u, r, ev in res:
        for j, (pg, rc) in enumerate(A.ms.rects(r)):
            out[pg].draw_rect(rc, color=None, fill=COL[u["verdict"]], fill_opacity=.42)
            if j == 0: home[u["id"]] = (pg, max(0, rc.y0 - 60)); out[pg].insert_text((8, rc.y1), u["id"], fontsize=7, color=(.6, 0, 0))
            if u["id"] in dest: out[pg].insert_link(dict(kind=1, **{"from": rc}, page=dest[u["id"]][0], to=pymupdf.Point(0, dest[u["id"]][1])))
    for p, R, uid in back: out[p].insert_link(dict(kind=1, **{"from": R}, page=home[uid][0], to=pymupdf.Point(0, home[uid][1])))
    out.set_toc([[1, "Manuscript", 1]] + [[1, f"{u['id']} {u['verdict']}", home[u["id"]][0] + 1] for u, _, _ in res])
    out.save(a.out, garbage=4, deflate=True)
    print(a.out, len(out), "pages |", len(res), "units |", sum(len(e) for _, _, e in res), "quotes located")


def main():
    ap = argparse.ArgumentParser(description=__doc__); s = ap.add_subparsers(required=True)
    p = s.add_parser("refs"); p.add_argument("manuscript"); p.add_argument("--out", default="refs.json"); p.set_defaults(f=cmd_refs)
    p = s.add_parser("fetch"); p.add_argument("refs"); p.add_argument("--dest", default="sources"); p.set_defaults(f=cmd_fetch)
    p = s.add_parser("check"); p.add_argument("audit"); p.set_defaults(f=cmd_check)
    p = s.add_parser("overlap"); p.add_argument("audit"); p.add_argument("--run", type=int, default=7); p.add_argument("--paraphrase", type=float, default=.65); p.add_argument("--out", default="overlap.json"); p.set_defaults(f=cmd_overlap)
    p = s.add_parser("report"); p.add_argument("audit"); p.add_argument("--out", default="citation_report.pdf"); p.set_defaults(f=cmd_report)
    a = ap.parse_args(); a.f(a)


if __name__ == "__main__": main()
