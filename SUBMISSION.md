# Code Review Agent (Hindsight x cascadeflow)

An autonomous GitHub PR review agent that routes diff chunks by risk to save costs, and remembers project conventions across sessions.

## The Problem
Standard AI code review agents run every diff through the most expensive, capable LLM, wasting budget on trivial typo fixes. Furthermore, they are "goldfish"—they forget any corrections or architectural feedback you give them, making the same style mistakes on PR #5 that they made on PR #1.

## The Solution
We built a dual-layer code review agent:
1. **cascadeflow (Runtime Intelligence):** Analyzes the risk of each file in a PR and routes trivial changes to a fast, cheap model, escalating only complex or high-risk files to an expensive reasoning model.
2. **Hindsight (Memory Layer):** After every review, the agent extracts architectural lessons and saves them. When reviewing future PRs, it recalls these past lessons to enforce consistency over time.

## How cascadeflow Is Used
We implemented `cascadeflow` as our core routing layer:
- **Routing Logic:** Each file chunk is classified. `LOW` risk chunks (tests, markdown, simple fixes) are routed to `llama-3.1-8b-instant` (the Drafter). `HIGH` risk chunks (core logic, adapters, auth) are escalated to `llama-3.3-70b-versatile` (the Verifier).
- **The Budget Guard:** We implemented a cumulative budget cap. If the agent detects that cumulative spend exceeds the budget, it forces all remaining chunks down the cheap path to prevent runaway LLM costs.
- **The Double-Cost Cascade Reality:** During testing, we found that if the cheap Drafter model is assigned a chunk but fails validation (triggering the Verifier fallback), you pay for *both* model calls. This caused some PRs to have a higher total cost than the baseline. This is expected cascade behavior, proving that accurate initial risk classification is critical.

## How Hindsight Is Used
We integrated `Hindsight` to give the agent long-term memory:
- **Retain:** After composing a final PR review, the agent extracts any architectural or stylistic lessons and persists them to a Hindsight memory bank (`psf-requests`).
- **Recall:** At the start of a new PR review, the agent queries Hindsight using the current file paths to recall relevant past lessons. 
- **Reflect:** We trigger a reflection loop after every run to consolidate duplicate or overlapping memories, keeping the context window lean and accurate across sequential PRs.

## Results
We ran a live 5-PR sequence against the `psf/requests` repository:
- **Overall Cost Savings: ~5.4%** across the entire 5-PR run compared to routing everything to the most expensive model.
- **Best-Case Single PR: 89.3%** savings on PR #6724 (a simple, low-risk bugfix that was entirely routed to the cheap model).
- **Memory Evolution:** By PR #5, the agent actively recalled 3 consolidated architectural lessons learned from the previous 4 PRs, proving the cross-session memory delta.

*(Note: Diff snippets shown in the dashboard are illustrative reconstructions based on the real PR descriptions and logs, not verbatim copies of the GitHub diffs.)*

## What Makes This Unique
- **File-by-File Routing:** We don't route the whole PR; we split the diff and route on a per-file-chunk basis, allowing blended model usage in a single review.
- **Self-Optimizing Memory:** The reflection loop prevents the agent from spamming its context window with the same lesson 5 times.
- **Transparent Audit Trail:** Every routing decision, cost, and latency is explicitly logged and surfaced to the user.

## Tech Stack
- **Python** 
- **cascadeflow** (Routing & LLM Management)
- **Hindsight Cloud** (Memory & Reflection)
- **Groq API** (`llama-3.1-8b-instant`, `llama-3.3-70b-versatile`)
- **Vanilla HTML/CSS/JS** (Audit Dashboard)

## Demo Video
https://drive.google.com/file/d/1EdX6F9xvEd6VM-z3O2W-dNAeg4Y53W-W/view?usp=sharing
