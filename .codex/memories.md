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
  - `extract`
  - `process` (AI upscale pipeline)
  - `compress` (DDS compression)
  - `pack-hak` (HAK packaging)
  - `gallery` (QA validation gallery)
- `scan` indexes loose resources and top-level NWN containers. Container-internal BIF/KEY/ERF enumeration is implemented.
- `scan` natively enumerates KEY table members when `native_key_scan` is enabled, including known texture/material/model restypes.
- `scan` also enumerates ERF/HAK containers for legacy texturepacks.
- `classify` generates a bootstrap manifest from runtime winners.
- `classify` uses ordered conservative taxonomy rules for protected asset classes before defaulting to fixed opaque.
- `validate` enforces NWN naming, collision, PLT, and size guardrails.
- `pack-plan` writes deterministic package/load-order plans.
- `staging.build_stage_plan` provides a library-only handoff for future extraction backends.
- `extract` extracts selected runtime-winning KEY/BIF/ERF-backed resources into a work folder and emits payload size/SHA1.
- `extract` has filters for class, route, restype, resref prefix/contains, and limit.
- `process` runs AI upscale pipeline with FLUX.2 klein 4B support and derivative map generation.
- `gallery` builds HTML validation galleries for QA review.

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
- `src/nwntex/backends/manifest.py`
- `src/nwntex/backends/key.py`
- `src/nwntex/backends/bif.py`
- `src/nwntex/backends/erf.py`
- `src/nwntex/extract.py`
- `src/nwntex/process.py`
- `src/nwntex/gallery.py`
- `src/nwntex/validate.py`
- `src/nwntex/packaging.py`
- `src/nwntex/pack_hak.py`
- `src/nwntex/dds_compress.py`
- `config/project.json`
- `config/monster_taxonomy.json`
- `docs/bootstrap-pipeline.md`
- `.codex/orchestrator/roadmap.json`
- `.codex/orchestrator/state.md`

## Current Data Files

- Local verification generated `build/index.json`, `build/manifest.json`, and `build/pack-plan.json`; these are ignored and should be regenerated.

## Known Issues And Risks

- Native KEY enumeration and variable BIF extraction are implemented. Current local scan indexes 70,794 resources, 70,731 container members, and classifies 37,261 manifest resources.
- Scriptable parser/packer/compressor tools are missing: `nwn_resman_extract`, `nwn_erf`, and `compressonatorcli`.
- NWN Explorer latest was checked against GitHub as `1.8.5` released 2026-04-07 and installed locally at ignored `tools/external/nwnexplorer/nwnexplorer.exe`.
- Python is available as `python` 3.11.9; the `py` launcher is not available on PATH.
- Current taxonomy is expanded but heuristic; model/TXI/MTR reference parsing is still needed before production approval.
- Current packaging is deterministic ordering only, not real HAK creation.
- FLUX.2 klein 4B is integrated as optional dependency (`pip install nwn-upscaler[flux]`) with deterministic fallback.

## Near-Term Next Steps

- Add model/TXI/MTR reference parsing.
- `NWN-T005`: add size-aware packaging and extraction staging.
- Test FLUX.2 integration when diffusers is available in the environment.

## Medium-Term Next Steps

- Add MTR writer and DDS compression command wrappers after extraction is real.
- Wire FLUX.2 [klein] 4B as a controlled RGB refinement stage with external alpha preservation.
- Add deterministic fallback upscale lane.
- Add gallery module/QA support once real creature cohorts are manifestable.

## Testing Baseline

- `$env:PYTHONPATH='src'; python -m unittest discover -s tests`
- Last run: 22 tests passed (added 3 integration tests).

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
