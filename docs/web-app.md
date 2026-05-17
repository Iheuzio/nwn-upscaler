# NWN Texture Overhaul Web Application

## Overview

The NWN Upscaler web application provides a browser-based interface for the Neverwinter Nights texture overhaul pipeline. It wraps the existing `nwntex` CLI commands and provides a user-friendly interface for all pipeline stages.

## Installation

```bash
pip install -e .
```

## Running the Web Application

```bash
python -m nwntex.web.app --port 8080
```

Or using the entry point:

```bash
nwntex-web --port 8080
```

## Pages

### Dashboard
- Overview of pipeline status
- Quick action buttons for running pipeline stages
- Tool availability status

### Scan/Inventory
- Configure NWN paths (NWN Home, User Home)
- Run resource scanning
- View scan reports with resource counts

### Classify
- Configure taxonomy rules for asset classification
- Run classification on scanned resources
- Review and adjust classifications

### Process
- Queue assets for AI upscaling (FLUX.2)
- Monitor processing progress
- Configure target resolution and AI engine

### Gallery
- Visual diff comparison for QA review
- Build validation galleries
- Compare original vs processed textures

### Package
- Generate HAK packaging plans
- Build HAK shards for distribution
- Configure load order

### Settings
- Web application configuration
- Project configuration (paths, limits)

## Configuration

Web configuration is stored in `.codex/config/web.json`:

```json
{
  "schema": 1,
  "project": "nwn_texture_overhaul",
  "project_config": "config/project.json",
  "build_dir": "build",
  "work_dir": "work",
  "web_port": 8080,
  "web_host": "127.0.0.1"
}
```

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Dashboard page |
| `/api/status` | GET | Pipeline status |
| `/api/tools` | GET | Tool availability |
| `/scan/` | GET | Scan page |
| `/scan/run` | POST | Run scan |
| `/scan/report` | GET | Scan report |
| `/classify/` | GET | Classify page |
| `/classify/run` | POST | Run classification |
| `/process/` | GET | Process page |
| `/process/queue` | POST | Queue processing |
| `/process/run` | POST | Run processing |
| `/process/progress` | GET | Processing progress |
| `/gallery/` | GET | Gallery page |
| `/gallery/run` | POST | Build gallery |
| `/package/` | GET | Package page |
| `/package/plan` | POST | Generate pack plan |
| `/package/build` | POST | Build packages |
| `/settings/` | GET | Settings page |
| `/settings/config` | GET/POST | Web config |
| `/settings/project` | GET/POST | Project config |

## Architecture

The web application follows the manifest-first architecture described in the deep-research-report.md:

1. **Scan**: Build a deterministic resource index
2. **Classify**: Generate processing manifest with taxonomy rules
3. **Process**: Upscale textures through AI engines
4. **Package**: Create HAK shards for distribution

Each stage writes machine-readable artifacts that subsequent stages consume.

## Testing

```bash
pytest tests/test_web.py -v
```