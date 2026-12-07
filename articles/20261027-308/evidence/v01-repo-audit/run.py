#!/usr/bin/env python3
"""v01: structural audit of multica-ai/andrej-karpathy-skills.

Answers, with numbers instead of impressions:
  1. How big is the repository really, and how big is the payload?
  2. Is the "single file" actually duplicated across distribution targets?
  3. Is there a LICENSE file, and what does GitHub report?
  4. What do the public counters (stars/forks/commits/PRs) say?
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path

import tiktoken

HERE = Path(__file__).resolve().parent
REPO = (HERE / "../../repo").resolve()
REPO_SLUG = "multica-ai/andrej-karpathy-skills"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sh(*args: str) -> str:
    return subprocess.run(args, capture_output=True, text=True, check=True).stdout.strip()


def gh_json(path: str) -> dict:
    return json.loads(sh("gh", "api", path))


def main() -> None:
    print("=== 1. file inventory (excluding .git) ===")
    files = sorted(p for p in REPO.rglob("*") if p.is_file() and ".git" not in p.parts)
    text_bytes = 0
    for p in files:
        b = p.stat().st_size
        text_bytes += b
        print(f"{b:>6}  {p.relative_to(REPO)}")
    print(f"file_count={len(files)} total_text_bytes={text_bytes}")

    print("\n=== 2. payload vs package ===")
    core = REPO / "CLAUDE.md"
    core_bytes = core.stat().st_size
    core_lines = len(core.read_text().splitlines())
    enc = tiktoken.get_encoding("cl100k_base")
    core_tokens = len(enc.encode(core.read_text()))
    print(f"CLAUDE.md bytes={core_bytes} lines={core_lines} cl100k_tokens={core_tokens}")
    print(f"payload_share_of_text={core_bytes / text_bytes:.3%}")

    print("\n=== 3. duplication across distribution targets ===")
    start = re.compile(r"^## 1\. Think Before Coding", re.M)
    end = re.compile(r"Weak criteria", re.M)
    targets = {
        "CLAUDE.md": REPO / "CLAUDE.md",
        "skills/karpathy-guidelines/SKILL.md": REPO / "skills/karpathy-guidelines/SKILL.md",
        ".cursor/rules/karpathy-guidelines.mdc": REPO / ".cursor/rules/karpathy-guidelines.mdc",
    }
    digests = {}
    for name, path in targets.items():
        text = path.read_text()
        m1, m2 = start.search(text), end.search(text)
        if not m1 or not m2:
            print(f"{name}: section markers NOT found")
            continue
        # include the sentence containing "Weak criteria"
        tail = text[m2.start():].splitlines()[0]
        block = text[m1.start():m2.start()] + tail + "\n"
        digests[name] = sha256(block.encode())
        print(f"{name}: bytes={len(block.encode())} sha256={digests[name][:16]}")
    unique = set(digests.values())
    print(f"unique_core_variants={len(unique)} (1 means byte-identical core)")
    print(f"core_block_bytes={len(block.encode())} duplicated_core_bytes={len(block.encode()) * len(digests)}")
    print(f"three_targets_total_bytes={sum(len(targets[n].read_text().encode()) for n in targets)}")

    print("\n=== 4. license ===")
    lic = [str(p.relative_to(REPO)) for p in REPO.rglob("*") if "LICENSE" in p.name.upper() and ".git" not in p.parts]
    print(f"license_files={lic or 'NONE'}")
    print(f"README_mentions_MIT={'MIT' in (REPO / 'README.md').read_text()}")
    meta = gh_json(f"repos/{REPO_SLUG}")
    print(f"github_api_license={meta.get('license')}")

    print("\n=== 5. public counters ===")
    for k in ("stargazers_count", "forks_count", "subscribers_count", "open_issues_count", "size", "created_at", "pushed_at"):
        print(f"{k}={meta.get(k)}")
    commits = json.loads(sh("gh", "api", f"repos/{REPO_SLUG}/commits?per_page=100"))
    print(f"commits_on_main_sampled={len(commits)}")
    prs = json.loads(sh("gh", "pr", "list", "--repo", REPO_SLUG, "--state", "all", "--limit", "300", "--json", "number,state"))
    print(f"pr_total={len(prs)} open={sum(1 for p in prs if p['state'] == 'OPEN')} closed={sum(1 for p in prs if p['state'] == 'CLOSED')} merged={sum(1 for p in prs if p['state'] == 'MERGED')}")
    print(f"issues_feature={sh('gh', 'api', f'repos/{REPO_SLUG}').count(chr(34) + 'has_issues' + chr(34)) > 0}")
    # issues are disabled; confirm via API
    print(f"has_issues={meta.get('has_issues')}")

    print("\n=== 6. README install references vs actual owner ===")
    readme = (REPO / "README.md").read_text()
    refs = sorted(set(re.findall(r"(?:github\.com|raw\.githubusercontent\.com)/([A-Za-z0-9_.-]+)/andrej-karpathy-skills", readme)))
    print(f"readme_owner_refs={refs}")
    print(f"actual_owner={REPO_SLUG.split('/')[0]}")


if __name__ == "__main__":
    main()
