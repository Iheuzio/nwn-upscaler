# Reference Parsing

The reference parsing system extracts resource dependencies from NWN texture files.

## Supported Formats

| Format | Extension | Purpose |
|--------|-----------|---------|
| MDL    | .mdl/.mdx | 3D model bitmap references |
| MTR    | .mtr      | Material texture slot mappings |
| TXI    | .txi      | Texture parameters, procedural controllers |
| PLT    | .plt      | Tint layer definitions |

## Usage

### CLI

```bash
python -m nwntex scan --parse-refs --config config/project.json
```

### Python API

```python
from nwntex.refgraph import build_ref_graph, RefGraph

# Build reference graph from scanned resources
graph = build_ref_graph(resources, parse_refs=True)

# Query references
refs = graph.get_references("texture_name")
dependents = graph.get_dependents("texture_name")
upstream = graph.find_upstream("model_name", restype_filter="dds")
```

## Reference Graph Structure

- **Nodes**: Resources (textures, models, materials)
- **Edges**: Dependencies (bitmap, texture, tint_layer)

## Integration Points

1. `scan_project()` - Builds graph when `parse_refs=True`
2. `classify_resource()` - Can use reference data for classification
3. Manifest - Stores reference graph in `reference_graph` field