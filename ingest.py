import os
import requests
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")
if not GITHUB_TOKEN:
    raise ValueError("GITHUB_TOKEN is missing from .env file")

HEADERS = {
    "Authorization": f"Bearer {GITHUB_TOKEN}",
    "Accept": "application/vnd.github.v3+json",
    "X-GitHub-Api-Version": "2022-11-28"
}

def get_pr_metadata(repo: str, pr_number: int):
    """Fetch PR metadata including the list of changed files."""
    url = f"https://api.github.com/repos/{repo}/pulls/{pr_number}/files"
    response = requests.get(url, headers=HEADERS)
    response.raise_for_status()
    return response.json()

def ingest_pr(repo: str, pr_number: int):
    """
    Ingest a PR and return a list of chunked files with metadata.
    Each chunk contains:
    - filename
    - status (added, modified, removed)
    - additions
    - deletions
    - changes (total lines modified)
    - patch (the actual diff for this file)
    """
    print(f"Ingesting PR #{pr_number} from {repo}...")
    
    files_data = get_pr_metadata(repo, pr_number)
    
    chunks = []
    for file in files_data:
        # Some files might not have a patch if they are binary or too large
        patch = file.get("patch", "")
        
        chunk = {
            "filename": file["filename"],
            "status": file["status"],
            "additions": file["additions"],
            "deletions": file["deletions"],
            "changes": file["changes"],
            "patch": patch
        }
        chunks.append(chunk)
        
    print(f"Successfully ingested {len(chunks)} file chunks.")
    return chunks

if __name__ == "__main__":
    # Test the ingestion script with a small PR from psf/requests
    # PR #6282: "Fixed Typo in the exceptions documentation"
    REPO = "psf/requests" 
    PR_NUMBER = 7546
    
    chunks = ingest_pr(REPO, PR_NUMBER)
    
    for chunk in chunks:
        print(f"\n--- {chunk['filename']} ({chunk['status']}) ---")
        print(f"Lines changed: {chunk['changes']} (+{chunk['additions']} -{chunk['deletions']})")
        print("Diff Preview:")
        # Print the first 200 characters of the diff so we don't flood the terminal
        print(chunk['patch'][:200] + ("..." if len(chunk['patch']) > 200 else ""))
