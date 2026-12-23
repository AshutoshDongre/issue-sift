"""Build a transparent Markdown triage queue from GitHub issue JSON."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path
from typing import Any, Iterable


def _date(value: str | None) -> dt.datetime | None:
    if not value:
        return None
    try:
        parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=dt.timezone.utc)
    return parsed.astimezone(dt.timezone.utc)


def _count_reactions(issue: dict[str, Any]) -> int:
    reactions = issue.get("reactions") or {}
    if isinstance(reactions, dict):
        try:
            return max(0, int(reactions.get("total_count", 0)))
        except (TypeError, ValueError):
            return 0
    return 0


def _score(issue: dict[str, Any], now: dt.datetime) -> tuple[int, int]:
    created = _date(issue.get("created_at"))
    age = max(0, (now - created).days) if created else 0
    comments = max(0, int(issue.get("comments") or 0))
    reactions = _count_reactions(issue)
    return comments * 2 + reactions * 3, age


def _markdown_cell(value: Any) -> str:
    return str(value).replace("|", r"\\|").replace("\\r", " ").replace("\\n", " ")


def render(issues: Iterable[dict[str, Any]], include_closed: bool = False) -> str:
    now = dt.datetime.now(dt.timezone.utc)
    rows: list[tuple[tuple[int, int], dict[str, Any], int]] = []
    for issue in issues:
        if not isinstance(issue, dict) or issue.get("pull_request"):
            continue
        if not include_closed and str(issue.get("state", "open")).lower() != "open":
            continue
        created = _date(issue.get("created_at"))
        age = max(0, (now - created).days) if created else 0
        rows.append((_score(issue, now), issue, age))

    rows.sort(key=lambda row: (row[0][0], row[0][1]), reverse=True)
    lines = [
        "# Issue triage queue",
        "",
        f"Generated {now.date().isoformat()} UTC. Score is a sorting aid, not an automated decision.",
        "",
        "| Score | Issue | Age (days) | Comments | Reactions | Labels | Title |",
        "| ---: | ---: | ---: | ---: | ---: | --- | --- |",
    ]
    for (signal, _age), issue, age in rows:
        number = issue.get("number", "?")
        url = issue.get("html_url") or f"#issue-{number}"
        title = _markdown_cell(issue.get("title") or "(untitled)")
        labels = ", ".join(
            _markdown_cell(label.get("name", ""))
            for label in (issue.get("labels") or [])
            if isinstance(label, dict) and label.get("name")
        ) or "—"
        comments = issue.get("comments") or 0
        lines.append(
            f"| {signal} | [#{_markdown_cell(number)}]({_markdown_cell(url)}) "
            f"| {age} | {comments} | {_count_reactions(issue)} | {labels} | {title} |"
        )
    if not rows:
        lines.append("| — | — | — | — | — | — | No matching issues |")
    return "\\n".join(lines) + "\\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", help="JSON file path, or - to read stdin")
    parser.add_argument("--limit", type=int, default=100, help="maximum rows to print (default: 100)")
    parser.add_argument("--include-closed", action="store_true", help="include closed issues")
    args = parser.parse_args(argv)
    if args.limit < 0:
        parser.error("--limit must be zero or greater")

    try:
        raw = sys.stdin.read() if args.source == "-" else Path(args.source).read_text(encoding="utf-8")
        data = json.loads(raw)
    except (OSError, json.JSONDecodeError) as error:
        print(f"issue-sift: {error}", file=sys.stderr)
        return 2

    issues = data.get("issues", []) if isinstance(data, dict) else data
    if not isinstance(issues, list):
        print("issue-sift: expected a JSON array or an object with an 'issues' array", file=sys.stderr)
        return 2

    output = render(issues, include_closed=args.include_closed)
    if args.limit:
        header, *rows = output.splitlines()
        output = "\\n".join([header, *rows[:5 + args.limit]]) + "\\n"
    else:
        output = "\\n".join(output.splitlines()[:5]) + "\\n"
    sys.stdout.write(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
