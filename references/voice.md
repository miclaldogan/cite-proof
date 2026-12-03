# Author's voice

Goal: the text reads like the author because it follows how the author thinks and writes. The author owns every claim.

## Get the sample
Ask for text the user wrote **alone, without AI**, in the same language and a similar genre: 1500+ words is good, 300 is the floor. Word, PDF, txt, md or pasted text. Old reports or essays count. If they have none, have them write now, without looking anything up:
1. Explain your project to a classmate (200 words).
2. Why does the problem matter, and what is wrong with the usual solution? (200)
3. Describe what you did, step by step (200).
4. What surprised you or failed? (150)

Ask whether the sample is really theirs. Do not imitate another person so that text passes as that person's. Samples and `voice.json` stay local: never commit or publish them.

## Learn it
`uv run scripts/voice.py profile sample.docx --out voice.json`, then read the sample yourself and write a one-page `voice.md`, quoting the sample for each point:
- how a paragraph opens, builds and closes; order of claim, evidence, caveat
- how sources enter ("X (2022) bildirmiştir" or the finding first, source in brackets)
- sentence rhythm, favourite connectives, words they avoid, which terms stay in English
- how certain they sound; how they explain a term; person and voice
Separate habits from errors: keep the habits, fix spelling and grammar. A required report register (institution, journal) overrides the sample: keep rhythm, reasoning order and vocabulary, drop chatty markers. Show `voice.md` to the author and let them correct it.

## Edit, do not generate
Writing a section from scratch and dressing it in the author's favourite words gives the author's vocabulary on the model's sentences. For a new section, the author writes first:

1. Ask for 1500+ rough characters **on this section's topic**, ten minutes, typos welcome: what we did and why; how, in order; what a critic would object and the answer; what did not work. Their own earlier messages or notes on the topic also serve, with permission.
2. Save it untouched as `draft.txt`. Edit only spelling, grammar, person and mood, fillers, repetition and, where needed, order. Keep their sentences, their connectives and their examples.
3. Missing reason, number or link? Ask. Any sentence you must add is marked `[added]` until the author rewrites or accepts it.
4. `voice.py retain draft.txt edited.txt` reports how much is still theirs and lists sentences to ask about. There is no target percentage to reach.
5. Show draft and edit side by side; keep both, with dates.

No rough text from the author: offer the questions above, not a finished section.

## Revise
1. Save the original. Work on the units that were flagged or that the user pointed at, not the whole text by default.
2. **Understanding first.** For a too-close sentence, ask the author: "what does this source say, in your words, and why do you need it here?" Build the sentence from that answer, the located evidence and `voice.md`. Their answer is what makes it their writing; if they cannot answer, they should read the passage first.
3. Keep every number, citation, quotation, negation and hedge. Direct quotes are never restyled. Add no example, experience or opinion the author did not give.
4. Show before / after / why, sentence by sentence. Apply only what the author accepts.
5. `voice.py compare voice.json new.docx` for drift: use the gaps as hints, never force averages. `voice.py guard old new` must exit 0, or each change must be one the author asked for. Then rerun `check` and `overlap` from citeproof.py and re-judge every changed citation.

## AI detectors and plagiarism scores
Detectors misjudge human writing too, and the author's own reasoning and evidence are the best defence: keep drafts, the sample, notes and version history to show how the text was made. If the author checks a detector, look once, with their own text and an unedited AI text as controls, and expect sites to disagree. Do not tune text against a detector, inject mistakes or odd characters, or promise any score. Do not restyle copied text so a similarity checker misses it: the fix is a quote, a real restatement with a citation, or deletion. Remind the user once to follow their institution's AI-use disclosure rule.
