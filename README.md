# NWN Upscaler

Manifest-first tooling for a Neverwinter Nights texture overhaul pipeline.

This repository follows `.codex/deep-research-report.md`: index resources first, classify them by engine semantics, process only safe cohorts automatically, validate static rules, then package deterministic HAK shards.

## Current Scope

This is the bootstrap foundation, not the final AI art pipeline. It provides:

- `nwntex scan` for deterministic source/resource inventory.
- Backend-manifest ingestion for container-member records emitted by future parser adapters.
- Native KEY table enumeration for NWN BIF-backed resources.
- `nwntex classify` for initial texture taxonomy and manifest generation.
- `nwntex validate` for NWN naming, collision, package-size, and PLT/MTR guardrails.
- `nwntex tools` to report expected external tools.
- `nwntex pack-plan` to write HAK/userpatch ordering plans.
- `nwntex extract` to extract manifest-selected KEY/BIF-backed sources into a work folder.

The scanner indexes loose resources immediately and records NWN containers for scriptable extraction through external tools such as `neverwinter.nim`, `nwn-lib`, `NWNFileFormats`, or NWN Explorer for manual inspection. Container-internal parsing is intentionally pluggable. A separate manifest-first staging helper groups selected resources by source and marks container-backed entries as waiting on a future backend adapter.
With `native_key_scan` enabled, the scanner also enumerates KEY table members from the local install so the manifest can classify real base-game texture records before payload extraction exists.

## Quick Start

```powershell
python -m pip install -e .[dev]
nwntex scan --config config/project.json --out build/index.json
nwntex scan --config config/project.json --backend-manifest build/backend-members.json --out build/index.json
nwntex classify --index build/index.json --out build/manifest.json
nwntex validate --manifest build/manifest.json
nwntex pack-plan --manifest build/manifest.json --out build/pack-plan.json
nwntex extract --index build/index.json --manifest build/manifest.json --output-root work/source --out build/extract-report.json
```

### Full Overhaul Pipeline

For the complete texture overhaul workflow:

```powershell
# 1. Scan and index
nwntex scan --config config/project.json --out build/index.json

# 2. Classify textures by engine semantics
nwntex classify --index build/index.json --out build/manifest.json

# 3. Validate manifest
nwntex validate --manifest build/manifest.json

# 4. Extract sources (fixed opaque monsters first)
nwntex extract --index build/index.json --manifest build/manifest.json --output-root work/source --class fixed_opaque --limit 100

# 5. Process textures through AI upscale and derive maps
nwntex process --manifest build/manifest.json --source-root work/source --output-root work/processed

# 6. Package HAK for distribution
nwntex pack-hak --source work/processed --output dist/mx_mon_a.hak
```

If `nwntex` is not on PATH yet, use:

```powershell
$env:PYTHONPATH='src'
python -m nwntex.cli scan --config config/project.json --out build/index.json
```

## External Tools

Recommended tools from the research report:

- `nwnexplorer` 1.8.5 or newer for human inspection. The current GitHub latest release checked on 2026-05-16 is `virusman/nwnexplorer` `1.8.5`.
- `nwn_resman_*` and `nwn_erf` from `neverwinter.nim` for scriptable resource extraction and HAK packaging.
- FLUX.2 [klein] 4B through Diffusers or ComfyUI for controlled RGB refinement.
- Compressonator or NWN Crunch for DDS compression.

To install the NWN Explorer baseline into an ignored local tools folder:

```powershell
.\scripts\install-nwnexplorer.ps1
```

## Design Rules

- Lowercase output names.
- Resrefs must fit NWN's 16-character limit.
- Diffuse overrides may intentionally collide with base resources; generated auxiliary maps must be namespaced.
- PLT resources are special/manual by default.
- VFX/procedural, alpha/translucent, eye/emissive, and existing material-stack resources are review/manual by default.
- HAK output is sharded; the generated package plan is the authoritative load order.
