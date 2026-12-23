# issue-sift

A small, dependency-free command line tool for turning a GitHub issue export into a practical triage queue.

It reads JSON issue data from stdin or a file, excludes pull requests and closed issues, then sorts open issues by a transparent priority score based on reactions and comments. It prints Markdown that maintainers can paste into a planning document.

## Usage

Export issues from GitHub as JSON, then run:

```console
python -m issue_sift issues.json
```

Or pipe JSON:

```console
gh api 'repos/OWNER/REPO/issues?state=all&per_page=100' | python -m issue_sift -
```

The input may be a GitHub API array or an object with an `issues` array. Pull requests and closed issues are ignored by default. Use `--include-closed` to include closed issues.

```console
python -m issue_sift issues.json --limit 20 --include-closed
```

Each row shows priority, issue number, age in days, comment count, reactions, labels, and title. The score is `2 × comments + 3 × reactions`; age breaks ties. It is a sorting aid, not a recommendation to close or accept an issue.

## Install

Python 3.9 or newer. No third-party packages required.

Run from this directory with `python -m issue_sift`, or install with `python -m pip install .`.

## Development

The parser expects GitHub REST issue objects. Missing optional fields are treated as empty or zero. Dates are interpreted as UTC when no timezone is present.

## License

MIT. See [LICENSE](LICENSE).
