import datetime
from pathlib import Path

def get_pending_tasks():
    pending_tasks = []
    try:
        tasks_file = Path("PENDING_TASKS.md")
        if tasks_file.exists():
            for line in tasks_file.read_text(encoding="utf-8").splitlines():
                if line.strip().startswith("- [ ]"):
                    pending_tasks.append(" " + line.strip())
        if not pending_tasks:
            pending_tasks = [" No pending tasks found."]
    except Exception:
        pending_tasks = [" Error reading PENDING_TASKS.md"]
    return pending_tasks

def get_time_remaining():
    # Deadline: 28-06-2026 23:59:59 IST (UTC+5:30)
    # Using naive datetime matching local time for simplicity since it's just a hackathon script
    deadline = datetime.datetime(2026, 6, 28, 23, 59, 59)
    now = datetime.datetime.now()
    remaining = deadline - now
    if remaining.total_seconds() <= 0:
        return "Deadline has passed!"
    
    hours = int(remaining.total_seconds() // 3600)
    minutes = int((remaining.total_seconds() % 3600) // 60)
    return f"~{hours} hours and {minutes} minutes"

def main():
    tasks = get_pending_tasks()
    tasks_str = "\n".join(tasks)
    
    time_rem = get_time_remaining()
    
    output = f"""
============================================================
     AI CODE REVIEW AGENT — SESSION START
     28-06-2026 | Hindsight x cascadeflow Hackathon
============================================================

 PHASES COMPLETE:  1 2 3 4 5 6
 PHASES PENDING:   7 (Demo Video)  8 (Content Deliverables)

 PENDING TASKS:
{tasks_str}

 NEXT ACTION:
 → Read PROJECT_CONTEXT.md Section 9 and paste as your first prompt

 QUICK COMMANDS:
 Run a PR review:    .\\venv\\Scripts\\python.exe main.py <PR_NUMBER>
 Check memory bank:  .\\venv\\Scripts\\python.exe scratch/dump_mem.py
 Open dashboard:     start dashboard/index.html

 TIME REMAINING:     {time_rem}

============================================================
"""
    print(output.strip())

if __name__ == "__main__":
    main()
