#!/usr/bin/env python3
"""v03: peer benchmark — how unusual is 224k stars for a 2.3KB prompt?

Uses the same GitHub API snapshot for all repos so the comparison is apples to
apples. `size` is the repository size in KB reported by GitHub.
"""
from __future__ import annotations

import json
import subprocess

REPOS = [
    "multica-ai/andrej-karpathy-skills",
    "anthropics/skills",
    "obra/superpowers",
    "agentsmd/agents.md",
    "multica-ai/multica",
]


def gh(path: str) -> dict:
    out = subprocess.run(["gh", "api", path], capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def main() -> None:
    print(f"{'repo':38} {'stars':>8} {'forks':>7} {'watch':>6} {'KB':>8} {'star/KB':>9} {'fork%':>7} {'created':>12}")
    for slug in REPOS:
        d = gh(f"repos/{slug}")
        stars = d["stargazers_count"]
        forks = d["forks_count"]
        size = max(d["size"], 1)
        print(
            f"{slug:38} {stars:>8} {forks:>7} {d['subscribers_count']:>6} "
            f"{size:>8} {stars / size:>9.1f} {forks / stars * 100:>6.1f}% {d['created_at'][:10]:>12}"
        )

    print("\nratio multica/andrej vs anthropics/skills:", round(
        gh("repos/multica-ai/andrej-karpathy-skills")["stargazers_count"]
        / gh("repos/anthropics/skills")["stargazers_count"], 2))


if __name__ == "__main__":
    main()
