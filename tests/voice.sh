#!/bin/sh
set -eu
V="$(cd "$(dirname "$0")/.." && pwd)/scripts/voice.py"; D=$(mktemp -d); cd "$D"
python3 - <<'P'
import zipfile
t=("Bu çalışmada ölçüm düzeneği kurulmuştur. Ancak ilk denemede sonuç beklenenden farklı çıkmıştır, çünkü sensör yanlış bağlanmıştır. "*25)
open('s.txt','w').write(t)
with zipfile.ZipFile('s.docx','w') as z: z.writestr('word/document.xml','<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>'+t+'</w:t></w:r></w:p></w:body></w:document>')
open('short.txt','w').write('Too short.')
b='Smith et al. (2020) reported that error may fall by 12.5% in 42 robots [3]. They wrote "field trials were not performed here" (Lee, 2019).'
open('a.txt','w').write(b)
open('style.txt','w').write('In 42 robots, Smith et al. (2020) reported that error may fall by 12.5% [3]. "field trials were not performed here", they wrote (Lee, 2019).')
open('num.txt','w').write(b.replace('12.5','15.5')); open('cite.txt','w').write(b.replace(' [3]','')); open('quote.txt','w').write(b.replace('performed here','done here'))
open('hedge.txt','w').write(b.replace('may fall','falls'))
P
R="uv run -q $V"
$R profile s.txt --out v.json | grep -q '"language": "tr"' && echo "ok turkish txt"
$R profile s.docx --out v2.json >/dev/null && cmp v.json v2.json && echo "ok docx equals txt"
if $R profile short.txt 2>/dev/null; then exit 1; else echo "ok refuses tiny sample"; fi
$R compare v.json s.docx | grep -q "differs" && exit 1 || echo "ok same text does not differ"
$R guard a.txt style.txt >/dev/null && echo "ok restyle keeps facts"
for f in num cite quote; do if $R guard a.txt $f.txt >/dev/null; then echo "MISSED $f"; exit 1; else echo "ok guard catches $f"; fi; done
$R guard a.txt hedge.txt | grep -q "REVIEW hedge" && echo "ok guard flags lost hedge"
printf 'We opened every source and compared each sentence with the passage it cites because a real paper can still be cited for the wrong thing.' > d.txt
printf 'Every source was opened and each sentence was compared with the passage it cites, because a real paper can still be cited for the wrong thing. Furthermore, robust methodologies constitute fundamental pillars underpinning scholarly integrity worldwide.' > e.txt
$R retain d.txt e.txt > r.txt
grep -q "ASK.*robust methodologies" r.txt && echo "ok retain flags added sentence"
if grep -q "ASK.*Every source" r.txt; then echo "MISSED own sentence flagged"; exit 1; fi
echo PASS
