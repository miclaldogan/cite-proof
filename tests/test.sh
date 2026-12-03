#!/bin/sh
# Synthetic end-to-end test with deliberately planted faults.
set -eu
S="$(cd "$(dirname "$0")/.." && pwd)/scripts/citeproof.py"; D=$(mktemp -d); cd "$D"
uv run -q --with pymupdf python - <<'P'
import pymupdf, json, copy
def pdf(n, t):
    d=pymupdf.open(); p=d.new_page(); assert p.insert_textbox((50,50,540,800),t,fontsize=11)>0; d.save(n)
pdf('src.pdf','We measured forty two robots during the spring campaign and found that careful calibration reduced the mean joint error by twelve percent in laboratory conditions only. Field trials were not performed in this work. '+'The apparatus was documented in an appendix with photographs and wiring notes for later readers. '*4)
pdf('ms.pdf','Smith (2020) reported lower joint error after calibration. We measured forty two robots during the spring campaign and found that careful calibration reduced errors. '
 'Forty two robots in spring showed careful calibration reduced mean joint error twelve percent laboratory conditions. '
 'As they write, "Field trials were not performed in this work" (Smith, 2020). Our own design uses a different gripper and a new controller altogether.')
A={"manuscript":"ms.pdf","sources":{"S":{"file":"src.pdf"}},"units":[{"id":"C1","start":"Smith (2020) reported","end":"after calibration","verdict":"SUPPORTED","note":"n","evidence":[{"source":"S","page":1,"start":"calibration reduced the mean","end":"twelve percent"}]}]}
def w(n,f=lambda x:None): x=copy.deepcopy(A); f(x); json.dump(x,open(n,'w'))
w('good.json')
w('fake.json',lambda x:x['units'][0]['evidence'][0].update(start='calibration reduced error by ninety percent',end=None))
w('noev.json',lambda x:x['units'][0].update(evidence=[]))
w('page.json',lambda x:x['units'][0]['evidence'][0].update(page=2))
P
R="uv run -q $S"
$R check good.json >/dev/null && echo "ok valid audit passes"
for f in fake noev page; do if $R check $f.json >/dev/null; then echo "MISSED $f"; exit 1; else echo "ok rejects $f"; fi; done
if $R report fake.json >/dev/null 2>&1; then echo "MISSED report"; exit 1; else echo "ok no report from fake quote"; fi
$R report good.json >/dev/null && echo "ok report"
$R overlap good.json > o.txt; cat o.txt
grep -q "COPIED_RUN" o.txt && echo "ok copied run"; grep -q "CLOSE_PARAPHRASE" o.txt && echo "ok close paraphrase"
if grep -q "COPIED_RUN.*Field trials" o.txt; then echo "MISSED: quoted text flagged"; exit 1; else echo "ok quoted text left alone"; fi
if grep -q "different gripper" o.txt; then echo "MISSED: own text flagged"; exit 1; fi
echo PASS
