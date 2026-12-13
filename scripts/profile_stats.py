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
    counts = [
        ("PUBLIC REPOS", len(repos)),
        ("NON-FORK PROJECTS", len(original)),
        ("STARS RECEIVED", sum(r["stargazers_count"] for r in original)),
        ("FOLLOWERS", profile["followers"]),
    ]
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="325" viewBox="0 0 1000 325" role="img" aria-label="Public GitHub metrics and repository language composition">',
             '<rect x="1" y="1" width="998" height="323" rx="15" fill="#101114" stroke="#34353a" stroke-width="2"/>',
             '<g font-family="DejaVu Sans Mono,monospace">',
             '<circle cx="27" cy="26" r="4" fill="#ff484d"/><text x="40" y="30" font-size="14" fill="#b5b6bc">PUBLIC GITHUB METRICS</text>',
             f'<text x="973" y="30" text-anchor="end" font-size="12" fill="#b5b6bc">UTC {esc(updated)}</text>']
    for i, (label, val) in enumerate(counts):
        x = 22 + i * 241
        parts.append(f'<rect x="{x}" y="48" width="232" height="83" rx="8" fill="#191b1f" stroke="#34353a"/><text x="{x+15}" y="71" font-size="12" fill="#b5b6bc">{esc(label)}</text><text x="{x+15}" y="112" font-size="31" font-weight="bold" fill="#f5f5f5">{val}</text>')
    parts.append('<text x="24" y="157" font-size="13" fill="#b5b6bc">LANGUAGES / PUBLIC NON-FORK PROJECTS</text>')
    total = sum(languages.values())
    top = languages.most_common(5)
    other = total - sum(v for _, v in top)
    if other:
        top.append(("Other", other))
    colors = ["#ff484d","#d3d4d8","#9da0aa","#727681","#555964","#383c44"]
    if total:
        pos = 24.0
        for i, (label, value) in enumerate(top):
            width = 952 * value / total
            parts.append(f'<rect x="{pos:.2f}" y="171" width="{width:.2f}" height="13" fill="{colors[i]}"/>')
            pos += width
            x = 24 + (i % 3) * 320
            y = 211 + (i // 3) * 31
            parts.append(f'<circle cx="{x+5}" cy="{y-4}" r="4" fill="{colors[i]}"/><text x="{x+17}" y="{y}" font-size="13" fill="#e9eaec">{esc(label[:23])} {100*value/total:.1f}%</text>')
    else:
        parts.append('<text x="24" y="210" font-size="14" fill="#b5b6bc">No language data yet.</text>')
    parts.append('<path d="M24 264H976" stroke="#34353a"/><text x="24" y="286" font-size="12" fill="#a0a2a9">Language bytes, not proficiency. Forks and this profile repo are excluded.</text><text x="24" y="305" font-size="12" fill="#a0a2a9">Data source: GitHub public REST API / refreshed daily.</text></g></svg>')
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
