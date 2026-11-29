#!/usr/bin/env python3
"""Fetch live GitHub stats for chenmou2012 and generate assets/stats-terminal.svg."""

from __future__ import annotations

import datetime as dt
import json
import os
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

USERNAME = os.environ.get("GITHUB_USERNAME", "chenmou2012")
TOKEN = os.environ.get("GITHUB_TOKEN", "").strip()
OUT_PATH = Path(__file__).resolve().parent.parent / "assets" / "stats-terminal.svg"

LANG_COLORS = {
    "Swift": "#f05138",
    "Python": "#38bdf8",
    "C": "#a78bfa",
    "C++": "#f472b6",
    "Java": "#fbbf24",
    "TypeScript": "#3178c6",
    "JavaScript": "#facc15",
    "Shell": "#00ff9c",
    "Vue": "#42b883",
    "Rust": "#fb923c",
    "Go": "#22d3ee",
    "Makefile": "#94a3b8",
}


def api_get(url: str):
    headers = {
        "User-Agent": f"{USERNAME}-profile-stats",
        "Accept": "application/vnd.github+json",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def collect_stats() -> dict:
    user = api_get(f"https://api.github.com/users/{USERNAME}")
    repos = api_get(f"https://api.github.com/users/{USERNAME}/repos?per_page=100&type=owner")

    total_stars = sum(r.get("stargazers_count", 0) for r in repos if not r.get("fork"))
    total_forks = sum(r.get("forks_count", 0) for r in repos if not r.get("fork"))
    original_repos = [r for r in repos if not r.get("fork") and r.get("name") != USERNAME]

    lang_bytes: dict[str, int] = {}
    for r in original_repos:
        lang_url = r.get("languages_url")
        if not lang_url:
            continue
        try:
            langs = api_get(lang_url)
            for lang, size in langs.items():
                lang_bytes[lang] = lang_bytes.get(lang, 0) + int(size)
        except Exception:
            continue

    total_bytes = sum(lang_bytes.values()) or 1
    sorted_langs = sorted(lang_bytes.items(), key=lambda x: x[1], reverse=True)[:5]
    top_langs = [
        {
            "name": name,
            "pct": round(size * 100.0 / total_bytes, 1),
            "color": LANG_COLORS.get(name, "#38bdf8"),
        }
        for name, size in sorted_langs
    ]

    created_str = user.get("created_at", "2023-07-15T01:00:20Z")
    created_dt = dt.datetime.fromisoformat(created_str.replace("Z", "+00:00"))
    now_dt = dt.datetime.now(dt.timezone.utc)
    uptime_days = max(1, (now_dt - created_dt).days)

    return {
        "username": USERNAME,
        "public_repos": int(user.get("public_repos", len(repos))),
        "original_count": len(original_repos),
        "total_stars": total_stars,
        "total_forks": total_forks,
        "followers": int(user.get("followers", 0)),
        "following": int(user.get("following", 0)),
        "uptime_days": uptime_days,
        "top_langs": top_langs,
        "updated_at": now_dt.strftime("%Y-%m-%d UTC"),
    }


def render_svg(data: dict) -> str:
    bar_max_w = 240.0
    lang_rows = []
    for idx, item in enumerate(data["top_langs"]):
        y = 100 + idx * 28
        pct = item["pct"]
        # Ensure small percentages stay visibly legible (min 12px bar)
        bar_w = max(12.0, min(bar_max_w, bar_max_w * (pct / 100.0)))
        delay = round(0.15 + idx * 0.12, 2)
        color = item["color"]
        name = escape(item["name"])
        lang_rows.append(
            f"""    <g transform="translate(446, {y})">
      <circle cx="5" cy="-4" r="4" fill="{color}"/>
      <text x="16" y="0" class="mono" font-size="12" font-weight="600" fill="#e6edf3">{name}</text>
      <rect x="102" y="-11" width="{bar_max_w:.0f}" height="12" rx="6" fill="#151e2e"/>
      <rect x="102" y="-11" width="{bar_w:.1f}" height="12" rx="6" fill="{color}" opacity="0.9">
        <animate attributeName="width" from="0" to="{bar_w:.1f}" dur="0.9s" begin="{delay}s" fill="freeze"/>
      </rect>
      <text x="388" y="0" text-anchor="end" class="mono" font-size="11.5" fill="#94a3b8">{pct:.1f}%</text>
    </g>"""
        )

    lang_block = "\n".join(lang_rows)
    updated = escape(data["updated_at"])
    uname = escape(data["username"])

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="860" height="252" viewBox="0 0 860 252" fill="none">
  <defs>
    <linearGradient id="stBg" x1="0" y1="0" x2="860" y2="252" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#0b101b"/>
      <stop offset="100%" stop-color="#0d1117"/>
    </linearGradient>
    <linearGradient id="stTop" x1="0" y1="0" x2="860" y2="0" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#38bdf8"/>
      <stop offset="50%" stop-color="#00ff9c"/>
      <stop offset="100%" stop-color="#c084fc"/>
    </linearGradient>
  </defs>
  <style>
    .mono {{ font-family: 'JetBrains Mono', 'Fira Code', 'SF Mono', ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; }}
    .label {{ font-size: 10.5px; fill: #7d8590; letter-spacing: 0.6px; }}
    .num {{ font-size: 22px; font-weight: 700; }}
    @keyframes pulseDot {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.3; }} }}
    .liveDot {{ animation: pulseDot 2s ease-in-out infinite; }}
  </style>

  <!-- Terminal Frame -->
  <rect x="0.75" y="0.75" width="858.5" height="250.5" rx="14" fill="url(#stBg)" stroke="#233044" stroke-width="1.5"/>
  <path d="M 1 14 Q 1 1 14 1 L 846 1 Q 859 1 859 14 L 859 36 L 1 36 Z" fill="#131926"/>
  <rect x="14" y="0.75" width="832" height="2" fill="url(#stTop)"/>
  <line x1="1" y1="36" x2="859" y2="36" stroke="#1f2a3d" stroke-width="1"/>

  <circle cx="22" cy="18.5" r="5.5" fill="#ff5f56"/>
  <circle cx="40" cy="18.5" r="5.5" fill="#ffbd2e"/>
  <circle cx="58" cy="18.5" r="5.5" fill="#27c93f"/>
  <text x="80" y="22.5" class="mono" font-size="12" fill="#94a3b8">
    <tspan fill="#00ff9c">$</tspan> gh stats --user {uname} --telemetry
  </text>

  <circle class="liveDot" cx="702" cy="18.5" r="3.5" fill="#00ff9c"/>
  <text x="712" y="22" class="mono" font-size="10.5" fill="#64748b">sync: {updated}</text>

  <!-- Left Column: Telemetry Cards -->
  <text x="28" y="64" class="mono" font-size="11.5" font-weight="700" fill="#38bdf8">▸ GITHUB TELEMETRY</text>

  <!-- Cell 1: Public Repos -->
  <rect x="28" y="76" width="184" height="70" rx="10" fill="#0f1726" stroke="#1e293b"/>
  <text x="42" y="98" class="mono label">PUBLIC REPOS</text>
  <text x="42" y="130" class="mono num" fill="#00ff9c">{data['public_repos']}</text>
  <text x="198" y="130" text-anchor="end" class="mono" font-size="10.5" fill="#64748b">{data['original_count']} original</text>

  <!-- Cell 2: Total Stars -->
  <rect x="224" y="76" width="184" height="70" rx="10" fill="#0f1726" stroke="#1e293b"/>
  <text x="238" y="98" class="mono label">TOTAL STARS</text>
  <text x="238" y="130" class="mono num" fill="#fbbf24">{data['total_stars']}</text>
  <text x="394" y="130" text-anchor="end" class="mono" font-size="10.5" fill="#64748b">★ earned</text>

  <!-- Cell 3: Followers -->
  <rect x="28" y="158" width="184" height="70" rx="10" fill="#0f1726" stroke="#1e293b"/>
  <text x="42" y="180" class="mono label">FOLLOWERS</text>
  <text x="42" y="212" class="mono num" fill="#38bdf8">{data['followers']}</text>
  <text x="198" y="212" text-anchor="end" class="mono" font-size="10.5" fill="#64748b">{data['following']} following</text>

  <!-- Cell 4: Account Uptime -->
  <rect x="224" y="158" width="184" height="70" rx="10" fill="#0f1726" stroke="#1e293b"/>
  <text x="238" y="180" class="mono label">GITHUB UPTIME</text>
  <text x="238" y="212" class="mono num" fill="#c084fc">{data['uptime_days']}d</text>
  <text x="394" y="212" text-anchor="end" class="mono" font-size="10.5" fill="#64748b">since 2023</text>

  <!-- Center Vertical Divider -->
  <line x1="428" y1="54" x2="428" y2="232" stroke="#1e293b" stroke-width="1" stroke-dasharray="4 4"/>

  <!-- Right Column: Top Languages -->
  <text x="446" y="64" class="mono" font-size="11.5" font-weight="700" fill="#00ff9c">▸ TOP LANGUAGES (ORIGINAL REPOS)</text>
{lang_block}
</svg>
"""


def main() -> None:
    data = collect_stats()
    svg = render_svg(data)
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(svg, encoding="utf-8")
    print(f"Generated {OUT_PATH} for {data['username']} ({data['public_repos']} repos, {len(data['top_langs'])} langs)")


if __name__ == "__main__":
    main()
