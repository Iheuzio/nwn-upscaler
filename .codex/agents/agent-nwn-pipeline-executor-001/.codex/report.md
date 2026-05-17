# Report

## Task

NWN-T002: Implement one narrow resource-backend foundation slice.

## Summary

Implemented a pure staging-plan helper that groups manifest-selected resources by source and marks each resource as ready, needing a container backend, missing from the index, or missing its source.

## Files Changed

- `src/nwntex/staging.py`
- `tests/test_staging.py`
- `docs/bootstrap-pipeline.md`
- `README.md`

## Commands Run

- `Get-Content` on assigned docs/source files.
- `rg -n` searches for existing staging/backend hooks.
- `git status --short`
- `git diff --stat`

## Tests Run

- `$env:PYTHONPATH='src'; python -m unittest discover -s tests`
- Result: 6 tests passed.

## Risks

- Container-internal BIF/KEY/ERF enumeration still depends on a future parser or extractor backend.
- The staging helper is library-only until a backend exists.

## Open Questions

- Which backend should own the first real container-member enumeration pass?
- Should stage-plan generation become a CLI command after the backend exists?
