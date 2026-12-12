#!/usr/bin/env python3
"""Auto-syncs Manager02087's latest 6 public repositories into assets/latest_repos.svg and README.md."""

from datetime import datetime
import html
import json
import os
import re
import urllib.request
import xml.etree.ElementTree as ET

USERNAME = os.getenv("GITHUB_USERNAME", "Manager02087")
EXCLUDE_REPOS = {USERNAME.lower(), f"{USERNAME.lower()}.github.io"}
MAX_REPOS = 6

README_PATH = "README.md"
SVG_PATH = os.path.join("assets", "latest_repos.svg")

FONT = "'Segoe UI', -apple-system, BlinkMacSystemFont, Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"

LANG_COLORS = {
    "Python": "#3572A5",
    "Jupyter Notebook": "#DA5B0B",
    "TypeScript": "#3178C6",
    "JavaScript": "#F1E05A",
    "SQL": "#E5C158",
    "HTML": "#E34C26",
    "CSS": "#563D7C",
    "Dart": "#00B4AB",
    "Kotlin": "#A97BFF",
}


def esc(text: str) -> str:
    return html.escape(str(text), quote=True)


def fetch_repos(username: str) -> list[dict]:
    url = f"https://api.github.com/users/{username}/repos?sort=pushed&direction=desc&per_page=30&type=owner"
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "Manager02087-Profile-AutoSync",
    }
    token = os.getenv("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    filtered = [
        r for r in data
        if not r.get("private")
        and not r.get("fork")
        and r.get("name", "").lower() not in EXCLUDE_REPOS
    ]
    return filtered[:MAX_REPOS]


def format_date(iso_str: str) -> str:
    if not iso_str:
        return "Active"
    try:
        dt = datetime.strptime(iso_str[:10], "%Y-%m-%d")
        return dt.strftime("%b %d, %Y")
    except ValueError:
        return iso_str[:10]


def render_latest_repos_svg(repos: list[dict]) -> str:
    rows = max(1, (len(repos) + 1) // 2)
    height = 50 + rows * 87
    cells = []

    for idx, repo in enumerate(repos):
        col = idx % 2
        row = idx // 2
        x = col * 568
        y = 50 + row * 87

        name = repo.get("name", "Untitled")
        short_name = name if len(name) <= 27 else name[:24] + "..."
        lang = repo.get("language") or "Data / Docs"
        short_lang = "Jupyter" if lang == "Jupyter Notebook" else lang
        lcol = LANG_COLORS.get(lang, "#E5C158")
        stars = int(repo.get("stargazers_count", 0))
        star_badge = f"★ {stars}" if stars > 0 else "Public"
        date_s = format_date(repo.get("pushed_at") or repo.get("updated_at", ""))
        desc = (repo.get("description") or "Public repository on GitHub.").strip()
        short_desc = desc if len(desc) <= 68 else desc[:65] + "..."

        cells.append(f"""  <g transform="translate({x}, {y})">
    <rect width="552" height="75" rx="12" fill="url(#rBg)" stroke="#24324B" stroke-width="1.2" />
    <circle cx="20" cy="25" r="4.5" fill="{lcol}" />
    <text x="34" y="30" font-family="{FONT}" font-size="14.5" font-weight="700" fill="#F8FAFC">{esc(short_name)}</text>
    <text x="534" y="29" text-anchor="end" font-family="{MONO}" font-size="11" fill="#94A3B8">{esc(short_lang)} · {esc(star_badge)} · {esc(date_s)}</text>
    <text x="20" y="55" font-family="{FONT}" font-size="12.5" fill="#94A3B8">{esc(short_desc)}</text>
  </g>""")

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1120 {height}" width="1120" height="{height}" role="img" aria-label="Latest GitHub Repositories Auto-Synced">
  <defs>
    <linearGradient id="rBg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#111C33" />
      <stop offset="100%" stop-color="#090F1D" />
    </linearGradient>
  </defs>
  <rect x="0" y="0" width="1120" height="38" rx="10" fill="#111C33" stroke="#24324B" stroke-width="1.1" />
  <circle cx="20" cy="19" r="4.5" fill="#22C55E" />
  <text x="34" y="23" font-family="{MONO}" font-size="11.5" font-weight="700" fill="#E2E8F0" letter-spacing="0.9">LIVE REPOSITORY FEED · AUTO-SYNCED VIA GITHUB ACTIONS</text>
  <text x="1102" y="23" text-anchor="end" font-family="{MONO}" font-size="11" fill="#E5C158">Syncs every 6 hours · {esc(USERNAME)}</text>

{chr(10).join(cells)}
</svg>
"""


def render_quick_links(repos: list[dict]) -> str:
    links = [
        f'  <a href="{esc(r["html_url"])}"><code>↗ {esc(r["name"])}</code></a>'
        for r in repos
    ]
    return '<p align="center">\n' + " &nbsp;·&nbsp;\n".join(links) + "\n</p>"


def update_files(repos: list[dict]) -> None:
    os.makedirs(os.path.dirname(SVG_PATH), exist_ok=True)
    svg_xml = render_latest_repos_svg(repos)
    ET.fromstring(svg_xml)
    with open(SVG_PATH, "w", encoding="utf-8") as f:
        f.write(svg_xml)

    with open(README_PATH, "r", encoding="utf-8") as f:
        readme = f.read()

    replacement = f"<!-- LATEST_REPOS_START -->\n{render_quick_links(repos)}\n<!-- LATEST_REPOS_END -->"
    pattern = re.compile(r"<!-- LATEST_REPOS_START -->.*?<!-- LATEST_REPOS_END -->", re.DOTALL)
    if not pattern.search(readme):
        raise RuntimeError("Missing LATEST_REPOS markers in README.md")

    updated = pattern.sub(replacement, readme, count=1)
    with open(README_PATH, "w", encoding="utf-8") as f:
        f.write(updated)


def main() -> None:
    repos = fetch_repos(USERNAME)
    if repos:
        update_files(repos)
        print(f"Synced {len(repos)} repositories to {SVG_PATH} and {README_PATH}.")


if __name__ == "__main__":
    main()
