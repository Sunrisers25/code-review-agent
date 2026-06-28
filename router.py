import os
import cascadeflow
from cascadeflow import CascadeAgent, ModelConfig
from cascadeflow.schema.exceptions import BudgetExceededError, HarnessStopError
from dotenv import load_dotenv
from hindsight_client import Hindsight

load_dotenv()

# Define models without internal cost fallback, but store manual rates in extra dict
DRAFTER = ModelConfig(
    name="llama-3.1-8b-instant",
    provider="groq",
    extra={"input_cost_per_million": 0.05, "output_cost_per_million": 0.08}
)
VERIFIER = ModelConfig(
    name="llama-3.3-70b-versatile",
    provider="groq",
    extra={"input_cost_per_million": 0.59, "output_cost_per_million": 0.79}
)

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

async def review_pr_chunks(chunks: list, repo: str, budget_cap: float = 0.08):
    """
    Takes a list of chunks, routes them through cascadeflow,
    and calculates cost manually from actual token counts.
    """
    cascadeflow.init(mode="enforce")
    
    reviews = []
    
    model_rates = {
        DRAFTER.name: {
            "input": DRAFTER.extra.get("input_cost_per_million", 0) / 1_000_000, 
            "output": DRAFTER.extra.get("output_cost_per_million", 0) / 1_000_000
        },
        VERIFIER.name: {
            "input": VERIFIER.extra.get("input_cost_per_million", 0) / 1_000_000, 
            "output": VERIFIER.extra.get("output_cost_per_million", 0) / 1_000_000
        }
    }
    
    total_spent = 0.0
    baseline_spent = 0.0
    escalation_count = 0
    escalation_reasons = set()
    
    try:
        hindsight_client = Hindsight(
            base_url=os.environ.get("HINDSIGHT_BASE_URL", "https://api.hindsight.vectorize.io"),
            api_key=os.environ.get("HINDSIGHT_API_KEY")
        )
    except Exception as e:
        print(f"Warning: Failed to initialize Hindsight client: {e}")
        hindsight_client = None
        
    safe_bank_id = repo.replace("/", "-")
    
    with cascadeflow.run() as session:
        last_trace_len = 0
        
        for chunk in chunks:
            filename = chunk.get("filename")
            diff_text = chunk.get("patch", "")
            
            recalled_context = ""
            if hindsight_client:
                try:
                    recall_response = await hindsight_client.arecall(
                        bank_id=safe_bank_id,
                        query=f"Code conventions and past feedback for {filename}"
                    )
                    lessons = [r.text for r in recall_response.results]
                    if lessons:
                        recalled_context = "Here is past review context for this repository:\n" + "\n".join(f"- {lesson}" for lesson in lessons) + "\n\n"
                        print("-----------------------------------------------")
                        print("|  [HINDSIGHT MEMORY RECALL]                  |")
                        print(f"|  {len(lessons)} lessons retrieved for: {filename.split('/')[-1].ljust(16)}|")
                        print("-----------------------------------------------")
                        for idx, l in enumerate(lessons):
                            print(f"|  * {l}")
                        print("-----------------------------------------------")
                except Exception as e:
                    print(f"Warning: Failed to recall memory for {filename}: {e}")
            
            prompt = f"{recalled_context}Please review the following code changes in {filename} and provide concise feedback on any bugs, edge cases, or improvements needed:\n\n```diff\n{diff_text}\n```"
            
            # Enforce budget manually before call
            is_pressured = total_spent >= budget_cap
            
            try:
                if is_pressured:
                    print(f"Budget pressure on {filename}! Remaining: ${budget_cap - total_spent:.4f}")
                    agent = CascadeAgent(models=[DRAFTER])
                    rationale = f"Forced cheap model due to budget pressure (cap ${budget_cap})."
                    status = "success_forced_cheap"
                    print(f"[CHEAP] ROUTING: {filename} -> {DRAFTER.name} [LOW RISK]")
                else:
                    risk = classify_risk(chunk)
                    if risk == "HIGH":
                        agent = CascadeAgent(models=[VERIFIER])
                        rationale = f"Escalated to verifier due to HIGH risk classification for {filename}."
                        print(f"[ESCALATE] ESCALATING: {filename} -> {VERIFIER.name} [HIGH RISK]")
                    else:
                        agent = CascadeAgent(models=[DRAFTER, VERIFIER])
                        rationale = f"Assigned to drafter due to LOW risk classification for {filename} (with verifier fallback)."
                        print(f"[CHEAP] ROUTING: {filename} -> {DRAFTER.name} [LOW RISK]")
                    status = "success"
                
                # Run the model
                result = await agent.run(prompt)
                
                print(f"\n--- FINAL REVIEW FOR {filename} ---")
                print(result.content)
                print("-------------------------------------------\n")
                
                # Manually calculate accurate cost for this step by parsing metadata
                meta = result.metadata
                chunk_cost = 0.0
                baseline_chunk_cost = 0.0
                
                if meta.get("cascade_used"):
                    # Drafter cost
                    dm = meta.get("draft_model")
                    if dm in model_rates:
                        dp = meta.get("draft_prompt_tokens", 0)
                        dc = meta.get("draft_completion_tokens", 0)
                        chunk_cost += (dp * model_rates[dm]["input"]) + (dc * model_rates[dm]["output"])
                        baseline_chunk_cost = (dp * model_rates[VERIFIER.name]["input"]) + (dc * model_rates[VERIFIER.name]["output"])
                    
                    # Verifier cost if draft rejected
                    if not meta.get("draft_accepted"):
                        escalation_count += 1
                        escalation_reasons.add(f"Fallback triggered: Verifier rejected Drafter output for {filename}")
                        vm = meta.get("verifier_model")
                        if vm in model_rates:
                            vp = meta.get("prompt_tokens", 0)
                            vc = meta.get("completion_tokens", 0)
                            chunk_cost += (vp * model_rates[vm]["input"]) + (vc * model_rates[vm]["output"])
                            baseline_chunk_cost = (vp * model_rates[VERIFIER.name]["input"]) + (vc * model_rates[VERIFIER.name]["output"])
                else:
                    # Direct routing
                    model = result.model_used
                    if model in model_rates:
                        usage = meta.get("usage", {})
                        p = usage.get("input_tokens", meta.get("prompt_tokens", 0))
                        c = usage.get("output_tokens", meta.get("completion_tokens", 0))
                        chunk_cost += (p * model_rates[model]["input"]) + (c * model_rates[model]["output"])
                        
                        if model == VERIFIER.name:
                            escalation_count += 1
                            escalation_reasons.add(rationale)
                            baseline_chunk_cost = chunk_cost
                        else:
                            baseline_chunk_cost = (p * model_rates[VERIFIER.name]["input"]) + (c * model_rates[VERIFIER.name]["output"])
                
                total_spent += chunk_cost
                baseline_spent += baseline_chunk_cost
                
                if hindsight_client and result.content:
                    try:
                        lesson_prompt = f"Extract a 1-2 sentence structured lesson from this code review about the pattern flagged in {filename}. If no pattern was flagged, output 'NO_LESSON'.\n\nReview:\n{result.content}"
                        lesson_agent = CascadeAgent(models=[DRAFTER])
                        lesson_result = await lesson_agent.run(lesson_prompt)
                        lesson_text = lesson_result.content.strip()
                        
                        lesson_meta = lesson_result.metadata
                        lu = lesson_meta.get("usage", {})
                        lp = lu.get("input_tokens", lesson_meta.get("prompt_tokens", 0))
                        lc = lu.get("output_tokens", lesson_meta.get("completion_tokens", 0))
                        lesson_cost = (lp * model_rates[DRAFTER.name]["input"]) + (lc * model_rates[DRAFTER.name]["output"])
                        
                        total_spent += lesson_cost
                        baseline_spent += lesson_cost
                        
                        print(f"Extracted lesson for {filename}: {lesson_text}")
                        if "NO_LESSON" not in lesson_text:
                            await hindsight_client.aretain(
                                bank_id=safe_bank_id,
                                content=lesson_text,
                                context=f"Review feedback generated for {filename}"
                            )
                            print(f"Retained lesson for {filename}")
                    except Exception as e:
                        print(f"Warning: Failed to retain memory for {filename}: {e}")
                
                reviews.append({
                    "filename": filename,
                    "review": result.content,
                    "model_used": result.model_used,
                    "cost": chunk_cost,
                    "rationale": rationale,
                    "status": status
                })
                
            except HarnessStopError as e:
                print(f"Harness stopped on {filename}: {e.reason}")
            except Exception as e:
                print(f"Error reviewing {filename}: {e}")
                
        savings = baseline_spent - total_spent
        savings_pct = (savings / baseline_spent * 100) if baseline_spent > 0 else 0
        
        summary = {
            "cost": total_spent,
            "baseline_cost": baseline_spent,
            "budget_remaining": budget_cap - total_spent,
            "savings": savings,
            "savings_percentage": savings_pct,
            "escalation_count": escalation_count,
            "escalation_reasons": list(escalation_reasons)
        }
        
    return reviews, summary, []

async def run_memory_reflection(repo: str):
    """
    Consolidate redundant memories using CascadeAgent and replace them in the memory bank.
    """
    try:
        hindsight_client = Hindsight(
            base_url=os.environ.get("HINDSIGHT_BASE_URL", "https://api.hindsight.vectorize.io"),
            api_key=os.environ.get("HINDSIGHT_API_KEY")
        )
        safe_bank_id = repo.replace("/", "-")
        print(f"Triggering memory reflection on bank '{safe_bank_id}' to consolidate duplicates...")
        
        # 1. List all current memories
        res = await hindsight_client.memory.list_memories(bank_id=safe_bank_id)
        if not res.items:
            print("No memories to consolidate.")
            return
            
        memories = [m['text'] for m in res.items]
        print(f"Found {len(memories)} existing memories.")
        
        # 2. Use VERIFIER to consolidate
        prompt = (
            "Here are the code review lessons extracted so far:\n"
            + "\n".join(f"- {m}" for m in memories) +
            "\n\nConsolidate any duplicate or highly similar lessons into single, stronger rules. "
            "Keep the lessons concise but ensure you preserve any file-specific paths or contexts mentioned. "
            "Return ONLY the final consolidated list, with one lesson per line, prefixed by a dash '- '."
        )
        agent = CascadeAgent(models=[VERIFIER])
        result = await agent.run(prompt)
        
        consolidated = []
        for line in result.content.strip().split('\n'):
            line = line.strip()
            if line.startswith("- "):
                consolidated.append(line[2:])
            elif line:
                consolidated.append(line)
                
        print(f"Consolidated down to {len(consolidated)} memories.")
        
        # 3. Clear old memories
        await hindsight_client.memory.clear_bank_memories(bank_id=safe_bank_id)        
        # 4. Retain new consolidated memories
        for m in consolidated:
            await hindsight_client.aretain(bank_id=safe_bank_id, content=m)
            
        print("Memory reflection complete.")
    except Exception as e:
        print(f"Warning: Failed to run memory reflection: {e}")
