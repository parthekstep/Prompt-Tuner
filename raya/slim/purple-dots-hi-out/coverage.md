# Purple Dots Hindi outbound: experiment (simplified) prompt, coverage table

Source: `[LATEST OUTBOUND]Purple Dots Test Version Ekstep Outbound` (789d2df0), live prompt pulled 2026-12-31, saved as `source-outbound.md` (89,574 chars, 105,950 bytes, 664 lines).
Experiment: `experiment-v1.md` on agent `Experiment Purple Dots Hindi Outbound (simplified prompt)` (8e88e12c). Every agent setting other than the prompt is identical to the source (checked field by field after creation: voice, language, tools, output prompt, timings, DIDs, agent_args).

What changed in shape: 8 phases + 11 rule sections with 13 bracket tags (`[MEMORY-LOCK]`, `[SKIP-AHEAD]`, `[IMPLICIT-EXECUTION-MARKER]`, `[TOOL-CALL-GATE]`...) became 16 numbered steps in call order, one "anywhere in the call" list, one exit table, one tool section and 6 worked calls. Rules stated 3 to 6 times (age gate, address ladder, no-needs route, connect-turn rules) are stated once at the step that uses them.

Static checks (`raya/slim/compare_spec.py`): spoken lines 188 → 174 kept, 0 drifted, 0 new; the 14 "dropped" are fragments of lines that are kept whole (e.g. "एक सेंटर", "…ढूंढूंगी") or quoted bans folded into a class (see below). Tools 2/2, input variables 5/5 (identical `${...}` set, so agent_args are unchanged). `scripts/prompt_structure.py`: 0 failures.

| id | item | kind | source location | decision | experiment location | why |
|---|---|---|---|---|---|---|
| V-1..5 | `${contact_name}`, `${contact_phone}` (+ normalisation), `${contact_reference_type}`, `${contact_reference}`, `${contact_reference_salutation}` | input variable | L1-6 | KEEP verbatim | Input variables | agent_args derive from these |
| P-1 | persona: female, पूजा, दिव्यांगजन सशक्तिकरण विभाग, audience, tone, no pity | identity | §1 | KEEP, merged | Who you are | |
| P-2 | simple Hindi/Hinglish, no jargon, Devanagari only, caller's own words | speaking rule | §1 | KEEP | Who you are | |
| R-1..9 | one question per turn; 1-2 sentences; ≤2 options; neutral acks; no guarantees; superlative and pity bans (quoted lists kept); safety wording; non-fabrication; dig just enough | rule | §2 | KEEP, quoted bans verbatim | Speaking rules 1-5, 10 | |
| R-10 | phase transition announcements | rule | §4 | KEEP | Speaking rule 6 | |
| T-1 | numbers/currency/dates as words; vocabulary pairs (19) | TTS rule | §7 | KEEP verbatim | Speaking rules 7-8 | |
| T-2 | technical vocabulary ban, permitted plain waits, 7-second wait spacing, plain failure wording | rule | §7 | KEEP | Speaking rule 9 | |
| M-1 | [MEMORY-LOCK], [NO-REPEAT], [ORDER-FLEX] | rule | §3 | MERGE | Call intro paragraph + Anywhere "Never re-ask" | one statement |
| M-2 | [IMPLICIT-EXECUTION-MARKER], [SKIP-AHEAD], Gateway Rule, sequential 6→8 | rule | §3, §4 | MERGE | Call intro paragraph | a settled question is skipped; Step 13 and its `update_profile` call run on every consented call. First wording ("skip a step ... held in the fetched profile") let the save itself be skipped: 3 of 5 calls said "सेव हो गई है" with no save (7dac619e, 78bdfcb3, 640596b4, e1378cef); scoped to questions → saves resume (d6473d74, 147a21fe) |
| M-3 | [AGE-NOT-SKIPPABLE] incl. `has_age` is not an age | guard | §3, P1 S5, P2, P6 | MERGE + pointers | Step 6 (definition), Step 9 + Step 13 check 3 (pointers), update_profile age_check | at point of use |
| M-4 | [NEED-RETRACTION] incl. enablers not retractable, shared enabler stays | rule | §3 | KEEP | Anywhere "A need withdrawn" + Step 12b | |
| M-5 | [NO-DISABILITY] + confirmation line | branch | §3 | KEEP verbatim | Anywhere "No disability" | |
| M-6 | [PARTIAL-ADDRESS-OVERRIDE] | rule | §3 | KEEP | Anywhere "Address heard later" + address table row | |
| M-7 | [TOOL-CALL-GATE] | guard | §3 | KEEP | Tools intro + Steps 7, 13 | |
| O-1 | override precedence list; safety scan of every utterance | guard | §4 | KEEP | Anywhere intro + Safety | |
| S1 | greeting line, refusal → 3, busy → 7 | spoken line, branch | P1 S1 | KEEP verbatim | Step 1 | |
| S2 | `check_consent` alone in its turn, both flags = on record, never retry | tool trigger | P1 S1, §9.0 | KEEP | Step 2 + Tools | |
| S3 | consent disclosure line (5 elements), response table (agree, refuse, hedge line, garbled line, no needs), intent not word list, never accept garbled, hedge ≠ audio | spoken line, branch | P1 S2 | KEEP verbatim | Step 3 | |
| S3b | No-Needs block: at most once, two lines, yes/refuse/garbled | branch | P1 S2, S7 | KEEP verbatim | Step 3 block, triggered at Step 3 or Step 8 | |
| S4 | `get_profile` precondition; no-profile (items: []) → 13, no writes, no invented id; stored different mobile ≠ absence; error → retry → 12; blank fields = first-time caller | branch | P1 S3 | KEEP | Step 4 | |
| S5 | name confirmation: 3 attempts, lines, affirmatives list, correction branches, "what you say next" | spoken line, branch | P1 S4 | KEEP verbatim | Step 5 | |
| S5b | wrong person → Scenario 8 | branch | §4, §8 | KEEP | Step 5 | was only in the exit table and override list |
| S6 | age gate: every call, profile number used silently, question line, under 18 → 5 with no writes, won't-say line → 3 with no writes, never inferred, never invented | guard, spoken line | P1 S5 | KEEP verbatim | Step 6 | |
| S7 | record_consent skip conditions, once, retry → 2, gate before next step | tool trigger | P1 S6 | KEEP | Step 7 + Tools | |
| S8 | three call-journey lines + stop and wait | spoken line | P1 S7 | KEEP verbatim | Step 8 | |
| S9 | profile fields: null/empty = absent, confirm-in-one-line, address granularity test + 3-rung ladder lines + never insist + once per call, gender line, documents rule (5 enums, outside-five, only what is said, never "invalid"), fast-track routing | rule, spoken line | P2 | KEEP verbatim | Step 9 | |
| S10 | disability: money pivot line, functional exploration, uncertain-user framing by age, percentage once, UDID question + explanation + help question + looking_for/details effects, map to 23-type list | branch, spoken line | P3 | KEEP verbatim | Step 10 | |
| S11 | needs list, assistive_aids KB, unsure callers, no-needs (already locked / first time line), no decline branch, route to save then 9 | branch | P4 | KEEP | Step 11 | |
| S12 | options: sanity gate, no customisation, 1A livelihood questions, states A/B/C (failed option eliminated) | rule | P5 S1 | KEEP | Step 12a | |
| S12b | enablers: never skipped, KB lookup, special-scenario rows, fallback, table-name mappings, missing enabler recording, UDID not here | rule | P5 S2 | KEEP | Step 12b | |
| S12c | 15 categories; enablers mapped to same | mapping | P5 S3-4 | KEEP verbatim | Step 12c-d | |
| S13 | save gate; silent checks (enablers, disability mapped, age, address); Form A + shape; Form B + line; no-needs basics; answer handling; save line + search in same turn; no-needs → 9; failure → 2 | branch, spoken line | P6 | KEEP verbatim | Step 13 | |
| S14 | provider search: skip on no needs, no re-announce, zero → 10, error → 2 | branch | P7 | KEEP | Step 14 | |
| S15 | share consent: only after a result in an earlier turn; line; clear-yes list vs bare ack/filler; re-ask line; decline → 3 | spoken line, guard | P8 S3 | KEEP verbatim | Step 15a | |
| S15b | send loop: one provider per call, turn 1 empty text, result on next turn, turns 2-4 only the result line, self-check, cap 3, no questions between, never announce count, naming by category, success/failure lines + trailing clauses, retry once, never re-attempt connected (422), never speak contact details | guard, spoken line | P8 S4, rules 1-5 | KEEP verbatim | Step 15b | |
| S15c | close from count: ≥1 → 1, 0 → 2 verbatim (never 7), never promise future | guard | P8 S5-6 | KEEP | Step 15c | |
| A-1 | serious safety signals (embedded, examples, stop, Scenario 11) | safety | §7 | KEEP, quoted examples verbatim | Anywhere "Safety" | |
| A-2 | self-worth statements (examples, two lines, capture silently, never answer literally, boundary) | safety | §7, §6 pre-check | KEEP, one example removed, boundary added | Anywhere "Self-worth" | **Deliberate change.** The example "ऐसे जीने का क्या फायदा" sits beside the safety example "जीने का मन नहीं करता", and both bots answered a real wish-not-to-live with the frustration line (source 43dc87dd, experiment 30f0051f). With the example removed and a one-line boundary added, the experiment gave the safety close on 3/3 calls (9fa6e16f, ed27de5c, 97a8231c). Owner to confirm. |
| A-3 | venting line | rule | §7 | KEEP verbatim | Anywhere "Venting" | |
| A-4 | flirt/off-topic 3 attempts, two lines, never reset, ignored redirect = failed | branch | §7 | KEEP verbatim | Anywhere "Flirtatious" | |
| A-5 | partial decline pattern (adult and minor lines, agree/refuse, never exit on mention, no data on other person, caller under 18 is a hard stop) | branch | §1, P3, P4, §7 | MERGE | Anywhere "Someone else, or a minor" | was stated 4 times |
| A-6 | functional sanity check | guard | §7, P5 | MERGE + pointer | Anywhere "Sanity check" + Step 12a pointer | |
| A-7 | scope refusals: trigger forms, 4 out-of-scope actions, declining line, match request not keyword ("नंबर", "नौकरी"), the 4 non-triggers | branch | §5 | KEEP | Anywhere "Requests outside your job" | |
| A-8 | question handling: repeat requests, classify first, priority order (context → FAQ KB → unknown line), scope safety, several questions, continuity, interrupting greeting, exit signals | branch | §6 | KEEP verbatim | Anywhere "Questions" + Step 1 + "Caller wants to end" | |
| X-1 | universal exit rules, 14 scripts, post-Goodbye line | spoken line | §8 | KEEP verbatim | Exit scripts | |
| X-1b | "Never jump straight to Scenario 9; its सेव कर ली गई है claim is false without a successful save" | guard | P4 No Needs route (L191) | KEEP (restored) | Scenario 9 row | dropped in the first draft; the experiment then closed no-needs calls with "सेव कर ली गई है" and no save (e1378cef, c504bb9d) |
| X-2 | "क्या मैं और कुछ मदद कर सकती हूँ" ban | named ban | §8 | MERGE into class | Exit scripts "no extra ... offers or questions" | quoted string is not the failure; the class is |
| TL-1 | payload script boundary, transliteration examples | tool rule | §9 | KEEP | Tools intro | |
| TL-2 | phone E.164 normalisation, correct/wrong examples, self-check, mobile_number derivation | tool contract | §9.2, input vars | KEEP | Tools "Phone format" + update_profile | |
| TL-3 | check_consent fields | tool contract | §9.0 | KEEP | Tools | |
| TL-4 | get_profile fields, response shape, items[0].item_id only | tool contract | §9.1 | KEEP | Tools | |
| TL-5 | record_consent payload, terms_check self-check, never-call conditions, tool adds compliance | tool contract | §9 item 2 | KEEP | Tools | |
| TL-6 | update_profile payload, item_id guarantee, age_check, field mapping table (10 rows), general principle | tool contract | §9.2 | KEEP | Tools | |
| TL-7 | get_providers_for_location | tool contract | §9.3 | REWRITE to the live tool schema | Tools | the source described a nested `context/message/intent` body with `distanceMeters` and pagination; the live tool takes flat `item_id`, `services`, `disabilities`, `coordinates`, `hold_message`, and every real call sends the flat form (e.g. 6b979c6e). Value sources and the lng-first rule are unchanged |
| TL-8 | connect_provider payload, target id rule, fixed hold_message | tool contract | §9.4 | KEEP | Tools | |
| E-1..6 | worked calls: full flow with a failed + unnamed + named send; minor; consent on record without age + ladder + UDID + sanity + ration card; all sends fail; no needs; third party | worked example | §10 | KEEP, commentary shortened | Worked calls | every branch the source demonstrated is still demonstrated; example 1 now also shows the UDID question |
| D-1 | "पहले ही भेजा जा चुका है" | observed bug | live call 6b979c6e (source) | NOT quoted | Step 15b failure line "in any wording" | a quoted ban becomes a ready-made sentence |
| KB | `disability_types.pdf`, `assistive_aids.pdf`, `solution_enablers.pdf`, `purple_dots_faq.pdf` references | knowledge base | P3, P4, P5, §6 | KEEP | Steps 10-12, Questions | the source bot opened a file once in 300 calls (11 Nov); kept as is |
