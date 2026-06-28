# ⏳ RESUMING THIS PROJECT?

**Read `PENDING_TASKS.md` first.** It has everything you need.

Last session ended: 3:00 AM IST, 28-06-2026
Next session: 4:00 PM IST, 28-06-2026
Phases complete: 1–6 ✅
Phases pending: 7 (video) and 8 (content) ⏳

# AGENTS.md

## Project: Code Review Agent (Hindsight x cascadeflow Hackathon)

This file is the source of truth for any coding agent working in this repo. Read this
fully before writing code. Update the "Current Status" section at the bottom as phases
are completed.

---

## What We're Building

An AI agent that reviews GitHub pull requests, using two technologies together:

- **Hindsight** (memory layer): recalls a repo's style conventions and past review
  feedback across sessions. The agent's reviews should get visibly more specific over a
  sequence of PRs on the same repo (PR #1 generic → PR #5 references prior feedback).
- **cascadeflow** (runtime intelligence layer): routes each diff chunk to a cheap/fast
  model by default, escalating to a stronger model only for risky or complex changes
  (auth, payments, config, large diffs). Produces a full audit trail (model used, cost,
  latency, rationale) and a budget guard.

This is a solo hackathon build. Domain: engineering/dev tools. Both technologies should
be used equally and visibly — that's the core grading criterion (see below).

---

## Hard Constraints

- **Use real PR data** from one chosen public GitHub repo with active PR history. Do not
  fabricate synthetic PRs — use the GitHub API to pull real diffs.
- **Keep scope tight.** One agent, one workflow (review a PR). Do not expand into a
  platform or add unrelated features.
- **Every cascadeflow routing decision must be logged**: chunk id, model used, reason,
  cost, latency. This is required for both the demo and the judging criteria.
- **Every Hindsight retain/recall call should be traceable** — when a review references
  memory, it should be possible to point to which past PR/comment it came from.
- **No mock/demo-only shortcuts that defeat the point**: if cascadeflow routing always
  picks the same model, or Hindsight never actually recalls anything relevant, the core
  demo fails. Test that both deltas (memory improving, cost dropping) are real and
  reproducible, not scripted.
- **When writing any public-facing content** (README, article drafts, etc.) about this
  project: describe its actual current state honestly. Do not describe placeholder or
  incomplete functionality as if it were fully production-complete.

---

## Tech Stack

- **Memory:** Hindsight Cloud (or self-hosted/open source)
- **Runtime intelligence:** `pip install cascadeflow`
- **LLM provider:** Groq — `qwen/qwen3-32b` (cheap/fast tier), `openai/gpt-oss-120b`
  (capable/escalation tier). Handle function-calling errors defensively; free-tier models
  can be inconsistent with tool-call formatting.
- **Data source:** GitHub API (read-only token) against one chosen target repo.
- **Language:** Python (adjust if the agent or developer prefers TypeScript — cascadeflow
  supports both via `pip install cascadeflow` / `npm install @cascadeflow/core`).

---

## Architecture

```
GitHub PR (diff)
      │
      ▼
[Diff Splitter] — per-file chunks, tagged with path/size/type
      │
      ▼
[cascadeflow Router] — classify risk → route to cheap or capable model
      │             ├── low risk  → fast/cheap model
      │             └── high risk → escalate
      ▼
[Hindsight Memory Layer]
      ├── recall: repo conventions + past comments on similar patterns
      └── retain: new review comments + decisions after this run
      ▼
[Review Composer] — merge per-chunk outputs into one PR review
      │
      ▼
[Audit Log] — model, cost, latency, rationale per chunk
      │
      ▼
Output: PR review + cost/routing summary
```

---

## Build Phases (work through in order — do not skip ahead)

### Phase 0 — Setup
- Install cascadeflow, configure Groq provider.
- Set up Hindsight (Cloud or self-hosted).
- Pick target repo; get GitHub read-only token.
- Exit criteria: a basic cascadeflow call to Groq works, and a basic Hindsight
  retain/recall round-trip works.

### Phase 1 — Diff Ingestion
- Given a repo + PR number, fetch diff via GitHub API.
- Split into per-file chunks with metadata (path, lines changed, file type).
- Exit criteria: clean list of chunk objects for any given PR number.

### Phase 2 — cascadeflow Routing Layer
- Build a risk classifier (path-based + size-based rules to start).
- Route chunks to cheap vs. capable model accordingly.
- Log every decision: chunk id, model, reason, cost, latency.
- Add a budget guard: if cumulative cost exceeds a cap, force remaining chunks to the
  cheap path and log that this happened.
- Exit criteria: running a PR produces a per-chunk model assignment + structured log.

### Phase 3 — Hindsight Memory Layer
- Define what gets retained after each review (flagged patterns, repo conventions).
- Define what gets recalled before reviewing a new PR (relevant past comments/
  conventions for the files in this chunk).
- Wire retain/recall around the model review calls.
- Exit criteria: reviewing PR #2 visibly references something learned from PR #1.

### Phase 4 — Review Composer
- Merge chunk-level outputs into one coherent PR review (per-file comments + summary +
  flagged risk areas).
- Optional stretch: post the review as an actual GitHub PR comment via API.
- Exit criteria: one clean, readable review output end-to-end.

### Phase 5 — Audit Dashboard & Cost Tracking
- Aggregate routing log into a per-PR summary: actual cost, hypothetical "all-expensive"
  baseline cost, % savings, escalation count + reasons.
- CLI table output is sufficient; a minimal web dashboard is a stretch goal only if time
  allows.
- Exit criteria: a clear, reproducible before/after cost number after running several
  PRs.

### Phase 6 — Demo Run & Polish
- Run the full pipeline on 3–5 real sequential PRs from the target repo.
- Capture PR #1 and PR #5 review outputs side by side for the memory delta.
- Capture the aggregated cost dashboard for the cost delta.
- Clean up repo: README with architecture explanation, remove dead code, verify clean-
  clone setup works.
- Exit criteria: repo is demo-ready, both deltas are documented with real numbers.

### Phase 7 — Demo Video
- Record a 2–5 min live, real-time screen recording (not simulated/pre-recorded output):
  intro (30s) → problem (30s) → live demo showing both deltas (2–3 min) → takeaway (30s).
- Exit criteria: recorded video ready to submit.

### Phase 8 — Content Deliverables
- Draft article/LinkedIn post honestly describing the project's real current state.
- Include required links (Hindsight GitHub/docs, cascadeflow GitHub/docs).
- Avoid the word "hackathon" in any public-facing title/body/hashtags per submission
  rules — but keep the substance truthful regardless.
- Exit criteria: article + LinkedIn post published, both accurate.

---

## Judging Criteria (what the build should optimize for)

| Criteria | Weight | Optimize for |
|---|---|---|
| Innovation | 30% | A genuinely fresh angle on code review, not a generic chatbot |
| Use of Hindsight & cascadeflow | 25% | Both deltas (memory, cost) clearly visible and central |
| Technical Implementation | 20% | Clean code, handles edge cases (large diffs, binary files, etc.) |
| User Experience | 15% | Demo flows clearly, review output is genuinely readable |
| Real-world Impact | 10% | Plausible as a real paid tool, not a toy |

---

## Time Checkpoints

**Deadline: tomorrow, 11:59 PM. Start time: today, 6:10 PM (~30 hours total available).**

These checkpoints are based on the phase time estimates in the build plan (~21.25 hrs
total), leaving a buffer of roughly 8–9 hours against the deadline for breaks, sleep, or
overruns. Times below assume the 6:10 PM start held exactly.

| Checkpoint | Target completion time |
|---|---|
| Start Phase 5 | Day 2, 12:02 AM |
| Phase 5 — Audit Dashboard done | Day 2, 2:32 AM |
| Phase 6 — Demo Run & Polish done | Day 2, 5:02 AM |
| Phase 7 — Demo Video done | Day 2, 6:32 AM |
| Phase 8 — Content Deliverables done | Day 2, 8:17 AM |
| **Buffer remaining** | **~15.7 hrs before 11:59 PM deadline** |

### Rule for keeping this table accurate

**Whenever coding work actually starts or resumes, recalculate this table from the real
clock time, not the original 6:10 PM estimate.**

- If the developer states the actual time they're starting or resuming a phase, the
  agent should:
  1. Note the actual current time as the new anchor point.
  2. Recompute remaining checkpoints by applying the same per-phase time estimates
     (from the Build Phases section) forward from that anchor.
  3. Recalculate the buffer remaining against the 11:59 PM tomorrow deadline.
  4. Overwrite the table above with the updated times, and flag clearly if the buffer
     has shrunk to under 2 hours (signal to start cutting scope — see "Time Pressure
     Fallback" below).
- Do this recalculation at the start of every new session, not just once.

### Time Pressure Fallback (if buffer drops below ~2 hours)

If you're falling behind, cut scope in this order (least damaging to judging criteria
first):
1. Skip the optional web dashboard in Phase 5 — use CLI table output only.
2. Skip posting the review as an actual GitHub PR comment in Phase 4 — local output is
   enough for the demo.
3. Reduce the PR sequence in Phase 6 from 5 PRs to 3 — still enough to show a memory
   delta.
4. Simplify the risk classifier in Phase 2 to fewer rules — keep it functional, not
   exhaustive.

Do not cut: the audit log (Phase 2), the memory recall/retain loop (Phase 3), or the
final demo video (Phase 7) — these map directly to the heaviest-weighted judging
criteria.

---

## Current Status

> Update this section as work progresses so any new agent session knows where to pick up.

- [x] Phase 0 — Setup
- [x] Phase 1 — Diff Ingestion
- [x] Phase 2 — cascadeflow Routing Layer
- [x] Phase 3 — Hindsight Memory Layer
- [x] Phase 4 — Review Composer
- [x] Phase 5 — Audit Dashboard & Cost Tracking
- [x] Phase 6 — Demo Run & Polish
  - Cost Delta (89.3% savings)
  - Memory Delta (3 lessons recalled by PR #5)
- [ ] Phase 7 — Demo Video
- [ ] Phase 8 — Content Deliverables

**Notes for next session:** 
- The 5 demo logs (PRs #6655, #6667, #6710, #6716, #6724) are saved in the `demo/` folder.
- A beautiful static HTML dashboard visualizing the Cost and Memory Deltas is available at `dashboard/index.html`.
- Run `dashboard/index.html` in your browser to see the final results.
- `router.py` now includes a polished terminal output box for Hindsight memory recall.
