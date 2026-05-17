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

1. Add model/TXI/MTR reference parsing.
2. Preserve the deep research report's manifest-first architecture: scan, classify, stage, extract, normalize, upscale, derive maps, write MTR/TXI, compress DDS, validate, pack, smoke test.
3. Keep PLT, TXI-heavy, alpha/translucent, VFX, and existing material assets guarded by review/manual routes.
4. Keep no-UI CLI verification and tests as the first-class validation path for future agents.
5. Track external tool availability explicitly.

## Current Implementation

- Python package scaffold lives under `src/nwntex`.
- CLI commands exist for `scan`, `classify`, `validate`, `tools`, and `pack-plan`.
- `scan` indexes loose resources and top-level NWN containers for the local NWN:EE Steam layout and legacy texturepack paths.
- `classify` creates a bootstrap manifest for runtime-winning texture/material records.
- `validate` checks NWN naming/collision/PLT guardrails.
- `pack-plan` writes deterministic HAK/userpatch ordering plans.
- `staging.build_stage_plan` groups manifest resources by source and marks loose resources as ready, container-backed resources as needing a backend, and unresolved entries explicitly.
- `scan` can ingest optional backend manifests from config or `--backend-manifest`, allowing parser tools to feed container-member records into the existing index schema.
- Native KEY table enumeration is enabled and currently indexes base-game container members without extracting payload bytes.
- `extract` can extract selected runtime-winning KEY/BIF-backed resources into a work folder and reports payload size/SHA1.
- `extract` supports class, route, restype, resref prefix/contains, and limit filters for small safe cohorts.
- Taxonomy now routes PLT, VFX/procedural, existing material-stack, eye/emissive, alpha-cutout, translucent, metadata, and fixed opaque resources separately.

## External Tools

- NWN Explorer `1.8.5` installed locally at `tools/external/nwnexplorer/nwnexplorer.exe` for human inspection.
- Missing scriptable tools: `nwn_resman_extract`, `nwn_erf`, and `compressonatorcli`.

## Accepted Agent Work

- `NWN-T001`: McClintock / read-only roadmap inspector.
  - Confirmed the bootstrap direction matches the research report.
  - Identified stale inherited control-plane state, missing container backend, minimal taxonomy, and skeletal package planning.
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

## Open Work

1. Reference parsing for model/TXI/MTR relationships.
2. `NWN-T005`: extraction staging and size-aware packaging.
3. ERF/HAK extraction.

## Known Risks

- Current scan/classify/extract flow can enumerate KEY-backed resources and extract selected variable BIF payloads. It does not yet support fixed BIF resources or ERF/HAK payload extraction.
- Taxonomy and extraction filters are conservative; safe cohorts still need visual/content review before AI processing.
- Current taxonomy is heuristic and should not be treated as production approval until reference parsing exists.
- Current packaging is a deterministic order plan, not final HAK creation.
- FLUX integration must preserve alpha externally until a robust alpha path is proven.
