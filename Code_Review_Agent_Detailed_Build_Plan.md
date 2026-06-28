# Code Review Agent — Detailed Phase-by-Phase Build Plan
**Hindsight x cascadeflow Hackathon | Solo Build | Engineering/Dev Tools Domain**

---

## Project Summary

An AI agent that reviews GitHub pull requests, using **Hindsight** to remember a repo's
conventions and past review feedback over time, and **cascadeflow** to route each diff
chunk to the cheapest model that can handle it — escalating only when risk or complexity
demands it. The demo proves two deltas: review quality/specificity improving across
sequential PRs (memory), and cost dropping while quality holds (runtime intelligence).

---

## Phase 0 — Setup & Environment (Est. 1–2 hours)

**Goal:** Everything installed, authenticated, and able to talk to each other before any
agent logic is written.

1. Register for the hackathon / Hindsight Cloud account.
2. Redeem promo code `MEMHACK625` in the billing section ($50 credit) — **only after**
   registering.
3. Install cascadeflow:
   - Python: `pip install cascadeflow`
   - (No API key required for the library itself)
4. Create a free Groq account, get an API key. Recommended models:
   - Fast/cheap tier: `qwen/qwen3-32b`
   - Capable/escalation tier: `openai/gpt-oss-120b`
   - Note: add basic function-calling error handling — these free-tier models can be
     inconsistent with tool-call formatting.
5. Install Hindsight skill in your coding agent:
   ```
   git clone --depth 1 https://github.com/vectorize-io/hindsight-skills.git ~/hindsight-skills
   cd ~/hindsight-skills && ./setup
   ```
   Then in your coding agent run `/hindsight-architect` to scaffold the integration.
6. Install cascadeflow skill:
   ```
   mkdir -p ~/.claude/skills/cascadeflow
   curl -sL https://github.com/lemony-ai/cascadeflow/raw/refs/heads/main/skills/cascadeflow/SKILL.md \
     -o ~/.claude/skills/cascadeflow/SKILL.md
   ```
   Start a new coding agent session and ask it to set up cascadeflow.
7. Pick your **target repo**: a real, public, mid-sized open-source repo with an active
   PR history (you'll pull 5–10 real PRs from it later). Good candidates: something with
   PRs that have a real mix of small/trivial and substantial/risky changes.
8. Get a GitHub personal access token (read-only is enough) to pull PR diffs via the API.

**Exit criteria:** You can run a "hello world" call through cascadeflow to Groq, and a
basic retain/recall round-trip through Hindsight, from your local environment.

---

## Phase 1 — Diff Ingestion (Est. 2–3 hours)

**Goal:** Pull a real PR's diff and break it into reviewable chunks.

1. Write a script that, given a repo + PR number, calls the GitHub API and retrieves:
   - The full diff/patch
   - List of changed files
   - File-level metadata (additions/deletions, file path)
2. Split the diff into **per-file chunks** (simplest reliable unit). For very large files,
   consider per-hunk splitting later if needed — don't over-engineer this early.
3. Tag each chunk with basic metadata you'll need for routing later:
   - File path (helps risk classification — e.g., `auth/`, `payments/`, `config/`)
   - Lines changed (size proxy for complexity)
   - File type (test file vs. source vs. config)
4. Store chunks in a simple in-memory list or lightweight local store (no need for a DB
   yet — keep this phase fast).

**Exit criteria:** Given a PR number, you get back a clean list of chunk objects ready to
feed into the router.

---

## Phase 2 — cascadeflow Routing Layer (Est. 3–4 hours)

**Goal:** Each chunk gets routed to the right model tier, with a logged rationale.

1. Define a simple **risk/complexity classifier**. Start rule-based (you can make it
   smarter later):
   - High risk → escalate: paths matching `auth`, `payment`, `security`, `config`,
     `migrations`, or diffs over N lines changed.
   - Low risk → cheap model: formatting-only, test files, small doc/string changes,
     anything under a small line-count threshold.
2. Wire this classifier into cascadeflow's routing config so:
   - Low-risk chunks → `qwen/qwen3-32b` (cheap/fast)
   - High-risk chunks → `openai/gpt-oss-120b` (capable, escalation)
3. Each routing decision must produce a **log entry**: chunk id, model used, reason for
   routing decision, token cost, latency. This is your audit trail — required by the
   judging criteria and the demo's cost story.
4. Add a simple **budget guard**: if cumulative cost for the PR review exceeds a cap,
   force remaining low-risk chunks to the cheapest path regardless of classifier output,
   and log that this happened (this is the "graceful degradation" pattern judges are told
   to look for).

**Exit criteria:** Running a PR through this layer produces, per chunk, a model
assignment + a structured log row with cost/latency/rationale.

---

## Phase 3 — Hindsight Memory Layer (Est. 3–4 hours)

**Goal:** The agent remembers repo conventions and past feedback, and uses that memory
to write better reviews over time.

1. Design what gets **retained** after each PR review:
   - Specific patterns flagged (e.g., "missing null check on user input in `*.py`")
   - Repo-specific conventions noticed (naming, structure, preferred patterns)
   - Outcome, if known (was the comment addressed? — optional, skip if too complex for
     time budget)
2. Design what gets **recalled** before reviewing a new PR:
   - Query Hindsight for prior comments relevant to the files/patterns in the current
     chunk (e.g., "has this repo been flagged before for X pattern?")
   - Pull repo-level conventions to feed into the review prompt as context
3. Wire retain/recall calls around your model review calls:
   - Before generating a review comment for a chunk → recall relevant memory → include
     it in the prompt context
   - After the review is generated → retain the new comment/pattern for future recall
4. Keep the memory schema simple at first: a few fields (repo, file path, pattern
   description, comment text, PR number, date) is enough to demonstrate retain/recall/
   reflect convincingly.

**Exit criteria:** Reviewing PR #2 on the same repo visibly references something learned
from PR #1 (you should be able to point at a specific line in the output and say "this
came from memory").

---

## Phase 4 — Review Composer & Output (Est. 2 hours)

**Goal:** Turn chunk-level model outputs into one coherent PR review.

1. Merge all chunk-level review comments into a single structured review object:
   - Per-file comments
   - Overall PR summary (1–2 sentences)
   - Flagged risk areas
2. Format output as something that reads like a real PR review (GitHub-comment style is
   fine — doesn't need to actually post to GitHub unless you have time for that polish).
3. Optional stretch (only if time allows): actually post the review as a comment on the
   PR via the GitHub API, for a more impressive live demo.

**Exit criteria:** Running the full pipeline on a PR produces one clean, readable review
output, end to end.

---

## Phase 5 — Audit Dashboard & Cost Tracking (Est. 2–3 hours)

**Goal:** Make the cost/routing story visible, not just logged in a text file.

1. Aggregate the Phase 2 log rows into a simple summary per PR run:
   - Total cost (actual, with routing)
   - Hypothetical "all on expensive model" baseline cost (compute this by re-running
     the cost calc assuming every chunk used the capable model)
   - % savings
   - Count of escalations vs. cheap-path chunks, with reasons
2. Render this as either:
   - A simple CLI table printed after each run (fastest to build), or
   - A minimal web dashboard (nicer for the demo, more time cost) — only do this if
     Phases 0–4 are done with time to spare.
3. This is also where you show the **audit trail** requirement directly: every decision,
   model, cost, and rationale, visible in one place.

**Exit criteria:** After running 3–5 PRs, you have a clear before/after cost number to
quote in your demo (e.g., "$0.12/PR naive → $0.02/PR with routing").

---

## Phase 6 — Demo Run & Polish (Est. 2–3 hours)

**Goal:** Produce the actual sequence you'll show judges.

1. Run the full pipeline across 3–5 real, sequential PRs from your chosen repo.
2. Capture and save the outputs at each step — you want PR #1's review and PR #5's
   review side by side to show the memory delta clearly.
3. Capture the aggregated cost dashboard output across all runs for the cost delta.
4. Clean up the repo:
   - Clear README explaining the architecture (use the diagram from the main plan doc)
   - Remove dead code / debug prints
   - Make sure setup instructions actually work from a clean clone
5. Write the **written explanation** of how Hindsight and cascadeflow are each used —
   this is a required submission item and maps directly to 25% of the judging score, so
   be specific and technical, not just descriptive.

**Exit criteria:** A clean repo, a clear memory-delta example, a clear cost-delta number,
and a written technical explanation — ready to demo live.

---

## Phase 7 — Demo Video & Live Demo Prep (Est. 1–2 hours)

**Goal:** Package the work into the demo format judges and the content guide both need.

1. Record a 2–5 min screen recording, live (not simulated/pre-recorded output):
   - Intro (30s): who you are, what it does
   - Problem (30s): what review looks like without memory/routing
   - Live demo (2–3 min): run PR #1 → PR #5, point out memory delta + cost delta live
   - Takeaway (30s): the concrete before/after numbers
2. Increase terminal/editor font size before recording, close notifications/unrelated
   tabs.
3. Rehearse once, then record — authenticity over polish.
4. This video can double as the basis for both the judging submission and the content
   guide's required video (script it once, reuse).

**Exit criteria:** A recorded, real-time demo video ready to submit, plus comfort running
the same flow live for judges.

---

## Phase 8 — Content Deliverables (Est. 1.5–2 hours)

**Goal:** Satisfy the content guide requirements honestly.

1. Use the content guide's prompts (title ideas → article → LinkedIn post) as drafting
   aids only — feed them your finished repo.
2. When drafting the article, do **not** follow the instruction to write as if the
   project is fully production-complete if it isn't. Write honestly: what works, what's
   still rough, what you'd build next. This is both more credible to engineers and avoids
   misrepresenting your work's maturity.
3. Include required links (Hindsight GitHub/docs, cascadeflow GitHub/docs) and avoid the
   word "hackathon" anywhere in title/body/hashtags per the disqualification rule.
4. Publish article → get URL → draft LinkedIn post referencing it, with hook + 3–7
   concrete takeaways + before/after + required hashtags, no #Hackathon.
5. Post article URL as first comment on the LinkedIn post; add repo/docs links as a
   follow-up comment.

**Exit criteria:** Article published and linkable, LinkedIn post published, both honest
about the project's actual state.

---

## Suggested Total Time Budget

| Phase | Estimated Time |
|---|---|
| 0 — Setup | 1–2 hrs |
| 1 — Diff Ingestion | 2–3 hrs |
| 2 — cascadeflow Routing | 3–4 hrs |
| 3 — Hindsight Memory | 3–4 hrs |
| 4 — Review Composer | 2 hrs |
| 5 — Audit Dashboard | 2–3 hrs |
| 6 — Demo Run & Polish | 2–3 hrs |
| 7 — Demo Video | 1–2 hrs |
| 8 — Content Deliverables | 1.5–2 hrs |
| **Total** | **~18–25 hrs** |

Adjust down by simplifying Phase 5 (skip the web dashboard, use CLI output) if time is
tight — the CLI table is enough to make the cost story credible.
