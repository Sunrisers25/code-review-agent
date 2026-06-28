# I Built an Autonomous Code Review Agent, Here's Why It Started Costing Us Double

When you build an AI agent to review pull requests, the initial prototype is always deceptive. You plug a diff into a massive reasoning model, prompt it to "be a senior engineer," and marvel at the results. Then you try to run it on a real repository with dozens of active PRs, and two painful realities hit you: the API bills are astronomical, and your agent has the memory of a goldfish.

If you correct its architectural feedback on PR #1, it will confidently make the exact same mistake on PR #5. 

We set out to build an autonomous AI code review agent that didn't suffer from these two fatal flaws. The goal was simple: route low-risk code changes to fast, cheap models to save money, and give the agent persistent memory so it actually learns the repository's conventions over time. We used [cascadeflow](https://github.com/lemony-ai/cascadeflow) to handle the model routing and budget enforcement, and [Hindsight](https://github.com/vectorize-io/hindsight) to manage the agent's long-term architectural memory. 

But as soon as we wired it up, our "cost-saving" router started charging us double. Here is what we learned about cascaded routing, agent memory, and why you can't just blindly route everything to a cheap model.

## What the System Does

Our agent operates as a dual-layer system. When a new pull request is opened, the pipeline fetches the GitHub diff and splits it into independent file chunks. We don't review the PR as one massive text blob. 

Each file chunk enters our **cascadeflow Risk Router**. If the file is just markdown, a unit test, or a simple configuration bump, it's classified as `LOW` risk and sent to a cheap, fast model (`llama-3.1-8b-instant`). If the file touches core logic, authentication, or payment gateways, it's flagged as `HIGH` risk and escalated to an expensive reasoning model (`llama-3.3-70b-versatile`).

Before the LLM even sees the code, the chunk hits our **Hindsight Memory Layer**. The agent queries its memory bank to see if it has reviewed this file (or similar logic) before. It injects past stylistic corrections and architectural rules directly into the prompt. Once the review is finished, the agent extracts any *new* lessons and saves them back to Hindsight.

## The Double-Cost Cascade Reality

The core technical story of this project revolves around a massive misconception we had about runtime intelligence. 

We assumed that by routing 80% of our PR chunks to the cheap Drafter model, we would effortlessly slash our API costs by 80%. `cascadeflow` allows you to set up a Verifier model as a fallback. If the Drafter fails validation or outputs garbage, the Verifier steps in to rescue the operation. 

Here is how our routing logic looks in code:

```python
def classify_risk(chunk: dict) -> str:
    """
    Classifies a diff chunk as HIGH or LOW risk.
    Checks path-based rules before line-count rules.
    """
    filename = chunk.get("filename", "").lower()
    
    # Path-based rules
    high_risk_keywords = ["auth", "payment", "security", "config", "migrations"]
    for keyword in high_risk_keywords:
        if keyword in filename:
            return "HIGH"
            
    # Line-count rules (if not caught by path rules)
    if chunk.get("changes", 0) > 30:
        return "HIGH"
        
    return "LOW"
```

Because our `classify_risk` function was relatively naive (just checking file paths and line counts), complex logical changes that happened to be short were classified as `LOW` risk. They were sent to `llama-3.1-8b`. 

The cheap model couldn't comprehend the complex logic, failed the internal validation, and `cascadeflow` automatically escalated the chunk to `llama-3.3-70b-versatile`. 

The catch? **We had to pay for both calls.** 

Instead of saving money, these misclassified chunks cost us the baseline Verifier cost *plus* the wasted Drafter cost. It was a painful realization: if your initial risk classification isn't accurate, cascaded routing will actually increase your API spend. 

To prevent this from bankrupting us, we implemented a cumulative budget cap. If the agent detects that cumulative spend exceeds a hard limit, it forces all remaining chunks down the cheap path to prevent runaway costs.

## Curing the Goldfish Memory

Controlling costs was only half the battle. The other half was making the reviews actually useful. 

If you are unfamiliar with the concept, [agent memory](https://vectorize.io/what-is-agent-memory) is the ability for an AI to persist state and context across disjointed sessions. We used the [Hindsight SDK](https://hindsight.vectorize.io/) to implement this. 

Before generating a review, the agent queries Hindsight using the file path:

```python
recalled_context = ""
if hindsight_client:
    recall_response = await hindsight_client.arecall(
        bank_id=safe_bank_id,
        query=f"Code conventions and past feedback for {filename}"
    )
    lessons = [r.text for r in recall_response.results]
    if lessons:
        recalled_context = "Here is past review context:\n" + "\n".join(lessons)
```

The magic happens after the review. We run a specific `Composer` step that synthesizes the chunk reviews and extracts reusable lessons. We then retain those lessons:

```python
await hindsight_client.aretain(
    bank_id=safe_bank_id,
    text=extracted_lesson
)
```

## Results and Memory Evolution

To test this, we ran a sequential pipeline against 5 real pull requests from the `psf/requests` repository. 

The results were incredibly validating:
1. **Cost Savings:** We achieved a **~5.4% overall cost reduction** across the 5-PR run compared to routing everything to the Verifier. On the simplest PR (PR #6724), we saw an **89.3% cost savings** because the entire diff was successfully handled by the cheap model without triggering fallbacks.

   *![Cost Savings Dashboard](screenshot-dashboard.png)*

2. **Memory Growth:** By the time the agent reviewed PR #5, it wasn't starting from scratch. The terminal output showed it actively recalling 3 distinct architectural rules it had learned from the previous four PRs. 

   *![Terminal Memory Recall](screenshot-terminal.png)* 

To keep the context window lean, we also implemented a reflection loop at the end of every run to consolidate duplicate memories. This prevented the agent from injecting five variations of "Use standard SSL contexts" into the prompt.

## Lessons Learned

If you are building autonomous agents that manipulate code or review pull requests, here are the most painful and reusable takeaways from our build:

1. **Routing is a Liability if Done Poorly:** You cannot blindly route everything to a cheap model and rely on a strong verifier fallback. If your failure rate on the cheap model is too high, you will pay a double-cost penalty. Invest heavily in your pre-routing classification logic. The [cascadeflow GitHub repository](https://github.com/lemony-ai/cascadeflow) and its [documentation](https://docs.cascadeflow.ai/) provide great patterns for this.
2. **Memory Requires Reflection:** If you just dump every piece of feedback into a vector database, your agent's context window will quickly fill with contradictory or duplicate garbage. You must run a background reflection process to consolidate overlapping memories.
3. **Chunking is Essential for Code:** Never pass an entire PR diff to an LLM at once. Splitting the diff by file allows you to apply granular routing rules and isolate context, which drastically reduces hallucinations.

Building an AI code reviewer is easy. Building one that doesn't burn your API budget and actually remembers your codebase's conventions is a much harder, but infinitely more rewarding, engineering challenge.
