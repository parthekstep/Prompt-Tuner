# Experiment Purple Dots Hindi Outbound: changelog

A/B twin of `[LATEST OUTBOUND]Purple Dots Test Version Ekstep Outbound` (789d2df0). Only the conversation prompt differs. Not a language variant and not a mirror of the live prompt. No production traffic.

## 2026-12-31 — Simplified prompt, tested against the live bot
- **Feedback/bug:** the Purple Dots Hindi prompt had grown to 89,574 chars (105,950 bytes) and was hard to follow; asked for a much simpler prompt with the same behaviour, on a separate "experiment" agent.
- **Change:** rewrote the prompt in call order (16 steps, one "anywhere in the call" list, one exit table, tools, 6 worked calls); every rule mapped in `coverage.md`. Then fixed four problems found on calls: the someone-else exit firing before the offer; the save being skipped while "सेव हो गई है" was spoken (step-skip rule scoped to questions, the "never jump straight to Scenario 9" guard restored); the no-needs example skipping the disability question; and one deliberate change, removing the "ऐसे जीने का क्या फायदा" frustration example so a wish not to live gets the safety close.
- **Size:** 89,574 → 49,780 chars; 105,950 → 65,447 bytes.
- **Verified:** every situation run on both bots with the same persona; call ids per situation in `ab-results.md`. Each fix has 3/3 passing calls on the final prompt (third party a7990037, 717cb095, b57271da; returning save d6473d74, 05297099, cec856ca; no-needs save 1f311e09, 65b98b01, c9eb5227; safety 9fa6e16f, ed27de5c, 97a8231c).
- **Files:** `experiment-v1.md`, `source-outbound.md`, `source-inbound.md`, `coverage.md`, `diff.json`, `ab-results.md`, `README.md`; personas in `raya/personas/purple-dots/`.
