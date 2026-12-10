#!/usr/bin/env python3
"""Generate monochrome Fastfetch + tmux animated SVG cards for sleepyyhctrr."""

from __future__ import annotations

import datetime as dt
import html
import json
import os
import urllib.error
import urllib.request
from pathlib import Path

USERNAME = os.environ.get("GITHUB_USERNAME", "sleepyyhctrr")
TOKEN = os.environ.get("GITHUB_TOKEN", "")

ASCII_ART = [
    "          .  *       .        ",
    "       .      _..._     *     ",
    "            .'     '.         ",
    "     *     /  .-\"\"\"-.\\    .   ",
    "          |  /        \\       ",
    "          | |                 ",
    "       .  | |     .  *        ",
    "          |  \\        /   .   ",
    "           \\  '-...-'/        ",
    "       *    '._____.'    .    ",
    "     .     ~  ~   ~  ~     *  ",
    "        ~   sleepyyhctrr  ~   ",
]

THEMES = {
    "dark": {
        "bg": "#0a0a0a",
        "panel": "#111111",
        "border": "#262626",
        "border_soft": "#1f1f1f",
        "text": "#f5f5f5",
        "text_sub": "#b3b3b3",
        "dim": "#6b6b6b",
        "accent": "#ffffff",
        "bar_bg": "#222222",
        "bar_fill": "#e5e5e5",
        "dot1": "#525252",
        "dot2": "#737373",
        "dot3": "#a3a3a3",
        "swatches": ["#ffffff", "#d4d4d4", "#a3a3a3", "#737373", "#525252", "#262626"],
    },
    "light": {
        "bg": "#ffffff",
        "panel": "#f6f6f6",
        "border": "#d4d4d4",
        "border_soft": "#e5e5e5",
        "text": "#0a0a0a",
        "text_sub": "#404040",
        "dim": "#737373",
        "accent": "#000000",
        "bar_bg": "#e5e5e5",
        "bar_fill": "#171717",
        "dot1": "#a3a3a3",
        "dot2": "#737373",
        "dot3": "#404040",
        "swatches": ["#0a0a0a", "#404040", "#737373", "#a3a3a3", "#d4d4d4", "#e5e5e5"],
    },
}


def gh_request(url: str):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "sleepyyhctrr-profile-generator",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
        return None


def fetch_stats(username: str) -> dict:
    stats = {
        "repos": 0,
        "stars": 0,
        "commits": "active",
        "languages": [
            ("Python", 68),
            ("SQL", 18),
            ("TypeScript", 14),
        ],
    }

    user = gh_request(f"https://api.github.com/users/{username}")
    if isinstance(user, dict):
        stats["repos"] = int(user.get("public_repos", 0))

    repos = gh_request(
        f"https://api.github.com/users/{username}/repos?per_page=100&type=owner&sort=updated"
    )
    if isinstance(repos, list):
        stars = 0
        lang_bytes: dict[str, int] = {}
        for repo in repos:
            if not isinstance(repo, dict) or repo.get("fork"):
                continue
            stars += int(repo.get("stargazers_count", 0))
            if repo.get("name", "").lower() == username.lower():
                continue
            lang = repo.get("language")
            size = max(int(repo.get("size", 1)), 1)
            if lang:
                lang_bytes[lang] = lang_bytes.get(lang, 0) + size
        stats["stars"] = stars
        if lang_bytes:
            total = sum(lang_bytes.values())
            top = sorted(lang_bytes.items(), key=lambda kv: kv[1], reverse=True)[:3]
            stats["languages"] = [(n, max(1, round(v * 100 / total))) for n, v in top]

    commits_res = gh_request(
        f"https://api.github.com/search/commits?q=author:{username}&per_page=1"
    )
    if isinstance(commits_res, dict) and "total_count" in commits_res:
        total_commits = int(commits_res["total_count"])
        if total_commits > 0:
            stats["commits"] = str(total_commits)

    return stats


def render_svg(mode: str, stats: dict) -> str:
    t = THEMES[mode]
    today = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")

    ascii_lines = []
    y0 = 78
    for i, line in enumerate(ASCII_ART):
        escaped = html.escape(line)
        ascii_lines.append(
            f'<text x="30" y="{y0 + i * 16}" class="ascii" xml:space="preserve">{escaped}</text>'
        )

    info_rows = [
        ("field", "Data Engineering & AI"),
        ("focus", "AI Agents · ML · Automation"),
        ("stack", "Python · SQL · TypeScript · Git"),
        ("repos", f'{stats["repos"]} public'),
        ("commits", str(stats["commits"])),
        ("stars", str(stats["stars"])),
        ("status", "building & shipping"),
    ]
    info_svg = []
    iy0 = 104
    for i, (k, v) in enumerate(info_rows):
        y = iy0 + i * 22
        info_svg.append(
            f'<text x="348" y="{y}" class="k">{html.escape(k)}</text>'
            f'<text x="434" y="{y}" class="dim">:</text>'
            f'<text x="448" y="{y}" class="v">{html.escape(v)}</text>'
        )

    swatches_svg = []
    for i, col in enumerate(t["swatches"]):
        swatches_svg.append(
            f'<rect x="{348 + i * 26}" y="264" width="20" height="10" rx="2" fill="{col}"/>'
        )

    lang_svg = []
    ly0 = 356
    for i, (name, pct) in enumerate(stats["languages"][:3]):
        y = ly0 + i * 32
        bar_w = max(12, round(320 * pct / 100))
        lang_svg.append(
            f'<text x="474" y="{y}" class="v">{html.escape(name)}</text>'
            f'<text x="794" y="{y}" text-anchor="end" class="dim">{pct}%</text>'
            f'<rect x="474" y="{y + 7}" width="320" height="6" rx="3" fill="{t["bar_bg"]}"/>'
            f'<rect x="474" y="{y + 7}" width="{bar_w}" height="6" rx="3" fill="{t["bar_fill"]}"/>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="840" height="500" viewBox="0 0 840 500" role="img" aria-label="sleepyyhctrr GitHub profile">
  <style>
    text {{
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", "Courier New", monospace;
    }}
    .title {{ font-size: 11.5px; fill: {t["dim"]}; }}
    .ascii {{ font-size: 12.5px; fill: {t["accent"]}; font-weight: 700; }}
    .user {{ font-size: 13.5px; fill: {t["accent"]}; font-weight: 700; }}
    .sep {{ font-size: 12px; fill: {t["dim"]}; }}
    .k {{ font-size: 12.5px; fill: {t["accent"]}; font-weight: 700; }}
    .v {{ font-size: 12.5px; fill: {t["text_sub"]}; }}
    .dim {{ font-size: 12px; fill: {t["dim"]}; }}
    .pane-head {{ font-size: 11.5px; fill: {t["accent"]}; font-weight: 700; }}
    .prompt {{ font-size: 12px; fill: {t["accent"]}; font-weight: 700; }}
    .cmd {{ font-size: 12px; fill: {t["text"]}; }}
    .out {{ font-size: 11.5px; fill: {t["dim"]}; }}
    .status-text {{ font-size: 11px; fill: {t["dim"]}; }}
    .status-badge {{ font-size: 11px; fill: {t["accent"]}; font-weight: 700; }}

    @keyframes blink {{
      0%, 49% {{ opacity: 1; }}
      50%, 100% {{ opacity: 0; }}
    }}
    @keyframes fadeIn {{
      from {{ opacity: 0; transform: translateY(2px); }}
      to {{ opacity: 1; transform: translateY(0); }}
    }}
    .cursor {{ animation: blink 1.1s steps(1) infinite; }}
    .l1 {{ opacity: 0; animation: fadeIn 0.4s ease forwards 0.2s; }}
    .l2 {{ opacity: 0; animation: fadeIn 0.4s ease forwards 0.7s; }}
    .l3 {{ opacity: 0; animation: fadeIn 0.4s ease forwards 1.3s; }}
    .l4 {{ opacity: 0; animation: fadeIn 0.4s ease forwards 1.8s; }}
    .l5 {{ opacity: 0; animation: fadeIn 0.4s ease forwards 2.4s; }}
  </style>

  <rect x="1" y="1" width="838" height="498" rx="12" fill="{t["bg"]}" stroke="{t["border"]}" stroke-width="1.5"/>

  <circle cx="24" cy="24" r="5" fill="{t["dot1"]}"/>
  <circle cx="42" cy="24" r="5" fill="{t["dot2"]}"/>
  <circle cx="60" cy="24" r="5" fill="{t["dot3"]}"/>
  <text x="80" y="28" class="title">sleepyyhctrr@github — fastfetch &amp; tmux</text>
  <line x1="1" y1="46" x2="839" y2="46" stroke="{t["border"]}" stroke-width="1"/>

  {"".join(ascii_lines)}

  <text x="348" y="72" class="user">sleepyyhctrr@github</text>
  <text x="348" y="86" class="sep">───────────────────────────────</text>
  {"".join(info_svg)}
  {"".join(swatches_svg)}

  <line x1="20" y1="292" x2="820" y2="292" stroke="{t["border_soft"]}" stroke-width="1"/>

  <rect x="20" y="308" width="420" height="142" rx="8" fill="{t["panel"]}" stroke="{t["border"]}" stroke-width="1"/>
  <g class="l1">
    <text x="36" y="334" class="prompt">$</text>
    <text x="50" y="334" class="cmd">whoami</text>
  </g>
  <g class="l2">
    <text x="36" y="354" class="out">sleepyyhctrr · data engineering &amp; ai</text>
  </g>
  <g class="l3">
    <text x="36" y="380" class="prompt">$</text>
    <text x="50" y="380" class="cmd">cat focus.txt</text>
  </g>
  <g class="l4">
    <text x="36" y="400" class="out">ai agents, clean code, minimal tooling</text>
  </g>
  <g class="l5">
    <text x="36" y="426" class="prompt">$</text>
    <text x="50" y="426" class="cmd">git status</text>
    <rect x="128" y="415" width="7" height="13" fill="{t["accent"]}" class="cursor"/>
  </g>

  <rect x="456" y="308" width="364" height="142" rx="8" fill="{t["panel"]}" stroke="{t["border"]}" stroke-width="1"/>
  <text x="474" y="332" class="pane-head">[ top languages ]</text>
  {"".join(lang_svg)}

  <rect x="20" y="462" width="800" height="24" rx="5" fill="{t["panel"]}" stroke="{t["border"]}" stroke-width="1"/>
  <text x="32" y="478" class="status-badge">[0:github]</text>
  <text x="114" y="478" class="status-text">1:fastfetch  2:tmux*</text>
  <text x="808" y="478" text-anchor="end" class="status-text">sync {today} UTC</text>
</svg>
"""


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    assets = root / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    stats = fetch_stats(USERNAME)
    for mode in ("dark", "light"):
        out = assets / f"profile-{mode}.svg"
        out.write_text(render_svg(mode, stats), encoding="utf-8")
        print(f"Generated {out}")


if __name__ == "__main__":
    main()
