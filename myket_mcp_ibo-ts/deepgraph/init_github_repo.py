"""
DeepGraph Repository Publisher
==============================
Initializes myket_mcp_ibo-ts (or any sibling MCP under DeepGraph) as a dedicated,
modular Git repository and publishes it to GitHub (private or public).
"""

import sys
import subprocess
import argparse
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def run_cmd(cmd: list, cwd: Path = BASE_DIR) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)


def setup_standalone_repo(repo_name: str = "ibo-ts-myket-mcp", visibility: str = "private"):
    print(f"\n[DEEPGRAPH] Initializing standalone repository: {repo_name} (Visibility: {visibility})")

    # Check gh cli
    gh_check = run_cmd(["gh", "--version"])
    has_gh = gh_check.returncode == 0

    if has_gh:
        print("[+] GitHub CLI (gh) detected.")
        prompt_cmd = [
            "gh", "repo", "create", repo_name,
            f"--{visibility}",
            "--description", "Myket Platform & Compliance MCP Server for IBO-TS (DeepGraph Node)",
            "--source=.",
            "--remote=origin",
            "--push"
        ]
        print(f"[ACTION] To push automatically to GitHub via gh CLI, run:")
        print(f"  cd {BASE_DIR} && {' '.join(prompt_cmd)}")
    else:
        print("[!] GitHub CLI (gh) not detected in PATH.")
        print(f"[ACTION] Manual Git setup steps:")
        print(f"  1. cd {BASE_DIR}")
        print(f"  2. git init")
        print(f"  3. git add .")
        print(f"  4. git commit -m 'feat: initial release of {repo_name}'")
        print(f"  5. git remote add origin https://github.com/<YOUR_USER>/{repo_name}.git")
        print(f"  6. git push -u origin main")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Publish MCP to dedicated GitHub Repo")
    parser.add_argument("--name", default="ibo-ts-myket-mcp", help="GitHub repo name")
    parser.add_argument("--visibility", choices=["private", "public"], default="private", help="Repo visibility")
    args = parser.parse_args()

    setup_standalone_repo(args.name, args.visibility)

