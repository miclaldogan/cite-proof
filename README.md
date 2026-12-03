# cite-proof

**Does your source really say that?** A Claude Code skill that checks every citation in a paper, thesis or grant proposal against the full text, and shows you the exact sentence on the exact page.

[![test](https://github.com/miclaldogan/cite-proof/actions/workflows/test.yml/badge.svg)](https://github.com/miclaldogan/cite-proof/actions/workflows/test.yml) [![MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE) · [Türkçe](README.tr.md)

![Left: the manuscript with a citation marked PARTIAL. Right: the source page with the passage highlighted and a note that the source only measured in the laboratory.](docs/demo.png)

*Invented example. The number is right, the claim is not: the source only tested in the lab.*

## Install

```bash
npx skills add miclaldogan/cite-proof
```
or in Claude Code:
```text
/plugin marketplace add miclaldogan/cite-proof
/plugin install cite-proof@cite-proof
```
Needs [uv](https://docs.astral.sh/uv/). No API key beyond your Claude plan.

## Use

```text
Check the citations in proposal.pdf
Is anything here too close to its source?
Here is an essay I wrote myself: essay.docx. Rewrite C07 in my style.
Here is my rough text for the method section: draft.txt. Edit it, do not rewrite it.
```

## What it does

| Step | Who decides | What you get |
|---|---|---|
| References | script | DOI registered? title matches? retracted? |
| Sources | script | open-access PDFs; a list of what you must fetch yourself |
| Claims | Claude, then you | SUPPORTED / PARTIAL / UNSUPPORTED / ABSTRACT_ONLY / NO_FULLTEXT |
| Evidence | script | a verdict is **rejected** if its quote is not on that page |
| Wording | script + Claude | unquoted copied runs, close paraphrase |
| Report | script | PDF: click a sentence, land on the highlighted source passage |
| Your voice | you write, Claude edits | you give 1500+ rough characters; the edit keeps your sentences, and `retain` lists any that are no longer yours |
| Guard | script | numbers, citations, quotes and links may not change |

The manuscript and sources can be in different languages. Claude makes that comparison; the script only locates the quotes.

## Limits

- A located quote proves the words are there, not that they mean what you think. Read the note.
- `overlap` compares only the sources you supply, in one language. Translated copying needs a reading. It is not Turnitin and not a plagiarism certificate.
- References without a DOI are checked by hand. Scanned PDFs need OCR first.
- The scripts send only DOIs out. Your text is read by Claude, like any file you open with it.
- Reports embed source pages: keep them private.
- Accuracy of the verdicts has not been benchmarked yet.

## Your corpus, kept private

`scripts/harvest.py` (optional, only if you ask) builds a writing sample from the messages you typed into Claude Code. It runs locally, skips messages that mention passwords or tokens, and strips keys, paths, links and e-mails. The filter is not perfect: text you pasted by hand, or other people's names, can remain, so read the result. Keep it out of any repository.

## Not a detector bypass

The voice step helps text sound like its author because the author supplied the reasoning. It does not promise AI-detector or similarity scores and will not disguise copied text.

## Tests

`sh tests/test.sh && sh tests/voice.sh && sh tests/harvest.sh` plant faults (fake quote, wrong page, missing evidence, copied sentence, altered number, dropped citation) and fail if any gets through.

## Related

[citefact](https://github.com/hearthresearch/citefact) (CLI, Zotero, Markdown) · [academic-research-skills](https://github.com/Imbad0202/academic-research-skills) (full paper pipeline with a claim audit and style calibration). cite-proof is narrower: one existing document, located evidence, a clickable report.
