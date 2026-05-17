# Bootstrap Pipeline

This project starts with the deterministic pipeline recommended in `.codex/deep-research-report.md`:

```text
scan -> classify -> validate -> pack-plan
```

The current bootstrap does not attempt to generate art. It creates the safe foundation needed before FLUX, DDS compression, and HAK packing are allowed to touch real assets.

## Commands

```powershell
$env:PYTHONPATH='src'
python -m nwntex.cli scan --config config/project.json --out build/index.json
python -m nwntex.cli classify --config config/project.json --index build/index.json --out build/manifest.json
python -m nwntex.cli validate --config config/project.json --manifest build/manifest.json
python -m nwntex.cli pack-plan --config config/project.json --manifest build/manifest.json --out build/pack-plan.json
python -m nwntex.cli tools --config config/project.json
```

## What Scan Does Today

`scan` detects:

- NWN:EE `data/*.bif` containers.
- `data/nwn_base.key` and `data/nwn_retail.key`.
- Install-level `ovr`.
- User document `development` and `override` folders when they exist.
- Legacy `texturepacks/*.erf` paths when present.

It records container files as sources. Internal BIF/KEY/ERF enumeration is the next backend layer and should be implemented through a scriptable NWN parser, preferably `neverwinter.nim` utilities, `nwn-lib`, or `NWNFileFormats`. NWN Explorer remains useful for human spot checks, but it is not the batch automation core.

## Stage Plan Foundation

The current codebase also includes a pure staging helper, `nwntex.staging.build_stage_plan(index, manifest)`, that keeps the manifest-first flow intact while giving future backend work a stable handoff contract.

It produces a deterministic plan with:

- `resources` in manifest order.
- `sources` grouped by origin source.
- `stage_state` values of `ready`, `needs_container_backend`, `missing_index_entry`, or `missing_source`.
- `staging_root` defaulting to `work/source`.

Loose sources resolve to `ready`. Container-backed resources remain `needs_container_backend` until a parser or extractor backend can enumerate them, which keeps the current CLI behavior unchanged while making the next backend slice easier to stage.

## Taxonomy Defaults

- `.plt` resources route to `manual_special`.
- `.mtr` and `.txi` resources route to review.
- Plain `.dds` and `.tga` resources default to `fixed_opaque` unless filename cues route them to alpha review.

This matches the report's guidance: fixed opaque creature textures are the first automation target; PLT, VFX, alpha, and existing material semantics stay guarded.

## Validation Rules

`validate` currently checks:

- 16-character resref limit.
- Lowercase output names.
- Invalid path/name characters.
- Output collisions.
- PLT recipes must not specify `texture0`.
- NWSync practical file-size warnings when source size is known.

## Next Backend Slice

The next useful implementation is a `resman` adapter:

1. Locate `nwn_resman_extract` and related tools.
2. Enumerate texture resources inside `nwn_base.key` plus BIFs in priority order.
3. Populate `build/index.json` with container-member resources.
4. Extract only selected manifest resources into `work/source`.
5. Add tests with fixture output from the adapter.
