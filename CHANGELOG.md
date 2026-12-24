# Changelog

## [Unreleased]

### Added

- `--end-timer` shows the wall-clock end of the access from the earliest active timer, so
  extended sessions display their real end.
- Lifetimes read from a whole-hour or whole-minute `RuntimeMaxSec` when `--duration` is absent.

### Changed

- Remaining times of one hour or more read as hours and minutes.

## [0.1.0] - 2026-12-23

### Added

- SSH status, address copying and a settings launcher for the COSMIC panel.
