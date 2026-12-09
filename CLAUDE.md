# Working on this repository

- **Every update gets a changelog entry** (Joe, 9 Dec 2026). Any commit that
  changes what the program does, what it writes or what a user sees adds an
  entry to `CHANGELOG.md` in the same commit: under today's date at the top
  (a new `## <day> <Month> <year>` heading if there isn't one), in plain
  words for someone running the program, ending with the commit number in
  brackets. The number is added in a follow-up commit once known. Docs-only
  commits may share one line. No commit to `main` without it.
- Commits are authored as `Polytracker <Polytracker@users.noreply.github.com>`.
- Changes to the copied scripts in `liner/` are also listed, with their
  reason, in `liner/PROVENANCE.md`.
- Run the tests one file at a time (`DEVELOPING.md`, Tests), in a scratch
  copy, never in the owner's own clone, and never with the real keys file.
- Messages the program prints never mention Claude: other people run it.
