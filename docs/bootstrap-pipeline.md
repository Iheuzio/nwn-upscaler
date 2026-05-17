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
python -m nwntex.cli extract --config config/project.json --index build/index.json --manifest build/manifest.json --output-root work/source --out build/extract-report.json
python -m nwntex.cli tools --config config/project.json
```

To include container-member records emitted by a backend adapter:

```powershell
python -m nwntex.cli scan --config config/project.json --backend-manifest build/backend-members.json --out build/index.json
```

## What Scan Does Today

`scan` detects:

- NWN:EE `data/*.bif` containers.
- `data/nwn_base.key` and `data/nwn_retail.key`.
- Install-level `ovr`.
- User document `development` and `override` folders when they exist.
- Legacy `texturepacks/*.erf` paths when present.

It records container files as sources. When `native_key_scan` is enabled, it also enumerates KEY file resource tables and adds matching texture/material/model records as container members. This enumerates resource names, types, BIF membership, and runtime precedence; it does not extract payload bytes yet.

Additional BIF/KEY/ERF enumeration can be supplied through backend manifests from config with `backend_manifests` or from the CLI with repeated `--backend-manifest` arguments. A later extractor backend should still be implemented through a scriptable NWN parser, preferably `neverwinter.nim` utilities, `nwn-lib`, or `NWNFileFormats`. NWN Explorer remains useful for human spot checks, but it is not the batch automation core.

## Native KEY Scan

`native_key_scan` is enabled in `config/project.json`. The native reader supports KEY `V1  ` and `V1.1` headers, reads the file table/name table/key table, maps the high bits of each resource ID to the owning BIF index, and maps known NWN restypes into extensions.

Currently mapped restypes:

- `3` -> `tga`
- `6` -> `plt`
- `2002` -> `mdl`
- `2017` -> `2da`
- `2022` -> `txi`
- `2033` -> `dds`
- `2072` -> `mtr`

Payload size and content hashes are resolved during extraction because the KEY table does not contain payload offsets/sizes. The BIF reader handles variable resource tables and writes selected manifest sources into `work/source`.

## Backend Manifest Contract

Backend manifests let parser-specific tools enumerate container members without coupling the scanner to one parser implementation.

```json
{
  "schema": 1,
  "backend": "fixture-or-tool-name",
  "resources": [
    {
      "source_id": "nwn_base_key",
      "name": "c_orc.dds",
      "relative_path": "textures_01.bif/c_orc.dds",
      "size_bytes": 12345,
      "sha1": "optional"
    }
  ]
}
```

Rules:

- `source_id` must match a configured source. Backend-local source definitions are intentionally out of scope for v1.
- `name` may be used instead of explicit `resref` and `restype`.
- Backend resources are marked `is_container_member: true`.
- Priority, source kind, and physical container path inherit from the source unless explicitly overridden.
- Missing backend manifest paths are ignored so local configs can reference optional generated files safely.
- Repeated backend manifest paths are deduplicated.

This is a fixture-first adapter. It does not parse BIF/KEY/ERF by itself; it defines the stable handoff that real parser tools must emit.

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
- VFX/procedural and likely UI/effect resources route to `manual_special`.
- Existing material-stack components such as `_n`, `_r`, `_s`, `_h`, `_i`, `_m`, and `_b` route to review.
- Eye/emissive, alpha-cutout, and translucent cues route to review.
- Plain `.dds` and `.tga` resources default to `fixed_opaque` only after the protected classes fail to match.

This matches the report's guidance: fixed opaque creature textures are the first automation target; PLT, VFX, alpha, and existing material semantics stay guarded.

On the current local NWN:EE install, the expanded taxonomy classifies 37,261 runtime-winning texture/material resources:

| Class | Count | Route |
|---|---:|---|
| `fixed_opaque` | 29,766 | auto |
| `existing_material_stack` | 4,081 | review |
| `plt_tintable` | 1,565 | manual_special |
| `vfx_or_procedural` | 681 | manual_special |
| `material_metadata` | 596 | review |
| `fixed_translucent` | 376 | review |
| `fixed_alpha_cutout` | 190 | review |
| `eye_emissive` | 6 | review |

These are filename/resource-type heuristics, not final semantic truth. Model/TXI/MTR reference parsing is still required before production approval.

## Validation Rules

`validate` currently checks:

- 16-character resref limit.
- Lowercase output names.
- Invalid path/name characters.
- Output collisions.
- PLT recipes must not specify `texture0`.
- NWSync practical file-size warnings when source size is known.

## Extraction

`nwntex extract` consumes an index and manifest, then extracts selected runtime-winning KEY/BIF-backed resources:

```powershell
python -m nwntex.cli extract --index build/index.json --manifest build/manifest.json --output-root work/source --out build/extract-report.json --class fixed_opaque --route auto --restype tga --limit 25
```

Filter options:

- `--class <name>`: manifest class, repeatable.
- `--route <name>`: recipe route, repeatable.
- `--restype <type>`: resource type such as `dds` or `tga`, repeatable.
- `--resref-prefix <prefix>`: repeatable.
- `--resref-contains <text>`: repeatable.
- `--limit <n>`: maximum selected manifest resources to attempt.

Current limitations:

- Supports variable BIF resources referenced by native KEY enumeration.
- Does not yet support fixed BIF resources.
- Does not yet support ERF/HAK payload extraction.
- Writes outputs by `winner_key`, so later normalization stages should move from `work/source` to class-specific working buffers.
- Filters are applied before extraction and are intended for small safe cohorts.

## Next Backend Slice

The next useful backend work is:

1. Populate size/hash metadata back into a derived index or extraction report.
2. Add ERF/HAK payload extraction.
3. Add TXI/MTR/reference parsing.
