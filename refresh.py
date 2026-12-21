"""Build the public profile from GitHub's public repositories endpoint."""
from collections import Counter
from datetime import datetime, timezone
from html import escape
import json
from pathlib import Path
import re
import time
from urllib.request import urlopen
from urllib.error import URLError

USER = "bigturtle679"
START, END = "<!-- metrics:start -->", "<!-- metrics:end -->"


def repositories():
    for page in range(1, 101):
        url = f"https://api.github.com/users/{USER}/repos?type=owner&per_page=100&page={page}"
        for attempt in range(3):
            try:
                with urlopen(url, timeout=20) as response:
                    rows = json.load(response)
                break
            except (URLError, TimeoutError):
                if attempt == 2:
                    raise
                time.sleep(2 ** attempt)
        if not isinstance(rows, list):
            raise ValueError("Invalid API response")
        yield from rows
        if len(rows) < 100:
            return
    raise ValueError("Incomplete pagination")


def summarize(rows):
    projects = {}
    for row in rows:
        if row["private"] or row["fork"] or row["archived"] or row["name"] == USER:
            continue
        name = row["name"]
        if row["owner"]["login"] != USER or not re.fullmatch(r"[A-Za-z0-9_.-]+", name):
            raise ValueError("Unexpected repository")
        if row["pushed_at"]:
            datetime.fromisoformat(row["pushed_at"])
            projects[name] = row
    if not projects:
        raise ValueError("Refusing to publish empty data")
    languages = Counter(p["language"] for p in projects.values() if p["language"])
    recent = sorted(projects, key=lambda n: projects[n]["pushed_at"], reverse=True)[:3]
    return len(projects), languages, [(n, projects[n]["pushed_at"][:10]) for n in recent]


def render(source, rows, day):
    count, languages, recent = summarize(rows)
    if source.count(START) != 1 or source.count(END) != 1:
        raise ValueError("Missing or duplicate activity markers")
    top, tail = source.split(START)
    _, bottom = tail.split(END)
    lines = ["![Primary languages across public projects](activity.svg)", "",
             "| Latest pushes | Date (UTC) |", "| --- | ---: |"]
    for name, date in recent:
        lines.append(f"| [{name}](https://github.com/{USER}/{name}) | {date} |")
    lines += ["", f"Updated {day} UTC · Excludes forks, archived repositories and this profile."]
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 148" width="960" height="148" font-family="Arial,sans-serif" fill="#e3efff">',
           '<rect width="960" height="148" rx="16" fill="#0b192b"/>',
           f'<text x="30" y="43" font-size="24" font-weight="bold">{count} public projects</text>',
           '<text x="928" y="43" text-anchor="end" font-size="19" fill="#a6bed8">By primary language</text>']
    groups = languages.most_common(3)
    other = count - sum(n for _, n in groups)
    if other:
        groups.append(("Other", other))
    x = 30
    for i, (label, n) in enumerate(groups):
        color = ["#47e3d2", "#5caaff", "#bb9aff", "#91a6bd"][i]
        w = 900 * n / count
        svg.append(f'<rect x="{x}" y="68" width="{max(1,w-3)}" height="15" rx="4" fill="{color}"/>')
        svg.append(f'<text x="{30+225*i}" y="120" font-size="19" fill="{color}">{escape(label[:16])} · {n}</text>')
        x += w
    return top + START + "\n" + "\n".join(lines) + "\n" + END + bottom, "\n".join(svg + ["</svg>"])


if __name__ == "__main__":
    readme = Path("README.md")
    md, svg = render(readme.read_text(encoding="utf8"), repositories(), datetime.now(timezone.utc).date())
    Path("activity.svg").write_text(svg, encoding="utf8")
    readme.write_text(md, encoding="utf8")
