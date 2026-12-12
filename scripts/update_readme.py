#!/usr/bin/env python3
"""Auto-updates the Latest Repositories section in README.md using the GitHub API."""

import json
import os
import re
import urllib.request
from datetime import datetime

USERNAME = os.environ.get("GITHUB_USERNAME", "Manager02087")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
README_PATH = os.environ.get("README_PATH", "README.md")
MAX_REPOS = int(os.environ.get("MAX_REPOS", "6"))

# Repositories to exclude from the auto-updated project feed
EXCLUDED_REPOS = {
    USERNAME.lower(),
    f"{USERNAME.lower()}.github.io",
    "desktop-tutorial",
}

START_MARKER = "<!-- AUTO-PROJECTS:START -->"
END_MARKER = "<!-- AUTO-PROJECTS:END -->"


def fetch_public_repos() -> list[dict]:
    url = f"https://api.github.com/users/{USERNAME}/repos?type=owner&sort=pushed&per_page=100"
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{USERNAME}-profile-updater",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"

    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        repos = json.loads(resp.read().decode("utf-8"))

    filtered = [
        r
        for r in repos
        if not r.get("private")
        and not r.get("fork")
        and not r.get("archived")
        and r.get("name", "").lower() not in EXCLUDED_REPOS
    ]
    return filtered[:MAX_REPOS]


def format_date(iso_str: str) -> str:
    if not iso_str:
        return "—"
    dt = datetime.strptime(iso_str[:10], "%Y-%m-%d")
    return dt.strftime("%b %d, %Y")


def build_projects_markdown(repos: list[dict]) -> str:
    if not repos:
        return "_No public repositories found._"

    lines = [
        "| Repository | Stack | Updated | Overview |",
        "| :--- | :--- | :--- | :--- |",
    ]
    for r in repos:
        name = r["name"]
        html_url = r["html_url"]
        lang = r.get("language") or "Docs / SQL"
        stars = r.get("stargazers_count", 0)
        star_text = f" · ★ {stars}" if stars > 0 else ""
        updated = format_date(r.get("pushed_at", ""))
        desc = (r.get("description") or "Active project repository — open to inspect code & notebooks.").strip()
        desc = desc.replace("|", "\\|").replace("\n", " ")

        lines.append(
            f'| <a href="{html_url}"><strong>{name}</strong></a>{star_text} '
            f"| `{lang}` | {updated} | {desc} |"
        )

    sync_time = datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")
    lines.append("")
    lines.append(f"<sub>⚡ Automatically synced with GitHub repositories · Last checked: {sync_time}</sub>")
    return "\n".join(lines)


def update_readme(content: str, block: str) -> str:
    pattern = re.compile(
        rf"({re.escape(START_MARKER)})(.*?)({re.escape(END_MARKER)})",
        flags=re.DOTALL,
    )
    if not pattern.search(content):
        raise ValueError(f"Markers {START_MARKER} ... {END_MARKER} not found in {README_PATH}")
    return pattern.sub(rf"\1\n\n{block}\n\n\3", content, count=1)


def main() -> None:
    repos = fetch_public_repos()
    new_block = build_projects_markdown(repos)

    with open(README_PATH, "r", encoding="utf-8") as f:
        old_readme = f.read()

    new_readme = update_readme(old_readme, new_block)
    if new_readme != old_readme:
        with open(README_PATH, "w", encoding="utf-8") as f:
            f.write(new_readme)
        print(f"Updated {README_PATH} with {len(repos)} repositories.")
    else:
        print("README.md is already up to date.")


if __name__ == "__main__":
    main()
