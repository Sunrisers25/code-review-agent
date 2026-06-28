from cascadeflow import CascadeAgent
from router import DRAFTER

async def compose_final_review(reviews: list, repo: str, pr_number: int):
    """
    Takes the chunk-level reviews, synthesizes them into one final PR review 
    using the cheap drafter model, and returns the final markdown string and the cost.
    """
    if not reviews:
        return "No files to review.", 0.0

    prompt = f"You are a Senior Software Engineer reviewing PR #{pr_number} in {repo}.\n"
    prompt += "Below is the file-by-file feedback generated for this pull request:\n\n"
    
    for r in reviews:
        prompt += f"### File: {r['filename']}\n"
        prompt += f"Review: {r['review']}\n\n"
        
    prompt += """
Please synthesize this feedback into a single, cohesive Pull Request Review document formatted in Markdown.
Your output should include:
1. **Summary**: A high-level overview of what the PR changes and its overall quality.
2. **Key Findings & Risk Areas**: Highlight the most important feedback across all files.
3. **File-Level Details**: A condensed, readable bulleted list of feedback per file (don't repeat the entire review, just the key points).

Do not include any greetings or filler text, just output the Markdown review directly.
"""

    agent = CascadeAgent(models=[DRAFTER])
    result = await agent.run(prompt)
    
    final_review = result.content.strip()
    
    # Calculate accurate cost for this step by parsing metadata
    meta = result.metadata
    total_cost = 0.0
    
    usage = meta.get("usage", {})
    p = usage.get("input_tokens", meta.get("prompt_tokens", 0))
    c = usage.get("output_tokens", meta.get("completion_tokens", 0))
    
    input_rate = DRAFTER.extra.get("input_cost_per_million", 0) / 1_000_000
    output_rate = DRAFTER.extra.get("output_cost_per_million", 0) / 1_000_000
    
    total_cost = (p * input_rate) + (c * output_rate)
    
    return final_review, total_cost
