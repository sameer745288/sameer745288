#!/usr/bin/env python3
"""Build a public-only GitHub metrics cards; no private repository data."""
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

FONTS = json.loads(pathlib.Path(__file__).with_name("glyphs.json").read_text(encoding="utf-8"))
PAPER, SHEET, INK, MUSTARD, TEAL, MINT, BUTTER, PEACH = "#f5efdf", "#fdf9ed", "#1d1a16", "#edb73c", "#1f6c68", "#c2ede4", "#fbeac0", "#fbdcba"

def width(s, f, z):
    font = FONTS[f]
    return sum(font["g"].get(c, font["g"]["?"])[0] for c in s) * z / font["upm"]

def text(x, y, s, f, z, fill=INK, end=False):
    font = FONTS[f]
    k = z / font["upm"]
    if end:
        x -= width(s, f, z)
    out, advance = [], 0
    for c in s:
        adv, d = font["g"].get(c, font["g"]["?"])
        if d:
            out.append(f'<path transform="translate({advance} 0)" d="{d}"/>')
        advance += adv
    return f'<g fill="{fill}" transform="translate({x:.1f} {y}) scale({k:.5f} {-k:.5f})">{"".join(out)}</g>'

def card(title, note, body, label):
    head = text(40, 74, title, "h", 44) + text(40 + width(title, "h", 44), 74, ".", "h", 44, MUSTARD) + text(548, 72, note, "c", 30, TEAL, True)
    css = ('<style>.bar{transform-box:fill-box;transform-origin:left;animation:grow 1.2s ease-out both}'
           '@keyframes grow{from{transform:scaleX(0)}}@media(prefers-reduced-motion:reduce){.bar{animation:none}}</style>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="600" height="470" viewBox="0 0 600 470" role="img" aria-label="{esc(label)}">{css}'
            f'<rect x="16" y="16" width="576" height="446" fill="{INK}" opacity=".16"/>'
            f'<rect x="8" y="8" width="576" height="446" fill="{SHEET}" stroke="{INK}" stroke-width="3"/>{head}{body}</svg>\n')

def render_numbers(profile, repos, updated):
    original = [r for r in repos if not r["fork"] and r["name"] != USER]
    counts = [("public repos", len(repos), MINT), ("projects, not forks", len(original), BUTTER),
              ("stars on those", sum(r["stargazers_count"] for r in original), PEACH), ("followers", profile["followers"], "#fffaee")]
    body = ""
    for i, (label, value, tone) in enumerate(counts):
        x, y = 36 + (i % 2) * 266, 112 + (i // 2) * 148
        body += (f'<g transform="rotate({(-1, .8, .7, -.9)[i]} {x + 123} {y + 62})">'
                 f'<rect x="{x + 6}" y="{y + 6}" width="246" height="124" fill="{INK}" opacity=".14"/>'
                 f'<rect x="{x}" y="{y}" width="246" height="124" fill="{tone}" stroke="{INK}" stroke-width="3"/>'
                 f'<rect x="{x + 84}" y="{y - 11}" width="78" height="22" fill="{MUSTARD}" opacity=".75"/>'
                 + text(x + 22, y + 76, str(value), "h", 62) + text(x + 22, y + 108, label, "c", 28, TEAL) + "</g>")
    body += text(40, 428, f"updated {updated} UTC", "m", 17, TEAL)
    summary = ", ".join(f"{value} {label}" for label, value, _ in counts)
    return card("The numbers", "public only", body, f"GitHub numbers: {summary}. Updated {updated}.")

def render_languages(languages):
    total = sum(languages.values())
    top = languages.most_common(5)
    other = total - sum(v for _, v in top)
    if other:
        top.append(("Other", other))
    colors = [TEAL, MUSTARD, "#70d8c7", PEACH, "#c8553d", "#b9ae98"]
    body, summary = "", []
    for i, (name, value) in enumerate(top if total else []):
        y = 108 + i * 49
        share = value / total
        body += (text(40, y + 22, name[:13], "b", 23)
                 + f'<rect x="212" y="{y + 2}" width="262" height="26" rx="6" fill="{PAPER}" stroke="{INK}" stroke-width="2.5"/>'
                 + f'<rect class="bar" style="animation-delay:{i * .1:.1f}s" x="212" y="{y + 2}" width="{max(8, 262 * share):.1f}" height="26" rx="6" fill="{colors[i]}" stroke="{INK}" stroke-width="2.5"/>'
                 + text(550, y + 22, f"{share * 100:.1f}%", "m", 19, INK, True))
        summary.append(f"{name} {share * 100:.1f}%")
    if not total:
        body = text(40, 150, "No language data yet.", "b", 23)
    body += text(40, 428, "by bytes of code, not skill level", "c", 28, TEAL)
    return card("Languages", "my own projects", body, "Languages in public non-fork projects: " + (", ".join(summary) or "none yet"))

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
    dest = pathlib.Path("assets/generated/numbers.svg")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(render_numbers(profile, repos, updated), encoding="utf-8")
    dest.with_name("languages.svg").write_text(render_languages(languages), encoding="utf-8")

if __name__ == "__main__":
    import urllib.parse
    main()
