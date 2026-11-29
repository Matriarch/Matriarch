"""Build a static SVG using the anonymous GitHub calendar and public language API."""

import argparse
import json
import os
import re
import tempfile
from datetime import date, datetime, timedelta, timezone
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen


OWNER = "Matriarch"
PROJECT = "DealAssistant"
DAY = timedelta(days=1)
COLORS = ("#1C2533", "#274969", "#35648A", "#5186B3", "#81B8E8")


class CalendarParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.days = {}
        self.tooltips = {}
        self.target = None

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if tag == "td" and "ContributionCalendar-day" in attrs.get("class", "").split():
            day = date.fromisoformat(attrs["data-date"])
            if attrs["id"] in self.days or day in self.days.values():
                raise ValueError("Duplicate calendar cell")
            self.days[attrs["id"]] = day
        if tag == "tool-tip":
            self.target = attrs.get("for")

    def handle_data(self, data):
        if self.target:
            self.tooltips[self.target] = self.tooltips.get(self.target, "") + data

    def handle_endtag(self, tag):
        if tag == "tool-tip":
            self.target = None


def calendar_counts(source):
    parser = CalendarParser()
    parser.feed(source)
    if not parser.days:
        raise ValueError("No GitHub contribution cells")
    counts = {}
    for target, day in parser.days.items():
        tooltip = parser.tooltips.get(target, "").strip()
        match = re.match(r"(No|\d[\d,]*) contributions? on ", tooltip)
        if not match:
            raise ValueError(f"Missing or unrecognized calendar tooltip for {day}")
        count = match[1]
        counts[day] = 0 if count == "No" else int(count.replace(",", ""))
    return counts


def streaks(counts, today):
    current = longest = running = 0
    previous = None
    for day, count in sorted(counts.items()):
        if day > today or not count:
            continue
        running = running + 1 if previous == day - DAY else 1
        longest = max(longest, running)
        if day in (today, today - DAY):
            current = running
        previous = day
    return current, longest


def fetch(url, accept, token=None):
    request = Request(url, headers={"User-Agent": "Matriarch-profile-readme", "Accept": accept})
    if token:
        request.add_unredirected_header("Authorization", f"Bearer {token}")
    with urlopen(request, timeout=25) as response:
        return response.read().decode("utf-8")


def github_api(path):
    return json.loads(
        fetch(f"https://api.github.com/{path}", "application/vnd.github+json", os.environ.get("GH_TOKEN"))
    )


def public_calendar(created, today):
    counts = {}
    for year in range(created.year, today.year + 1):
        url = f"https://github.com/users/{OWNER}/contributions?from={year}-01-01&to={year}-12-31"
        start, end = max(created, date(year, 1, 1)), min(today, date(year, 12, 31))
        year_counts = calendar_counts(fetch(url, "text/html"))
        for offset in range((end - start).days + 1):
            day = start + offset * DAY
            if day not in year_counts:
                raise ValueError(f"Contribution calendar omitted {day}")
            counts[day] = year_counts[day]
    return counts


def render(counts, today, languages):
    current, longest = streaks(counts, today)
    total = sum(counts.values())
    start = today - ((today.weekday() + 1) % 7 + 51 * 7) * DAY
    graph = []
    for week in range(52):
        for row in range(7):
            day = start + (week * 7 + row) * DAY
            if day > today:
                break
            x, y = 31 + week * 8.1, 158 + row * 8.1
            if row == 0 and day.day <= 7:
                graph.append(f'<text x="{x:g}" y="150" class="minor">{day:%b}</text>')
            count = counts.get(day, 0)
            level = sum(count >= cutoff for cutoff in (1, 3, 8, 16))
            graph.append(f'<rect x="{x:g}" y="{y:g}" width="6.5" height="6.5" rx="1.2" fill="{COLORS[level]}"/>')

    ordered = sorted(languages.items(), key=lambda pair: (-pair[1], pair[0]))
    if not ordered or any(not isinstance(size, int) or size <= 0 for _, size in ordered):
        raise ValueError("Language API returned no valid source byte counts")
    entries = ordered[:2]
    if len(ordered) > 2:
        entries.append(("Other", sum(size for _, size in ordered[2:])))
    language_total = sum(languages.values())
    bar = []
    legend = []
    descriptions = []
    offset = 26
    for index, (name, size) in enumerate(entries):
        width = 428 * size / language_total
        color = (COLORS[4], COLORS[2], COLORS[3])[index]
        bar.append(f'<rect x="{offset:.4f}" y="288" width="{width:.4f}" height="7" fill="{color}"/>')
        offset += width
        label = f"{name[:14]} {100 * size / language_total:.1f}%"
        legend.append(f'<text x="{26 + 144 * index}" y="315" class="label" fill="{color}">{escape(label)}</text>')
        descriptions.append(f"{name} {100 * size / language_total:.1f}%")
    current_days = "day" if current == 1 else "days"
    longest_days = "day" if longest == 1 else "days"
    summary = f"{total:,} contributions, current streak {current} {current_days}, longest streak {longest} {longest_days}. "
    summary += f"52-week calendar. {PROJECT} source bytes: " + ", ".join(descriptions) + "."

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="520" height="365.08" viewBox="0 0 480 337" role="img" aria-labelledby="title desc">
  <title id="title">Contribution calendar and project languages</title>
  <desc id="desc">{escape(summary)}</desc>
  <style>
    text {{ font-family: ui-monospace, Consolas, Liberation Mono, monospace; fill: #C9D1D9; }}
    .heading {{ font-size: 16px; font-weight: 700; fill: #81B8E8; }}
    .metric {{ font-size: 23px; font-weight: 700; }}
    .label {{ font-size: 12px; }}
    .muted {{ fill: #8B949E; }}
    .minor {{ font-size: 9px; fill: #8B949E; }}
  </style>
  <rect x=".5" y=".5" width="479" height="336" rx="10" fill="#0D1117" stroke="#30363D"/>
  <text x="26" y="33" class="heading">Contribution calendar</text>
  <rect x="26" y="49" width="428" height="66" rx="6" fill="#1C2533"/>
  <path d="M169 60v44m142-44v44" stroke="#30363D"/>
  <text x="42" y="80" class="metric">{total:,}</text>
  <text x="42" y="100" class="label muted">Contributions</text>
  <text x="185" y="80" class="metric">{current}d</text>
  <text x="185" y="100" class="label muted">Current streak</text>
  <text x="327" y="80" class="metric">{longest}d</text>
  <text x="327" y="100" class="label muted">Longest streak</text>
  {''.join(graph)}
  <text x="26" y="234" class="label muted">Last 52 weeks</text>
  <text x="454" y="234" class="label muted" text-anchor="end">GitHub public profile</text>
  <path d="M26 249.5h428" stroke="#30363D"/>
  <text x="26" y="275" class="heading">{PROJECT} languages</text>
  <text x="454" y="275" class="label muted" text-anchor="end">By source bytes</text>
  <defs><clipPath id="bar"><rect x="26" y="288" width="428" height="7" rx="3.5"/></clipPath></defs>
  <g clip-path="url(#bar)">{''.join(bar)}</g>
  {''.join(legend)}
</svg>
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("profile/activity.svg"))
    args = parser.parse_args()
    today = datetime.now(timezone.utc).date()
    created = date.fromisoformat(github_api(f"users/{OWNER}")["created_at"][:10])
    counts = public_calendar(created, today)
    languages = github_api(f"repos/{OWNER}/{PROJECT}/languages")
    svg = render(counts, today, languages)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.output.parent) as temp_dir:
        staged = Path(temp_dir) / args.output.name
        staged.write_text(svg, encoding="utf-8", newline="\n")
        staged.replace(args.output)


if __name__ == "__main__":
    main()
