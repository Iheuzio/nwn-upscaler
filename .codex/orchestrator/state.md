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

1. Add a scriptable container-member enumeration/extraction backend before attempting FLUX or DDS generation.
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

## Open Work

1. `NWN-T003`: resource backend adapter.
2. `NWN-T004`: taxonomy and classification expansion.
3. `NWN-T005`: extraction staging and size-aware packaging.

## Known Risks

- Current scan/classify output tops out at container placeholders for base game assets; no internal BIF/KEY/ERF texture members are indexed yet.
- Current taxonomy is intentionally minimal and should not be treated as production classification.
- Current packaging is a deterministic order plan, not final HAK creation.
- FLUX integration must preserve alpha externally until a robust alpha path is proven.
