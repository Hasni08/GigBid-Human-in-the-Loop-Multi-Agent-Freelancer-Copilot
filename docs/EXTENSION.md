# Signature Extension: Edit-Derived Preference Memory

**Chosen extension**: custom personalisation extension (not one of the X1–X6 menu items).
**Status**: implemented, unit-tested through the UI flow, no fabricated uplift numbers.

---

## 1. Problem and hypothesis

Freelancers repeatedly make the same small edits to generated proposals: remove a greeting, cut a
buzzword, shorten the opening, cite a specific result. Re-prompting from scratch loses those
preferences.

Hypothesis: if GigBid promotes a durable rule from a *substantive human edit* and injects that rule
into later drafts, the freelancer has to edit less over time. This extension targets the
"style memory from edits" behaviour rather than one of the menu extensions, because the demo is
offline and has no real client population to A/B test proposals against.

## 2. Mechanism

`agent/memory/store.py` stores two tiers:

1. **Style memory** (`data/processed/memory/style_memory.json`) — instructions such as "no boilerplate
   greetings" seeded from an initial policy, plus rules learned from edits.
2. **Outcome memory** (`data/processed/memory/outcome_memory.json`) — category-level tactics; raw
   proposal text is never promoted automatically.

Promotion rule (`promote_style_rule`):

- No edit, or an identical edit → nothing is promoted.
- Removing the word "passionate" → "Strictly avoid the word 'passionate' in openings."
- A shorter first line → "Shorten opening sentence to get to technical solution immediately."
- Otherwise → "Prefer edited phrasing pattern: '…'".

The new rule is appended with `source: "promoted_user_diff"` and the writer reads
`get_style_rules()` on every draft. Rules can be deleted from **Settings & Memory**, which is the
user-facing control for forgetting a preference.

Only explicit user edits cross into long-term memory; model output and tool output never do.

## 3. Evidence that it works

- Playwright test 4 (`apps/web/tests/e2e/gigbid.spec.ts`) edits a draft, saves it, opens Settings &
  Memory, and asserts the Style Memory panel is present after the "Promoted to Style Memory" notice.
- Manual check: the promoted rule appears in `data/processed/memory/style_memory.json` with a new
  `STYLE-xxx` id and is included in the next writer prompt.

## 4. Honest limitations

- There is no controlled A/B experiment, so this document makes **no claim about reply-rate lift**.
- The promotion rule is heuristic; it captures a short phrase, not a full style profile.
- Outcome memory is seeded from synthetic categories and is not wired to real won/replied events in
  this offline build.
- The original X2 proposal-experiment extension would require a larger sim population and a
  significance test; it is not implemented.

## 5. Demo

1. Open *Happy path* → **Analyze & Draft**.
2. Rewrite the cover letter (e.g. remove the opening sentence, drop "passionate").
3. Click **Save edits & re-check**; the studio shows "Promoted to Style Memory".
4. Open **Settings & Memory** and show the new rule; delete it there to demonstrate forgetting.