#!/usr/bin/env python3
"""v02: packaging audit — do the manifests, paths and install commands agree?

This is the part a "single CLAUDE.md file" story hides: a distribution package
has to keep several host tools happy at once.
"""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = (HERE / "../../repo").resolve()


def sh(*args: str) -> str:
    return subprocess.run(args, capture_output=True, text=True, check=True).stdout.strip()


def http_status(url: str) -> str:
    out = sh("curl", "-sL", "-o", "/dev/null", "-w", "%{http_code}", url)
    return out


def main() -> None:
    print("=== 1. plugin manifest ===")
    plugin = json.loads((REPO / ".claude-plugin/plugin.json").read_text())
    market = json.loads((REPO / ".claude-plugin/marketplace.json").read_text())
    print("plugin.name=", plugin.get("name"))
    print("plugin.version=", plugin.get("version"))
    print("plugin.license=", plugin.get("license"))
    print("plugin.skills=", plugin.get("skills"))
    for rel in plugin.get("skills", []):
        target = (REPO / rel).resolve()
        print(f"  path {rel!r} exists={target.exists()} has_SKILL_md={(target / 'SKILL.md').exists()}")
    print("marketplace.name=", market.get("name"))
    print("marketplace.plugins=", [p.get("name") for p in market.get("plugins", [])])
    print("marketplace.source_exists=", [(p.get("source"), (REPO / p.get("source", "")).resolve().exists()) for p in market.get("plugins", [])])

    print("\n=== 2. skill frontmatter ===")
    skill = (REPO / "skills/karpathy-guidelines/SKILL.md").read_text()
    m = re.match(r"^---\n(.*?)\n---\n", skill, re.S)
    if not m:
        print("NO_FRONTMATTER")
    else:
        for line in m.group(1).splitlines():
            print(" ", line)

    print("\n=== 3. cursor rule frontmatter ===")
    cursor = (REPO / ".cursor/rules/karpathy-guidelines.mdc").read_text()
    m = re.match(r"^---\n(.*?)\n---\n", cursor, re.S)
    print(m.group(1) if m else "NO_FRONTMATTER")

    print("\n=== 4. install commands in README ===")
    readme = (REPO / "README.md").read_text()
    for line in readme.splitlines():
        if "/plugin " in line or "curl " in line or "echo " in line:
            print(" ", line.strip())
    print("marketplace_add_owner=", re.findall(r"/plugin marketplace add ([^`\s]+)", readme))
    print("plugin_install_ref=", re.findall(r"/plugin install ([^`\s]+)", readme))

    print("\n=== 5. same-file checks (activation semantics) ===")
    # A skill is advertised by metadata and loaded on demand; CLAUDE.md and the
    # Cursor rule are always-on. Same text, different context cost.
    print("CLAUDE.md heading:", (REPO / "CLAUDE.md").read_text().splitlines()[0])
    print("SKILL.md heading:", [l for l in (REPO / "skills/karpathy-guidelines/SKILL.md").read_text().splitlines() if l.startswith("# ")][0])
    print("CURSOR.mdc heading:", [l for l in cursor.splitlines() if l.startswith("# ")][0])
    print("CURSOR.md says manual sync required:", "keep" in (REPO / "CURSOR.md").read_text().lower() and "in sync" in (REPO / "CURSOR.md").read_text().lower())

    print("\n=== 6. install URL reachability (redirects allowed) ===")
    urls = {
        "old_org_raw_CLAUDE": "https://raw.githubusercontent.com/forrestchang/andrej-karpathy-skills/main/CLAUDE.md",
        "new_org_raw_CLAUDE": "https://raw.githubusercontent.com/multica-ai/andrej-karpathy-skills/main/CLAUDE.md",
        "old_org_repo": "https://github.com/forrestchang/andrej-karpathy-skills",
        "new_org_repo": "https://github.com/multica-ai/andrej-karpathy-skills",
    }
    for name, url in urls.items():
        print(f"{name}={http_status(url)}")


if __name__ == "__main__":
    main()
