# issue-sift

A small, dependency-free command line tool for turning a GitHub issue export into a practical triage queue.

It reads JSON issue data from stdin or a file, excludes pull requests and closed issues, then sorts open issues by a transparent priority score based on reactions and comments. It prints Markdown that maintainers can paste into a planning document.

## Quick start

Requires Python 3.9 or newer. No third-party runtime packages are needed.

```console
python -m issue_sift examples/issues.json
```

Install it locally to use the `issue-sift` command:

```console
python -m pip install .
issue-sift examples/issues.json --limit 20
```

You can also pipe GitHub CLI issue JSON:

```console
gh api 'repos/OWNER/REPO/issues?state=all&per_page=100' | issue-sift -
```

The input may be a GitHub API array or an object with an `issues` array. Pull requests and closed issues are ignored by default. Use `--include-closed` to include closed issues.

## Output and scoring

Each row shows score, issue number, age, comment count, reactions, labels, and title. The score is `2 × comments + 3 × reactions`; age breaks ties. It is a sorting aid, not a recommendation to close or accept an issue. You can cap output with `--limit N`.

The tool intentionally works from exported JSON. It does not need a GitHub token, make network requests, or change issue state.

## Development

Run the tests with:

```console
python -m unittest discover -s tests -v
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for contribution guidance. The CI workflow runs the suite on Python 3.9, 3.12, and 3.13.

## Limitations

- The score is a simple heuristic and does not infer urgency, validity, or maintainer intent.
- GitHub API pagination is not automatic; export all desired pages before generating a queue.
- Input is expected to use GitHub REST issue object fields.

## License

MIT. See [LICENSE](LICENSE).
