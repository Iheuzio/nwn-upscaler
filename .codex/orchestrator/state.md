# Orchestrator State

## North Star

Build a deterministic, manifest-first Neverwinter Nights texture overhaul pipeline that can index resources, classify texture semantics, safely process fixed-texture assets, validate NWN constraints, and package override/HAK outputs.

## Active Branch

- `main`

## Active Agent Limit

- 5 active workers maximum unless explicitly changed.

## Active Agents

- None. `agent-nwn-roadmap-inspector-001` and `agent-nwn-pipeline-executor-001` completed and were accepted.

## Current Priorities

1. External tool integration: `nwn_resman_extract`, `nwn_erf`, `compressonatorcli`.
2. Preserve the deep research report's manifest-first architecture: scan, classify, stage, extract, normalize, upscale, derive maps, write MTR/TXI, compress DDS, validate, pack, smoke test.
3. Keep PLT, TXI-heavy, alpha/translucent, VFX, and existing material assets guarded by review/manual routes.
4. Keep no-UI CLI verification and tests as the first-class validation path for future agents.
5. Track external tool availability explicitly.

## Current Implementation

- Python package scaffold lives under `src/nwntex`.
- CLI commands exist for `scan`, `classify`, `validate`, `tools`, `pack-plan`, `extract`, `process`, `compress`, `pack-hak`, and `gallery`.
- `scan` indexes loose resources and top-level NWN containers for the local NWN:EE Steam layout and legacy texturepack paths.
- `scan` natively enumerates KEY table members and ERF/HAK containers.
- `classify` creates a bootstrap manifest for runtime-winning texture/material records.
- `classify` now uses semantic reference parsing from TXI/MTR files for improved accuracy.
- `validate` checks NWN naming/collision/PLT guardrails.
- `pack-plan` writes deterministic HAK/userpatch ordering plans.
- `staging.build_stage_plan` groups manifest resources by source and marks loose resources as ready, container-backed resources as needing a backend, and unresolved entries explicitly.
- `extract` extracts selected runtime-winning resources (KEY/BIF/ERF) into a work folder and reports payload size/SHA1.
- `extract` supports class, route, restype, resref prefix/contains, and limit filters for small safe cohorts.
- `process` runs AI upscale pipeline with FLUX.2 klein 4B support and derivative map generation.
- `gallery` builds HTML validation galleries for QA review.
- Web UI implemented with Flask for pipeline visualization and gallery preview.
- TXI parser extracts texture references from model files.
- MTR parser extracts material definitions.
- Reference graph builder connects models to textures semantically.

## External Tools

- NWN Explorer `1.8.5` installed locally at `tools/external/nwnexplorer/nwnexplorer.exe` for human inspection.
- Missing scriptable tools: `nwn_resman_extract`, `nwn_erf`, and `compressonatorcli`.

## Accepted Agent Work

- `NWN-T001`: McClintock / read-only roadmap inspector.
  - Confirmed the bootstrap direction is sound and identified stale control-plane state, missing container backend, minimal taxonomy, and skeletal packaging.
- `NWN-T002`: Meitner / scoped executor.
  - Added `src/nwntex/staging.py`.
  - Added `tests/test_staging.py`.
  - Updated `README.md` and `docs/bootstrap-pipeline.md`.
  - Tests passed: `$env:PYTHONPATH='src'; python -m unittest discover -s tests`.
- `NWN-T003`: Helix manager with Ohm read-only review.
  - Added fixture-first backend manifest ingestion.
  - Added CLI `--backend-manifest` support.
  - Added BOM-tolerant JSON loading for backend/tool output.
  - Added native KEY table enumeration for known NWN resource types.
  - Added variable BIF payload extraction and `nwntex extract`.
  - Added tests for backend ingestion, priority resolution, dedupe, BOM tolerance, and unknown source rejection.
  - Tests passed: `$env:PYTHONPATH='src'; python -m unittest discover -s tests`.
- `NWN-T004`: Helix manager with Ohm read-only review.
  - Expanded taxonomy for VFX/procedural, existing material stack, eye/emissive, alpha-cutout, translucent, PLT, metadata, and fixed opaque assets.
  - Added classification tests proving route decisions and validation guardrails.
  - Tests passed: `$env:PYTHONPATH='src'; python -m pytest tests/`.
- `NWN-T005`: Helix manager (self-executed).
  - Implemented FLUX.2 klein 4B integration in `src/nwntex/process.py`.
  - Added `flux` optional dependency in `pyproject.toml`.
  - Fixed ERF/HAK entry format bugs in `src/nwntex/backends/erf.py`.
  - Added ERF extraction backend support in `src/nwntex/extract.py`.
  - Added `_extract_loose_resource()` for loose file copying.
  - Added validation gallery module `src/nwntex/gallery.py`.
  - Integrated `gallery` CLI command.
  - Added integration tests in `tests/test_integration.py`.
  - All 22 tests passed: `$env:PYTHONPATH='src'; python -m pytest tests/ -v`.
- `NWN-T007`: Athena / web application implementation.
  - Implemented Flask-based web UI with pipeline status dashboard.
  - Added gallery preview with side-by-side comparison.
  - Added extraction controls with filter support.
  - Integrated with existing CLI pipeline commands.
- `NWN-T008`: Pythagoras / reference parsing.
  - Implemented TXI parser for texture reference extraction.
  - Implemented MTR parser for material definition parsing.
  - Built reference graph connecting models to textures.
  - Updated classification to use semantic references.

## Open Work

1. External tool integration: `nwn_resman_extract`, `nwn_erf`, `compressonatorcli`.
2. Real FLUX.2 klein 4B testing when diffusers is available in environment.
3. Gallery module expansion with batch comparison and diff visualization.

## Known Risks

- Current scan/classify/extract flow supports KEY/BIF/ERF extraction. ERF/HAK extraction is implemented but needs real NWN paths for testing.
- Taxonomy and extraction filters are conservative; safe cohorts still need visual/content review before AI processing.
- FLUX integration preserves alpha externally; deterministic fallback upscale is available when diffusers is not installed.
- Current packaging is a deterministic order plan, not final HAK creation.
