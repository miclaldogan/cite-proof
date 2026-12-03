---
name: cite-proof
description: Audit citations in a paper, thesis or grant proposal against the full text of the cited sources, in any language. Downloads open-access PDFs, checks DOIs and retractions, decides sentence by sentence whether the source really says it, records page and exact quote, flags uncited copying and too-close paraphrase, builds a PDF where clicking a sentence opens the highlighted source passage, and revises flagged sentences in the author's own voice learned from their writing samples. Use for "check my citations/references", "does this source support this sentence", "am I too close to the source", "atıfları kontrol et", "kaynakçayı doğrula", "intihal var mı", "atıf eşleşme PDF'i", "edit this in my own style", "benim tarzımda düzenle", "yazma tarzımı öğren".
---

# cite-proof

Rule zero: **a verdict without a passage located in the PDF does not exist.** `check` enforces this. Never cite from memory, and never edit the manuscript until the user approves the list of changes.

Script: `uv run <skill>/scripts/citeproof.py <command>`. Work in a folder next to the manuscript. The manuscript must be a PDF with text (export DOCX/LaTeX first).

## 1. Sources
1. `refs manuscript.pdf`: DOI registered? title matches the reference list? retracted? `LOOKUP_FAILED` means unknown, not bad. `TITLE_MISMATCH` may be a formatting difference: look before accusing. Check entries with no DOI by hand.
2. `fetch refs.json`: open-access copies only. Give the user `MANUAL.md` for the rest. Do not bypass paywalls, logins or bot checks, and do not use pirate mirrors.
3. Scanned PDF: OCR first (`ocrmypdf`) and say the evidence rests on OCR.
Only DOIs go to Crossref, DataCite and OpenAlex. Manuscript text is never uploaded by the script.

## 2. Judge each citation
List every sentence that carries a citation, plus following sentences that depend on it ("this study also..."). Protect abbreviations ("et al.", "vd.") when splitting. For each, read the source around the passage, not only the matching line, then ask:
- Same claim, population, period, numbers, metric (accuracy is not F1)? 
- Same strength? ("shows" vs "suggests", "often" vs "most", correlation vs cause)
- Did the source itself find it, or is it quoting another paper? Then the original should be cited.
- Does the body narrow what the abstract says?
- Anachronism: does the source predate the version or term it is cited for?

Verdicts: `SUPPORTED`, `PARTIAL` (say what exceeds the source), `UNSUPPORTED`, `ABSTRACT_ONLY` (only the abstract was available), `NO_FULLTEXT`. Never upgrade for lack of access. The quote stays in the source's language; explain in the user's language.

Write `audit.json` (paths relative to it; `page` = PDF page from 1; `start`/`end` = exact first and last words):
```json
{"manuscript":"paper.pdf",
 "sources":{"Berg2022":{"file":"sources/berg.pdf","doi":"10.1093/rof/rfac033"}},
 "units":[{"id":"C01","start":"Berg et al. (2022) found","end":"of the divergence","verdict":"SUPPORTED",
  "note":"56% matches the decomposition in the abstract.",
  "evidence":[{"source":"Berg2022","page":2,"start":"Measurement contributes 56%","end":"weight 6%"}]}]}
```
Run `check audit.json` until it exits 0. Compare its marker count with your unit count. When it says a quote is absent, go back to the source; never shorten the quote until it passes.

## 3. Too-close wording
`overlap audit.json` flags runs of 7+ unquoted shared words and sentences that follow a source's wording. Triage each flag by hand: names, method terms and standard phrases are not plagiarism. Then do by eye what the script cannot:
- **Translated copying**: put each cited sentence next to its evidence. Same clause order and details, only another language = too close even with a citation.
- Structure copied over a whole paragraph; idea used with no citation at all.

Fixes, in this order: quote it and cite the page; or close the source, restate the point from understanding in the author's own argument, cite it; or delete it. Never swap synonyms to lower a similarity score, disguise copied text, or promise a Turnitin result. This compares only the supplied sources: say so; it is not a plagiarism certificate.

## 4. Report
`report audit.json` makes the clickable PDF (refuses if any quote is unlocated). It contains source pages: keep it private, do not publish it. Then tell the user, worst first: retracted or unregistered, UNSUPPORTED, PARTIAL with a proposed sentence, too-close wording, no full text, and what was not checked.
Optional, if the user asks for a second opinion: have a fresh agent judge the units without seeing the verdicts, and report disagreements.

## 5. Revise in the author's own voice
When the user wants changes written for them, or asks for "my style", read `references/voice.md` first. If their only clean writing is informal, or they want their Claude messages used as the sample, also read `references/register.md`. Without a writing sample, ask for one; if they decline, propose plain minimal edits. For a new section the author writes the rough text (1500+ characters) and you edit it; do not generate it.
