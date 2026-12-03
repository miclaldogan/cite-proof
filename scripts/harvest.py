# /// script
# requires-python = ">=3.10"
# ///
"""Build a private corpus from what YOU typed into Claude Code (~/.claude/history.jsonl).
Keeps typed prose only: drops pasted blocks, code, commands, duplicates; redacts secrets. Nothing is uploaded.
Review the output before use: text you typed by retyping someone else's words cannot be detected."""
import argparse, collections, json, os, re, sys
from pathlib import Path

ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument("--history", default=str(Path.home() / ".claude/history.jsonl"))
ap.add_argument("--lang", choices=["tr", "en"], required=True)
ap.add_argument("--out", required=True, help="private folder, outside any repository")
ap.add_argument("--max-words", type=int, default=250, help="longer messages are usually pasted documents")
a = ap.parse_args()
out = Path(a.out); out.mkdir(parents=True, exist_ok=True); os.chmod(out, 0o700)
TR = set("bir bu ve için ile de da ne mi ama gibi daha çok şu olarak bana senin ben sen var yok şimdi bak nasıl olsun".split())
EN = set("the a to and of is it i you that in for we this my be with can do not are have".split())
R = [(r"\S*(?:hf_|sk-|ghp_|AIza|xox)[\w-]{8,}\S*", " "), (r"https?://\S+|www\.\S+", " "), (r"[\w.+-]+@[\w-]+\.\S+", " "),
     (r"(?:~|/home|/tmp|/usr|/etc)/\S*", " "), (r"\[(?:Pasted|Image|\.\.\.Truncated)[^\]]*\]", " "), (r"<pasted_content.*?(?:</pasted_content>|$)", " "), (r"```.*?(?:```|$)", " "),
     (r"(?i)\b(?:sudo|parola\w*|şifre\w*|password|passwd|pass)\b.{0,40}?\d{3,}\S*", " "), (r"\b\d{4,}\b", " "), (r"\b[A-Za-z0-9_-]{25,}\b", " ")]
drop, seen, keep, first = collections.Counter(), set(), [], {}
for l in open(a.history, errors="ignore"):
    try: t = json.loads(l)["display"]
    except Exception: continue
    if not isinstance(t, str) or t.lstrip()[:1] in "/!#": drop["command"] += 1; continue
    if re.search(r"(?i)parola|şifre|password|sudo|api.?key|token", t): drop["may hold a secret"] += 1; continue
    if len(re.findall(r"(?m)^\s*(?:[-*•❯]|\d+[.)]|#+)\s", t)) >= 2 or t.count("\n") > 6 or re.search(r"[{};]\s*$|^\s*(?:def|import|const) ", t, re.M): drop["looks pasted or code"] += 1; continue
    for rx, s in R: t = re.sub(rx, s, t, flags=re.S)
    t = re.sub(r"\s+", " ", t).strip(); w = re.findall(r"\w+", t.lower())
    if len(w) < 6: drop["too short"] += 1; continue
    if len(w) > a.max_words: drop["too long"] += 1; continue
    x, y = sum(i in TR for i in w), sum(i in EN for i in w)
    if ("tr" if x + 2 * bool(re.search("[ğşı]", t)) > y else "en") != a.lang: drop["other language"] += 1; continue
    k = " ".join(w)
    p = " ".join(w[:12])      # same opening = resent or edited message: keep the longer one
    if k in seen: drop["duplicate"] += 1; continue
    seen.add(k)
    if len(w) >= 12 and p in first:
        drop["duplicate"] += 1
        if len(t) > len(keep[first[p]]): keep[first[p]] = t
        continue
    if len(w) >= 12: first[p] = len(keep)
    keep.append(t)
f = out / f"corpus_{a.lang}.txt"; f.write_text("\n".join(keep)); os.chmod(f, 0o600)
print(len(keep), "messages,", sum(len(t.split()) for t in keep), "words ->", f, "\ndropped", dict(drop))
