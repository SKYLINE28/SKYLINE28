"""Generate a Retro 90s + Synthwave GitHub telemetry SVG for SKYLINE28."""

from __future__ import annotations

import datetime as dt
import html
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

GRAPHQL_URL = "https://api.github.com/graphql"

GRAPHQL_QUERY = """
query($login: String!) {
  user(login: $login) {
    followers {
      totalCount
    }
    repositories(
      first: 100
      ownerAffiliations: OWNER
      isFork: false
      privacy: PUBLIC
    ) {
      totalCount
      nodes {
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node {
              name
              color
            }
          }
        }
      }
    }
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      totalRepositoryContributions
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            contributionCount
            date
          }
        }
      }
    }
  }
}
"""

NEON_PALETTE = [
    "#00f5d4",
    "#ff2a85",
    "#ffb703",
    "#9d4edd",
    "#38bdf8",
    "#ff6d00",
]


def fetch_github_stats(username: str, token: str) -> dict:
    """Fetch user metrics, 12-week activity, and top languages via GraphQL."""
    payload = json.dumps(
        {"query": GRAPHQL_QUERY, "variables": {"login": username}}
    ).encode("utf-8")
    req = urllib.request.Request(
        GRAPHQL_URL,
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "SKYLINE28-Retro-Telemetry/1.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"GitHub API HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Network error contacting GitHub API: {exc.reason}") from exc

    if body.get("errors"):
        raise RuntimeError(f"GitHub GraphQL errors: {body['errors']}")

    user = body.get("data", {}).get("user")
    if not user:
        raise RuntimeError(f"GitHub user '{username}' not found in API response.")
    return user


def extract_metrics(user: dict) -> dict:
    """Transform raw GraphQL payload into structured SVG telemetry values."""
    repos = user.get("repositories") or {}
    repo_nodes = repos.get("nodes") or []
    contrib = user.get("contributionsCollection") or {}
    calendar = contrib.get("contributionCalendar") or {}

    lang_totals: dict[str, int] = {}
    for repo in repo_nodes:
        edges = (repo.get("languages") or {}).get("edges") or []
        for edge in edges:
            size = int(edge.get("size") or 0)
            name = (edge.get("node") or {}).get("name")
            if name and size > 0:
                lang_totals[name] = lang_totals.get(name, 0) + size

    total_bytes = sum(lang_totals.values())
    sorted_langs = sorted(lang_totals.items(), key=lambda x: x[1], reverse=True)[:6]
    top_languages = []
    for idx, (name, size) in enumerate(sorted_langs):
        pct = (size / total_bytes * 100.0) if total_bytes > 0 else 0.0
        top_languages.append(
            {
                "name": name,
                "pct": pct,
                "color": NEON_PALETTE[idx % len(NEON_PALETTE)],
            }
        )

    weeks = calendar.get("weeks") or []
    last_12_weeks = weeks[-12:]
    weekly_counts = [
        sum(int(day.get("contributionCount") or 0) for day in (week.get("contributionDays") or []))
        for week in last_12_weeks
    ]
    while len(weekly_counts) < 12:
        weekly_counts.insert(0, 0)

    return {
        "commits_1y": int(contrib.get("totalCommitContributions") or 0),
        "contributions": int(calendar.get("totalContributions") or 0),
        "public_repos": int(repos.get("totalCount") or 0),
        "followers": int((user.get("followers") or {}).get("totalCount") or 0),
        "weekly_counts": weekly_counts,
        "top_languages": top_languages,
        "synced_date": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d UTC"),
    }


def render_svg(username: str, metrics: dict) -> str:
    """Render the Windows 95 + Synthwave telemetry SVG."""
    safe_user = html.escape(username)
    synced_date = html.escape(metrics["synced_date"])

    # Stat tiles (2x2)
    tiles = [
        ("COMMITS (1Y)", str(metrics["commits_1y"]), "#00f5d4", 22, 66),
        ("CONTRIBUTIONS", str(metrics["contributions"]), "#ff2a85", 228, 66),
        ("PUBLIC REPOS", str(metrics["public_repos"]), "#ffb703", 22, 128),
        ("FOLLOWERS", str(metrics["followers"]), "#e8e4f8", 228, 128),
    ]
    tile_markup = []
    for label, value, accent, tx, ty in tiles:
        tile_markup.append(
            f'  <rect x="{tx}" y="{ty}" width="194" height="52" fill="#090118" stroke="#3c2a6e" stroke-width="1.2"/>\n'
            f'  <rect x="{tx}" y="{ty}" width="4" height="52" fill="{accent}"/>\n'
            f'  <text x="{tx + 14}" y="{ty + 18}" fill="#9e95c4" font-size="10" font-weight="700" class="mono">{html.escape(label)}</text>\n'
            f'  <text x="{tx + 14}" y="{ty + 42}" fill="{accent}" font-size="22" font-weight="800" class="mono">{html.escape(value)}</text>'
        )

    # 12-week equalizer bars
    weekly = metrics["weekly_counts"]
    peak = max(weekly) if weekly else 0
    max_bar_h = 56.0
    eq_bars = []
    for i, count in enumerate(weekly):
        bx = 26 + i * 32
        if peak > 0 and count > 0:
            bh = max(4.0, (count / peak) * max_bar_h)
        else:
            bh = 3.0
        by = 264.0 - bh
        color = "#00f5d4" if i >= 9 else ("#ff2a85" if count >= (peak * 0.5) and peak > 0 else "#7b2cbf")
        eq_bars.append(
            f'  <rect x="{bx}" y="208" width="22" height="56" fill="#140830" rx="1"/>\n'
            f'  <rect x="{bx}" y="{by:.1f}" width="22" height="{bh:.1f}" fill="{color}" rx="1"/>'
        )

    # Top languages EQ (right panel)
    lang_rows = []
    if metrics["top_languages"]:
        for idx, lang in enumerate(metrics["top_languages"]):
            ly = 74 + idx * 34
            name = html.escape(lang["name"])
            pct = lang["pct"]
            color = lang["color"]
            bar_w = max(4.0, min(408.0, (pct / 100.0) * 408.0))
            lang_rows.append(
                f'  <circle cx="464" cy="{ly + 4}" r="4.5" fill="{color}"/>\n'
                f'  <text x="476" y="{ly + 8}" fill="#e8e4f8" font-size="12" font-weight="700" class="mono">{name}</text>\n'
                f'  <text x="866" y="{ly + 8}" text-anchor="end" fill="{color}" font-size="11.5" font-weight="700" class="mono">{pct:.1f}%</text>\n'
                f'  <rect x="458" y="{ly + 14}" width="408" height="9" fill="#090118" stroke="#3c2a6e" stroke-width="1" rx="2"/>\n'
                f'  <rect x="458" y="{ly + 14}" width="{bar_w:.1f}" height="9" fill="{color}" rx="2"/>'
            )
    else:
        lang_rows.append(
            '  <text x="662" y="170" text-anchor="middle" fill="#9e95c4" font-size="12" class="mono">No public language data found</text>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 310" width="900" height="310" role="img" aria-label="{safe_user} Live GitHub Telemetry">
  <defs>
    <linearGradient id="statsTitleGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#1e0c4a"/>
      <stop offset="55%" stop-color="#7b2cbf"/>
      <stop offset="100%" stop-color="#ff2a85"/>
    </linearGradient>
    <linearGradient id="statsBg" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#0d0221"/>
      <stop offset="100%" stop-color="#180b36"/>
    </linearGradient>
    <style>
      .mono {{ font-family: 'Courier New', 'Lucida Console', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }}
    </style>
  </defs>

  <!-- Outer Dark Frame -->
  <rect x="0" y="0" width="900" height="310" fill="#1b102e"/>

  <!-- Windows 95 Beveled Chrome -->
  <rect x="2" y="2" width="896" height="306" fill="#c4c2d0"/>
  <path d="M2,308 L2,2 L898,2" fill="none" stroke="#f0eef8" stroke-width="2"/>
  <path d="M898,2 L898,308 L2,308" fill="none" stroke="#5c5470" stroke-width="2"/>

  <!-- Active Titlebar -->
  <rect x="6" y="6" width="888" height="24" fill="url(#statsTitleGrad)"/>
  <rect x="12" y="11" width="14" height="14" fill="#0d0221" stroke="#00f5d4" stroke-width="1.2"/>
  <rect x="15" y="17" width="3" height="5" fill="#00f5d4"/>
  <rect x="19" y="14" width="3" height="8" fill="#ff2a85"/>
  <text x="34" y="22" fill="#f0eef8" font-size="12" font-weight="700" class="mono">C:\\{safe_user}\\TELEMETRY.EXE — Live GitHub Monitor</text>

  <!-- Titlebar Controls [_] [□] [X] -->
  <g transform="translate(826, 9)">
    <rect x="0" y="0" width="18" height="18" fill="#c4c2d0" stroke="#5c5470" stroke-width="1"/>
    <path d="M0,18 L0,0 L18,0" fill="none" stroke="#f0eef8" stroke-width="1.5"/>
    <rect x="4" y="12" width="10" height="2" fill="#1b102e"/>

    <rect x="21" y="0" width="18" height="18" fill="#c4c2d0" stroke="#5c5470" stroke-width="1"/>
    <path d="M21,18 L21,0 L39,0" fill="none" stroke="#f0eef8" stroke-width="1.5"/>
    <rect x="25" y="4" width="10" height="10" fill="none" stroke="#1b102e" stroke-width="1.5"/>

    <rect x="42" y="0" width="18" height="18" fill="#c4c2d0" stroke="#5c5470" stroke-width="1"/>
    <path d="M42,18 L42,0 L60,0" fill="none" stroke="#f0eef8" stroke-width="1.5"/>
    <path d="M46,5 L56,13 M56,5 L46,13" stroke="#1b102e" stroke-width="1.8"/>
  </g>

  <!-- Left Panel: System Metrics + 12-Week Pulse -->
  <rect x="10" y="36" width="424" height="242" fill="url(#statsBg)" stroke="#5c5470" stroke-width="1.5"/>
  <rect x="10" y="36" width="424" height="22" fill="#24114c"/>
  <text x="20" y="51" fill="#00f5d4" font-size="11" font-weight="700" class="mono">[ SYSTEM METRICS ]</text>
  <text x="422" y="51" text-anchor="end" fill="#9e95c4" font-size="10" class="mono">@{safe_user}</text>

{chr(10).join(tile_markup)}

  <text x="24" y="198" fill="#ffb703" font-size="10.5" font-weight="700" class="mono">12-WEEK ACTIVITY PULSE (PEAK: {peak} / WK)</text>
{chr(10).join(eq_bars)}

  <!-- Right Panel: Top Languages EQ -->
  <rect x="442" y="36" width="448" height="242" fill="url(#statsBg)" stroke="#5c5470" stroke-width="1.5"/>
  <rect x="442" y="36" width="448" height="22" fill="#24114c"/>
  <text x="454" y="51" fill="#ff2a85" font-size="11" font-weight="700" class="mono">[ TOP LANGUAGES — SYNTHWAVE EQ ]</text>

{chr(10).join(lang_rows)}

  <!-- Recessed Status Bar -->
  <rect x="10" y="284" width="320" height="18" fill="#b4b0c2" stroke="#5c5470" stroke-width="1"/>
  <rect x="334" y="284" width="286" height="18" fill="#b4b0c2" stroke="#5c5470" stroke-width="1"/>
  <rect x="624" y="284" width="266" height="18" fill="#b4b0c2" stroke="#5c5470" stroke-width="1"/>
  <text x="18" y="297" fill="#1b102e" font-size="10.5" font-weight="700" class="mono">LAST SYNC: {synced_date}</text>
  <text x="342" y="297" fill="#1b102e" font-size="10.5" class="mono">API: GITHUB GRAPHQL • OK</text>
  <text x="632" y="297" fill="#1b102e" font-size="10.5" font-weight="700" class="mono">AUTO-UPDATED DAILY</text>
</svg>
"""


def main() -> int:
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    if not token:
        print("Error: GITHUB_TOKEN environment variable is required.", file=sys.stderr)
        return 1

    username = os.environ.get("GITHUB_USERNAME", "SKYLINE28").strip() or "SKYLINE28"
    output_path = Path(os.environ.get("OUTPUT_PATH", "assets/stats.svg"))
    output_path.parent.mkdir(parents=True, exist_ok=True)

    user = fetch_github_stats(username, token)
    metrics = extract_metrics(user)
    svg = render_svg(username, metrics)
    output_path.write_text(svg, encoding="utf-8")
    print(f"Generated {output_path} for @{username} ({metrics['commits_1y']} commits, {metrics['public_repos']} repos).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
