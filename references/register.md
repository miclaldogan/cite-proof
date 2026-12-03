# From everyday voice to academic register

Use when the only clean writing of the author is informal (chat, notes, messages typed to Claude).
`python3 scripts/harvest.py --lang tr --out <private folder>` builds a corpus from `~/.claude/history.jsonl`. Ask before reading the history; it may hold secrets and other people's names. Let the author skim the output. Never put corpus, profile or voice notes in a repository, and never quote other people from it.

Earlier reports may already be AI-written. Ask. If unsure, use them for format rules only, never as evidence of voice.

Carry over: order of reasoning, how objections are met, how conditions and decisions are tied, one-example habits, causal and sequence words (count what the author uses **and what they never use**), terms kept in English, degree of certainty, uneven rhythm.
Do not carry over: typos, fillers, addressing the reader, slang, exaggeration.
Build a table: everyday word (count) | formal form | word to avoid. A conversion is a hypothesis about the author: have them correct it.

Edit out default-model habits, as a matter of quality: "X is a fundamental element of Y" openings, "consists of three main stages", every list in threes, not-X-but-Y, closing sentences that repeat the paragraph, "promising results", the same verb ending sentence after sentence.

Write only from facts and arguments the author supplied. If a reason is missing, ask; do not invent it in their voice.

Evaluate blind: the author, or someone who knows their writing, gets unlabelled versions and picks. If an AI detector is tried, include the author's own text and an unedited AI text as controls; without them the score cannot be read. One look is a measurement; editing until the score drops is not what this skill does.
