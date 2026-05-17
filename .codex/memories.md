# Project Memories

This file preserves durable context for the NWN upscaler project. Use it before starting work so project intent, current architecture, known issues, and next steps are not lost.

## Working Agreements

- Follow `.codex/deep-research-report.md` as the controlling technical plan.
- Prefer small, testable slices over broad feature drops.
- Inspect existing code and docs before editing.
- Update docs when architecture, roadmap, API contracts, or workflow changes.
- Add or update tests for meaningful behavior.
- Report exactly what was built, what was tested, what failed, and what remains.
- Do not claim a command ran unless it actually ran.

## Project Direction

- Build a manifest-first Neverwinter Nights texture overhaul pipeline.
- Treat indexing, classification, staging, validation, and packaging as first-class systems before AI image generation.
- Use NWN Explorer for human inspection and scriptable NWN resource tools for batch extraction/packing.
- Use FLUX.2 [klein] 4B later as a controlled RGB refinement stage, with alpha and PLT semantics owned by the pipeline.
- Target safe fixed-texture assets first; route PLT, TXI-heavy, alpha/translucent, VFX, and existing material assets to review/manual paths.

## Current Architecture

- Bootstrap Python CLI package lives under `src/nwntex`.
- Commands:
  - `scan`
  - `classify`
  - `validate`
  - `tools`
  - `pack-plan`
- `scan` indexes loose resources and top-level NWN containers. Container-internal BIF/KEY/ERF enumeration is intentionally pending a pluggable backend.
- `classify` generates a bootstrap manifest from runtime winners.
- `validate` enforces NWN naming, collision, PLT, and size guardrails.
- `pack-plan` writes deterministic package/load-order plans.
- `staging.build_stage_plan` provides a library-only handoff for future extraction backends.

## Important Behavior Decisions

- NWN:EE Steam layout is supported via `data/*.bif`, `data/nwn_base.key`, `data/nwn_retail.key`, and install `ovr`.
- Legacy `texturepacks/*.erf` paths remain in config for older layouts.
- PLT assets are manual-special by default; they must not be treated as ordinary RGB diffuse textures.
- Generated auxiliary maps are resref-truncated to fit the 16-character NWN naming rule.
- Diffuse overrides may intentionally collide with base resrefs; generated auxiliary maps should be namespaced.
- Build outputs under `build/` and local tools under `tools/external/` are ignored by git.

## Current Project Files Of Interest

- `src/nwntex/cli.py`
- `src/nwntex/scan.py`
- `src/nwntex/classify.py`
- `src/nwntex/staging.py`
- `src/nwntex/validate.py`
- `src/nwntex/packaging.py`
- `config/project.json`
- `config/monster_taxonomy.json`
- `docs/bootstrap-pipeline.md`
- `.codex/orchestrator/roadmap.json`
- `.codex/orchestrator/state.md`

## Current Data Files

- Local verification generated `build/index.json`, `build/manifest.json`, and `build/pack-plan.json`; these are ignored and should be regenerated.

## Known Issues And Risks

- Container-member enumeration is not implemented yet. Current local scan indexes 63 top-level local NWN EE containers/resources but classifies 0 texture resources until internal resources are indexed.
- Scriptable parser/packer/compressor tools are missing: `nwn_resman_extract`, `nwn_erf`, and `compressonatorcli`.
- NWN Explorer latest was checked against GitHub as `1.8.5` released 2026-04-07 and installed locally at ignored `tools/external/nwnexplorer/nwnexplorer.exe`.
- Python is available as `python` 3.11.9; the `py` launcher is not available on PATH.
- Current taxonomy is bootstrap-minimal and needs expansion before production classification.
- Current packaging is deterministic ordering only, not real HAK creation.

## Near-Term Next Steps

- `NWN-T003`: add a resource backend adapter for container-member enumeration.
- Add fixture-based tests for parser output normalization and runtime-winner resolution across container members.
- Add first extraction command that stages selected manifest sources into `work/source`.
- `NWN-T004`: expand taxonomy/classification rules using report-driven classes.
- `NWN-T005`: add size-aware packaging and extraction staging.

## Medium-Term Next Steps

- Add MTR writer and DDS compression command wrappers after extraction is real.
- Wire FLUX.2 [klein] 4B as a controlled RGB refinement stage with external alpha preservation.
- Add deterministic fallback upscale lane.
- Add gallery module/QA support once real creature cohorts are manifestable.

## Testing Baseline

- `$env:PYTHONPATH='src'; python -m unittest discover -s tests`
- Last run: 6 tests passed.

## Planning Reminder

When continuing this project, use this sequence:

1. Read this file.
2. Read `.codex/planning-and-problem-solving-guide.md`.
3. Read `.codex/deep-research-report.md` for pipeline constraints.
4. Inspect the relevant source files.
5. State a small plan.
6. Implement one slice.
7. Test.
8. Update docs and this memory file if project state changes.
