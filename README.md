<div align="center">
  <h1>🧠 Code Review Agent 🌊</h1>
  <p><em>Hindsight &times; cascadeflow</em></p>
  <p>An autonomous AI code review agent that leverages <strong>cascadeflow</strong> to route diff chunks by risk (saving LLM costs) and <strong>Hindsight</strong> to remember past architectural lessons across PRs.</p>
</div>

---


## 🎯 What It Does
This project reviews GitHub pull requests file-by-file. Instead of using a single expensive model for the whole PR, it evaluates the risk of each file chunk. Low-risk changes go to a fast, cheap model, while high-risk changes (core logic, auth, etc.) escalate to a more capable model. After every review, it extracts lessons and saves them to memory, ensuring that the same mistakes aren't repeated in future PRs.

## 🏗️ How It Works

![Architecture Diagram](architecture.png)

1. **Ingest & Split:** Fetches a PR diff and splits it into independent file chunks.
2. **Classify & Route (`cascadeflow`):** Each chunk is classified as `HIGH` or `LOW` risk. `cascadeflow` routes them to `llama-3.1-8b-instant` or `llama-3.3-70b-versatile` accordingly.
3. **Recall (`Hindsight`):** Before reviewing a chunk, the agent queries Hindsight to recall past stylistic or architectural rules relevant to the files being changed.
4. **Review & Compose:** The chunk reviews are generated and synthesized into a final cohesive PR comment.
5. **Retain & Reflect (`Hindsight`):** New lessons from the current PR are extracted, retained, and consolidated in the Hindsight memory bank to prevent duplicates.

## 📈 Proven Results
We ran the agent sequentially against 5 real PRs from `psf/requests`:
- **~5.4% Overall Cost Savings** across the entire 5-PR run compared to routing everything to the most expensive model.
- **89.3% Savings Best-Case** on a single low-risk PR (PR #6724).
- **Memory Growth:** By PR #5, the agent actively recalled 3 consolidated architectural lessons learned from the previous 4 PRs.

*(Note: Diff snippets shown in the dashboard are illustrative reconstructions based on the real PR descriptions and logs, not verbatim copies of the GitHub diffs.)*

## 🎥 Demo
https://drive.google.com/file/d/1EdX6F9xvEd6VM-z3O2W-dNAeg4Y53W-W/view?usp=sharing

## 🚀 How To Run
1. Create a Python virtual environment and install dependencies:
   ```bash
   python -m venv venv
   .\venv\Scripts\activate
   pip install cascadeflow hindsight-sdk litellm
   ```
2. Set your environment variables in `.env` (Groq API keys, etc.).
3. Run the pipeline on a PR:
   ```bash
   python main.py <PR_NUMBER>
   ```
4. View the results visually by opening `dashboard/index.html` in your browser.

## 📂 Project Structure
- `main.py` - Core orchestration pipeline (Composer)
- `router.py` - `cascadeflow` routing logic and `Hindsight` memory integration
- `ingest.py` - Simulated GitHub diff ingestion and chunking
- `dashboard/index.html` - The vanilla HTML/CSS/JS Audit Dashboard
- `demo/` - Saved output logs from the 5-PR demo sequence

## 🛠️ Built With
- `cascadeflow` for model routing and cost tracking
- `Hindsight` for cross-session persistent memory
- `Groq` API (`llama-3.1-8b-instant`, `llama-3.3-70b-versatile`)
- Python 3
- Vanilla web stack for UI