# Changelog

## Unreleased

### Added

- Added a pytest suite in `tests/`. It checks hand rankings for every variant, exact and
  Monte Carlo equity against published preflop values, hi-lo and lowball edge cases, and
  compares the evaluators with independent brute-force implementations. `selftest.py` is
  unchanged and still runs, both directly and from the suite.
- Added `pyproject.toml` (Python 3.10 or newer, no runtime dependencies, a `poker` console
  script, ruff and pytest configuration), an MIT `LICENSE`, an English `README.md`, and
  GitHub Actions CI that runs ruff and pytest on Python 3.10–3.13.

### Fixed

- 2-7 lowball: hand descriptions used the standard ranking, in which A-2-3-4-5 is a straight.
  As a result, a suited A-5-4-3-2 was described as "Стрит-флеш до пятёрки"
  (5-high straight flush) when it is an ace-high flush in 2-7. The hand score was already
  correct; only the text was wrong. `core.evaluator.describe()` now takes a `wheel`
  argument, and `describe_deuce_to_seven()` passes `wheel=False`.
- `poker.py`: the usage example `holdem equity AhKh --board Kh7h2c --vs KsQd` used the
  K♥ twice, so the program rejected it. It now reads `9h8h --board Kh7h2c --vs KsQd`.
- `texas_holdem/drills.py`: `quiz_preflop` was defined twice, identically. The duplicate is
  removed.
- Removed unused imports reported by ruff. `SystemExit` raised while handling Ctrl-C or EOF
  now uses `from None`.
