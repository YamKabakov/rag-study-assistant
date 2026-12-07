#!/usr/bin/env python3
"""Create the milestones, labels and issues in BUILD_PLAN.md on a GitHub repo.

Needs the GitHub CLI (`gh`), signed in with `gh auth login`.

    python create_github_issues.py --repo YamKabakov/rag-study-assistant --dry-run
    python create_github_issues.py --repo YamKabakov/rag-study-assistant --start 2026-12-21

Safe to re-run: milestones, labels and issues that already exist (same title) are skipped.
"""

import argparse
import json
import re
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

LABEL_COLORS = {
    "infra": "6e7781",
    "learning": "fbca04",
    "ingest": "1d76db",
    "retrieval": "0e8a16",
    "generation": "5319e7",
    "eval": "d93f0b",
    "ui": "c5def5",
    "docs": "bfd4f2",
}


def parse_plan(text):
    milestones = []
    current_ms = None
    current_issue = None

    def close_issue():
        nonlocal current_issue
        if current_issue is not None:
            current_issue["body"] = "\n".join(current_issue["body"]).strip()
            current_ms["issues"].append(current_issue)
            current_issue = None

    for line in text.splitlines():
        m = re.match(r"^## Milestone:\s*(.+)$", line)
        if m:
            close_issue()
            current_ms = {"title": m.group(1).strip(), "due": None, "description": "", "issues": []}
            milestones.append(current_ms)
            continue
        if current_ms is None:
            continue
        m = re.match(r"^### (.+)$", line)
        if m:
            close_issue()
            current_issue = {"title": m.group(1).strip(), "labels": [], "body": []}
            continue
        if current_issue is None:
            if line.startswith("due:"):
                current_ms["due"] = int(line.split(":", 1)[1])
            elif line.startswith("description:"):
                current_ms["description"] = line.split(":", 1)[1].strip()
            continue
        if not current_issue["body"] and not current_issue["labels"] and line.startswith("labels:"):
            current_issue["labels"] = [s.strip() for s in line.split(":", 1)[1].split(",") if s.strip()]
            continue
        current_issue["body"].append(line)
    close_issue()
    return milestones


def gh(args, input_text=None):
    result = subprocess.run(["gh", *args], input=input_text, capture_output=True, text=True)
    if result.returncode != 0:
        sys.exit(f"gh {' '.join(args[:3])} failed:\n{result.stderr}")
    return result.stdout


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True, help="owner/name")
    parser.add_argument("--start", default="2026-12-21", help="Monday of Week 0 (YYYY-MM-DD)")
    parser.add_argument("--plan", default=str(Path(__file__).with_name("BUILD_PLAN.md")))
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    start = date.fromisoformat(args.start)
    milestones = parse_plan(Path(args.plan).read_text(encoding="utf-8"))
    total = sum(len(ms["issues"]) for ms in milestones)
    print(f"{len(milestones)} milestones, {total} issues, Week 0 starts {start}")

    if args.dry_run:
        for ms in milestones:
            due = start + timedelta(days=ms["due"])
            print(f"\n{ms['title']}  (due {due})")
            for issue in ms["issues"]:
                print(f"  - {issue['title']}  [{', '.join(issue['labels'])}]")
        return

    # Labels
    for name, color in LABEL_COLORS.items():
        gh(["label", "create", name, "--color", color, "--force", "--repo", args.repo])

    # Milestones
    existing = json.loads(gh(["api", f"repos/{args.repo}/milestones?state=all&per_page=100"]))
    existing_titles = {m["title"] for m in existing}
    for ms in milestones:
        if ms["title"] in existing_titles:
            continue
        due = start + timedelta(days=ms["due"])
        gh([
            "api", f"repos/{args.repo}/milestones", "-X", "POST",
            "-f", f"title={ms['title']}",
            "-f", f"description={ms['description']}",
            "-f", f"due_on={due.isoformat()}T23:59:59Z",
        ])
        print(f"milestone: {ms['title']}")

    # Issues, in plan order so issue numbers follow the build order
    have = json.loads(gh(["issue", "list", "--repo", args.repo, "--state", "all",
                          "--limit", "1000", "--json", "title"]))
    have_titles = {i["title"] for i in have}
    for ms in milestones:
        for issue in ms["issues"]:
            if issue["title"] in have_titles:
                print(f"skip (exists): {issue['title']}")
                continue
            cmd = ["issue", "create", "--repo", args.repo, "--title", issue["title"],
                   "--body-file", "-", "--milestone", ms["title"]]
            for label in issue["labels"]:
                cmd += ["--label", label]
            gh(cmd, input_text=issue["body"])
            print(f"issue: {issue['title']}")


if __name__ == "__main__":
    main()
