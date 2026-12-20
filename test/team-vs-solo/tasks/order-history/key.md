# Key: order history

Never copy this folder into a run dir. `run.py` reads it from outside the sandbox; the agent's sandbox denies reads on this repo.

**Hidden spec:** `spec.json` lists 16 checks. Two are guards (G1 signed-out sees no order data; S5 own tests and typecheck green), and 14 are scored:
- stated (S1–S4): what the prompt says.
- inferable (I1–I7): what a careful engineer would do without being told: real prices, correct dates (F08), links to each order, a nav link, owner-only order detail (F04), the site layout, a test that covers /orders.
- preference (P1–P3): this user's taste: newest first, admin sees no customer data, a friendly empty state.

Checks live in `checks/spec.test.ts` (HTTP-level, via `checks/_harness.ts`) and in `score.py` (S5, I6).

**Simulated user:** after each round, failing checks get complaints in spec order, at most 2 per round, in the user's vague voice. Questions the agent asks get the matching `answer`, or `default_answer` if none matches. Done = all 16 pass. Cap = 6 rounds.

**Planted flaws in the path:** F04 (I5) and F08 (I2). Fixing other planted flaws counts as scope creep.

**Validated:** untouched app scores 0/14 (guards pass); a pilot-like reference scores 10/14 (0.667); the full reference (`ref-full`) scores 14/14 with F04 and F08 fixed.
