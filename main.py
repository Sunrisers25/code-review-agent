import sys
import asyncio
import json
from ingest import ingest_pr
from router import review_pr_chunks, run_memory_reflection
from composer import compose_final_review

def print_audit_trace(summary, trace, reviews):
    print("\n" + "="*65)
    print("PR REVIEW AUDIT DASHBOARD".center(65))
    print("="*65)
    
    print("\n[ CHUNK ROUTING DECISIONS ]")
    for r in reviews:
        print(f"  * {r['filename']}")
        print(f"    |- Model: {r['model_used']} | Cost: ${r['cost']:.6f}")
        print(f"    \- Rationale: {r['rationale']}")
    
    print("\n[ COST TRACKING & METRICS ]")
    print(f"  Actual Spend:      ${summary.get('cost', 0):.6f}")
    print(f"  Baseline Spend:    ${summary.get('baseline_cost', 0):.6f} (if all routed to VERIFIER)")
    print(f"  Total Savings:     {summary.get('savings_percentage', 0):.1f}%")
    print(f"  Budget Remaining:  ${summary.get('budget_remaining', 0):.6f}")
    print(f"  Escalation Count:  {summary.get('escalation_count', 0)}")
    
    if summary.get('escalation_reasons'):
        print("\n[ ESCALATION REASONS ]")
        for idx, reason in enumerate(summary.get('escalation_reasons', [])):
            print(f"  {idx+1}. {reason}")
            
    print("="*65 + "\n")

async def main(pr_number):
    REPO = "psf/requests"
    BUDGET_CAP = 0.08  # $0.08 max per PR
    
    print(f"Ingesting PR #{pr_number} from {REPO}...")
    chunks = ingest_pr(REPO, pr_number)
    print(f"Successfully ingested {len(chunks)} file chunks.\n")
    
    print("Running cascadeflow routing & reviews...")
    reviews, summary, trace = await review_pr_chunks(chunks, REPO, budget_cap=BUDGET_CAP)
    
    print("\nSynthesizing final review...")
    final_review, compose_cost = await compose_final_review(reviews, REPO, pr_number)
    
    # Add composer cost to summary
    summary['cost'] += compose_cost
    summary['budget_remaining'] -= compose_cost
    
    print("\n" + "="*50)
    print("FINAL COMPOSED PR REVIEW")
    print("="*50 + "\n")
    print(final_review)
    
    print_audit_trace(summary, trace, reviews)
    
    print("\n--- Post-Run Cleanup ---")
    await run_memory_reflection(REPO)

if __name__ == "__main__":
    pr_number = 7546
    if len(sys.argv) > 1:
        pr_number = int(sys.argv[1])
    asyncio.run(main(pr_number))
