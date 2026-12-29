# Cryptic Library

A browse-and-play index of every puzzle from
[Cracking the Cryptic](https://crackingthecryptic.com/sudokus) — installed as a
progressive web app and refreshed automatically.

**Live:** https://m7mdisk.github.io/ctc-sudokus/

## What it does

- **All ~3,500 puzzles** in one searchable list: title, setter, publish date,
  whether Simon or Mark solved it on the channel, the site's own difficulty
  rating, and inferred constraint tags (fog, thermo, arrow, killer, whisper, …).
- **Filters** by constraint, setter, difficulty (easy / medium / hard / very
  hard), solution availability (SudokuPad puzzles that ship a stored solution —
  the ones its check/reveal tools work on) and play state (new / unplayed / in
  progress / solved / favourites), plus sort by date, name or setter.
- **Play** without leaving the app: each puzzle opens in an embedded
  SudokuPad player (the same engine the official site uses), with the rules
  text and links to the original page and the video solve.
- **Installable PWA**: home-screen icon, offline app shell and cached index,
  deep links (`#/p/3522`), dark/light theme.
- **History**: a recently-visited page (top-bar clock icon, or `H`) lists every
  puzzle you've opened, newest first, grouped by day with play counts and
  time since last open.
- **Local state only**: favourites, solved marks and history live in
  `localStorage`. No accounts, no analytics, no backend.
- **Stays fresh**: a scheduled GitHub Action re-scrapes the index daily and
  commits only when something changed.

## How it works

```
scripts/scrape.py  ->                       data/puzzles.json      index (id, date, name, setter, variant, solver, pad id, tags, difficulty, has-solution)
                       data/rules.json        rules text per puzzle, fetched lazily by the player
                       data/progress.json     which puzzle pages have been read (keeps daily runs to 1 request)
                       data/solutions.json    pad id -> 1/0, does SudokuPad ship a stored solution
index.html app.js styles.css sw.js manifest.webmanifest icons/
```

`scrape.py` is stdlib-only Python: it reads the ordered puzzle list from
`/sudokus`, then fetches each `/sudoku?id=N` page once for the setter, app
variant, SudokuPad id and rules. Difficulty comes from the site's own rating —
four requests to `/filter?difficultyfilter=…`, one per level, which covers every
rated puzzle at once (three puzzles have no rating). Solution availability comes
from SudokuPad itself: `GET sudokupad.app/api/puzzle/<pad id>` returns the puzzle
as `scl` + an lz-string/base64 blob (`scripts/lzstring_min.py` decodes it), and
puzzles that ship a stored solution carry it inside — those are the ones whose
check/reveal tools work in the player. Slightly under half of them carry none.
Both detail passes are cached (`progress.json`, `solutions.json`), so a daily
refresh costs six HTTP requests when nothing has been published, plus one
SudokuPad probe per new puzzle.

Refresh runs on **GitHub Actions**: `.github/workflows/scrape.yml` — daily at
06:17 UTC, plus a manual run with a `--full` backfill input. It scrapes, sanity
checks, commits, and pushes; branch-based Pages redeploys on that commit.
GitHub Pages serves `main` from the repository root.

## Refresh automation

`.github/workflows/scrape.yml` is the live mechanism — no host required.

- Daily at 06:17 UTC, or on demand from the Actions tab (`--full` refetches every
  puzzle page, ~15 minutes; the default incremental run is ~6 HTTP requests).
- The sanity step fails the run (and emails you) if the puzzle count collapses,
  a row is malformed, or the difficulty ratings disappear.
- It commits only when data actually changed, so quiet days produce no commits.

`scripts/refresh.sh` does the same thing locally (`scrape -> commit -> push`) for
manual runs; `scripts/github-workflow.yml` is the source of truth for the
workflow if you need to reinstall or edit it.

## Local development

```bash
python3 -m http.server 8080      # any static server; ES modules need http://
open http://localhost:8080
python3 scripts/scrape.py        # refresh data/
```

## Attribution

Puzzle designs and rules belong to their setters; puzzle content is served by
[SudokuPad](https://sudokupad.app) (Sven Neumann) and indexed from
crackingthecryptic.com. This project is an unofficial fan-made browser for that
public index — it hosts no puzzle data of its own beyond titles and rules text,
and links back to the sources on every page.