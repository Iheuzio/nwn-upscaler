# Audit Log

## Entries

## Audit Entry - 2026-05-16 20:14 -04:00

Task: Helix setup for NWN upscaler agentic workflow.

Agent: Helix manager.

Verdict: in progress.

Evidence Reviewed:
- `.codex/orchestrator/orchestrator_ex.md`
- `.codex/orchestrator/master_prompt.md`
- `.codex/agents/README.md`
- `.codex/deep-research-report.md`
- `.codex/memories.md`

Findings:
- Existing orchestrator roadmap/state were largely inherited from a different game-engine project context.
- Created two NWN-specific worker folders from the template and dispatched bounded inspector/executor tasks.

Risks Remaining:
- Roadmap JSON still contains stale inherited task history and needs normalization after the inspector returns.
- Executor output must be audited before integration.

Next Action:
- Wait for McClintock and Meitner reports, then accept, revise, or reject their findings/changes.

## Audit Entry - 2026-05-16 20:30 -04:00

Task: NWN-T001 roadmap/orchestrator alignment inspection.

Agent: agent-nwn-roadmap-inspector-001 / McClintock.

Verdict: accepted.

Evidence Reviewed:
- Agent final report.
- `.codex/orchestrator/state.md`
- `.codex/orchestrator/roadmap.json`
- `.codex/memories.md`
- `src/nwntex/scan.py`
- `config/monster_taxonomy.json`
- `src/nwntex/packaging.py`

Findings:
- The inspector correctly identified stale inherited editor-engine control-plane context.
- The inspector correctly identified the missing container-member backend as the main technical blocker.
- Recommended future tasks were concrete and non-overlapping.

Risks Remaining:
- Backend choice remains undecided.
- Taxonomy and packaging remain bootstrap-level.

Next Action:
- Keep `NWN-T003` as the next recommended worker task.

## Audit Entry - 2026-05-16 20:30 -04:00

Task: NWN-T002 resource backend foundation slice.

Agent: agent-nwn-pipeline-executor-001 / Meitner.

Verdict: accepted_with_notes.

Evidence Reviewed:
- Agent final report.
- `src/nwntex/staging.py`
- `tests/test_staging.py`
- `README.md`
- `docs/bootstrap-pipeline.md`
- Test command output: `$env:PYTHONPATH='src'; python -m unittest discover -s tests`

Findings:
- Added a pure staging-plan helper with explicit states for ready, container-backend-needed, missing-index, and missing-source entries.
- Added tests covering source grouping, container-backed pending state, and missing index entries.
- Preserved existing CLI behavior.

Risks Remaining:
- Staging is library-only. CLI exposure should wait until a real backend adapter exists.
- Real extraction still depends on a future parser/extractor backend.

Next Action:
- Use the stage-plan contract in `NWN-T003`.

## Audit Entry - 2026-05-16 20:45 -04:00

Task: NWN-T003 resource backend adapter.

Agent: Helix manager.

Verdict: accepted_with_notes.

Evidence Reviewed:
- `src/nwntex/backends/manifest.py`
- `src/nwntex/scan.py`
- `src/nwntex/cli.py`
- `tests/test_scan_packaging.py`
- `docs/bootstrap-pipeline.md`
- `README.md`

Findings:
- Added fixture-first backend manifest ingestion.
- `scan` now accepts repeated `--backend-manifest` inputs and config-level `backend_manifests`.
- Backend records normalize into the existing resource index schema and are marked as container members.
- Existing scan behavior is preserved when no backend manifest is present.
- Reviewer feedback was applied: backend-local source definitions are out of scope for v1, duplicate manifest paths are deduped, and UTF-8 BOM manifests are accepted.
- Added native KEY table enumeration for known NWN restypes and verified it against the local NWN:EE install.
- Local scan now indexes 70,794 resources with 70,731 native KEY members; classify emits 37,268 resources and validate passes.
- Added variable BIF payload extraction and `nwntex extract`.
- Controlled smoke extraction succeeded for `mitd01_a01.tga` from `xp1_textures.bif`, producing 812 bytes and SHA1 `73b6c059985f3758c5a588fff0eae60af9dbd477`.

Risks Remaining:
- Fixed BIF resources are not supported.
- ERF/HAK payload extraction is still not implemented.
- Extraction currently needs a manifest; extraction filters are still needed for safe small cohorts.

Next Action:
- Proceed to `NWN-T004` taxonomy expansion or add extraction filters for safe small cohorts.

## Audit Entry - 2026-05-16 21:20 -04:00

Task: NWN-T004 taxonomy expansion.

Agent: Helix manager.

Verdict: accepted_with_notes.

Evidence Reviewed:
- `config/monster_taxonomy.json`
- `src/nwntex/classify.py`
- `tests/test_classify_validate.py`
- `docs/bootstrap-pipeline.md`
- Local classify/validate output.

Findings:
- Added ordered classification rules for PLT, VFX/procedural, material metadata, existing material stacks, eye/emissive, alpha-cutout, translucent, and fixed opaque resources.
- Added `match: any` support for broad hazard buckets.
- Local manifest distribution: 29,766 fixed opaque auto, 5,249 review, 2,246 manual-special.
- Full local classify and validate pass with 37,261 manifest resources.

Risks Remaining:
- Rules are filename/resource-type heuristics. Model, TXI, and MTR reference parsing is still required before production approval.
- Broad VFX/alpha/translucent patterns may over-route some assets to review; this is acceptable for safety.

Next Action:
- Add reference parsing or extraction filters for small safe cohorts.

## Audit Entry - 2026-05-16 21:35 -04:00

Task: Safe-cohort extraction filters.

Agent: Helix manager.

Verdict: accepted.

Evidence Reviewed:
- `src/nwntex/extract.py`
- `src/nwntex/cli.py`
- `tests/test_extract.py`
- `docs/bootstrap-pipeline.md`
- Real extraction report `build/extract-filter-smoke.json`

Findings:
- Added extraction filters for manifest class, recipe route, restype, resref prefix, resref substring, and limit.
- Added test coverage for filtered extraction and selected-count reporting.
- Real smoke extraction succeeded with `--class fixed_opaque --route auto --restype tga --limit 5`, extracting five resources from `xp1_textures.bif`.

Risks Remaining:
- Filters reduce blast radius but do not replace semantic reference parsing or visual QA.
- Extraction still writes raw source payloads only; normalization/upscale stages are not implemented.

Next Action:
- Add model/TXI/MTR reference parsing.

