#!/usr/bin/env python3
"""Build a public-only GitHub metrics card; no private repository data."""
import collections
import datetime
import html
import json
import pathlib
import urllib.request

USER = "sameer745288"
API = "https://api.github.com"

def get(path):
    req = urllib.request.Request(API + path, headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": "dev-sam-public-profile",
        "X-GitHub-Api-Version": "2022-11-28",
    })
    with urllib.request.urlopen(req, timeout=25) as response:
        return json.load(response)

def esc(value):
    return html.escape(str(value), quote=True)

def render(profile, repos, languages, updated):
    original = [r for r in repos if not r["fork"] and r["name"] != USER]
    counts = [("Public repos", len(repos)), ("Non-fork projects", len(original)),
              ("Stars on non-forks", sum(r["stargazers_count"] for r in original)),
              ("Followers", profile["followers"])]
    style = """<style>.bg{fill:#fdf9ed;stroke:#ddd8cb}.card{fill:#fffdf8;stroke:#414343}.text{fill:#161718}.muted{fill:#373d3e}.track{fill:#e8e4d9}@media(prefers-color-scheme:dark){.bg{fill:#1c1e20;stroke:#474946}.card{fill:#282c2d;stroke:#737878}.text{fill:#f5f3e9}.muted{fill:#c9c7be}.track{fill:#414748}}</style>"""
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="600" height="510" viewBox="0 0 600 510" role="img" aria-label="Public GitHub activity and language composition">', style,
             '<rect x="1" y="1" width="598" height="508" rx="20" class="bg"/>',
             '<g font-family="Nunito Sans, Trebuchet MS, Arial, sans-serif">',
             '<circle cx="27" cy="31" r="7" fill="#57bec3"/><text x="43" y="38" font-size="25" font-weight="800" class="text">A little progress every day.</text>']
    for i, (label, val) in enumerate(counts):
        x, y = 18 + (i % 2) * 286, 56 + (i // 2) * 91
        parts.append(f'<rect x="{x}" y="{y}" width="278" height="83" rx="13" class="card"/><text x="{x+15}" y="{y+25}" font-size="20" class="muted">{esc(label)}</text><text x="{x+15}" y="{y+65}" font-size="38" font-weight="800" class="text">{val}</text>')
    parts.append('<text x="20" y="266" font-size="24" font-weight="800" class="text">Languages in my public projects</text>')
    total = sum(languages.values())
    top = languages.most_common(5)
    other = total - sum(v for _, v in top)
    if other:
        top.append(("Other", other))
    colors = ["#57bec3", "#ffe6a6", "#8caf9b", "#b39cc9", "#e3ad8b", "#8c969e"]
    if total:
        pos = 20.0
        for i, (label, value) in enumerate(top):
            width = 560 * value / total
            parts.append(f'<rect x="{pos:.2f}" y="285" width="{width:.2f}" height="16" fill="{colors[i]}"/>')
            pos += width
            x, y = 20 + (i % 2) * 286, 333 + (i // 2) * 35
            parts.append(f'<circle cx="{x+6}" cy="{y-6}" r="6" fill="{colors[i]}" stroke="#737878"/><text x="{x+21}" y="{y}" font-size="20" class="text">{esc(label[:17])} {100*value/total:.1f}%</text>')
    else:
        parts.append('<text x="20" y="333" font-size="20" class="muted">No language data yet.</text>')
    parts.append(f'<text x="20" y="450" font-size="17" class="muted">Language bytes, not proficiency.</text><text x="20" y="474" font-size="17" class="muted">Public non-fork projects only; profile repo excluded.</text><text x="20" y="495" font-size="16" class="muted">Updated {esc(updated)} UTC</text></g></svg>')
    return "\n".join(parts)

def main():
    profile = get(f"/users/{USER}")
    repos = []
    for page in range(1, 11):
        batch = get(f"/users/{USER}/repos?type=owner&per_page=100&page={page}")
        repos.extend(r for r in batch if not r["private"] and r["owner"]["login"].lower() == USER)
        if len(batch) < 100:
            break
    else:
        raise RuntimeError("Repository pagination limit reached")
    languages = collections.Counter()
    for r in repos:
        if not r["fork"] and r["name"] != USER:
            languages.update(get(f"/repos/{USER}/{urllib.parse.quote(r['name'], safe='')}/languages"))
    updated = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    dest = pathlib.Path("assets/generated/stats.svg")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(render(profile, repos, languages, updated), encoding="utf-8")

if __name__ == "__main__":
    import urllib.parse
    main()
