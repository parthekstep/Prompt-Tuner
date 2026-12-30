# Experiment Purple Dots Hindi Outbound: a simpler prompt, same behaviour

**What this is.** A rewrite of the Purple Dots Hindi outbound prompt, running on its own agent so it can be compared with the live one call for call. The live agent and its prompt are not touched. No traffic has moved.

| | Live (source) | Experiment |
|---|---|---|
| Agent | `[LATEST OUTBOUND]Purple Dots Test Version Ekstep Outbound` (789d2df0) | `Experiment Purple Dots Hindi Outbound (simplified prompt)` (8e88e12c) |
| Prompt file | `source-outbound.md` (copy of live, 2026-12-31) | `experiment-v1.md` |
| Size | 89,574 chars, 105,950 bytes, 664 lines | 49,780 chars, 65,447 bytes (44% smaller) |
| Everything else | voice, language, tools, output prompt, timings, numbers | identical (checked field by field) |

## How the experiment prompt is laid out

1. Input variables (the same five).
2. Who you are, then ten speaking rules.
3. **The call, step by step** (16 steps in the order a call happens):
   greeting → check consent → consent question (and the no-needs block) → get profile → name → age →
   record consent → "what happens on this call" → profile details and address → disability and UDID →
   needs → options and enablers → read-back and save → search → ask to share, then send one centre per turn → close.
4. **Anywhere in the call**: safety, self-worth, venting, flirting, someone else or a minor, no disability,
   a need withdrawn, an address given later, never re-ask, sanity check, out-of-scope requests, questions, ending.
5. **Exit scripts**: the 14 closing lines, word for word from the live prompt.
6. **Tools**: phone format and the six tools, with the search tool described the way the live tool actually takes it.
7. **Worked calls**: six examples, one per path.

`coverage.md` maps every rule of the live prompt to where it now lives.

## Test method

Same tester persona on both sides, two Purple Dots test profiles (numbers in the `9198770xxxxx` test block), dialled one after the other.
Each call is graded against the live prompt's own rules, and a difference counts against the experiment only when the live bot gets it right on the same case.
Personas: `raya/personas/purple-dots/`.

## Results

See `ab-results.md`.
