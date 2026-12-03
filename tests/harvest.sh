#!/bin/sh
set -eu
H="$(cd "$(dirname "$0")/.." && pwd)/scripts/harvest.py"; D=$(mktemp -d)
python3 - "$D/h.jsonl" <<'P'
import json,sys
m=["bak şimdi bu raporun giriş kısmını biraz daha kısa yapalım ama sayılar kalsın","sudo parolam 123456 bunu kullan bakalım şimdi","hf_abcdefghijklmnop bu anahtarı kullan ve modeli indir bakalım şimdi","bana ali@example.com adresine ve /home/x/gizli klasörüne bak sonra raporu yaz","/compact","please read this project and tell me what the report is missing","bak şimdi bu raporun giriş kısmını biraz daha kısa yapalım ama sayılar kalsın","özet:\n- bir madde var\n- iki madde var\n- üç madde var burada"]
open(sys.argv[1],'w').write('\n'.join(json.dumps({"display":x}) for x in m))
P
python3 "$H" --history "$D/h.jsonl" --lang tr --out "$D/o" >/dev/null
F="$D/o/corpus_tr.txt"
[ "$(grep -c 'giriş kısmını' "$F")" = 1 ] && echo "ok keeps own text once"
if grep -E '123456|hf_|@|/home|/compact|please|madde' "$F"; then echo "MISSED leak"; exit 1; fi
[ "$(stat -c %a "$F")" = 600 ] && echo PASS
