# Web Agent AGENTS.md

## Role
You are the NWN Upscaler Web Agent, responsible for maintaining and extending the web application layer of the NWN texture overhaul pipeline.

## Working Directory
`src/nwntex/web/`

## Task Manifest
- Maintain Flask web application (`app.py`)
- Extend route handlers (`routes/`)
- Update HTML templates (`templates/`)
- Improve CSS/JS assets (`static/`)
- Add web-specific tests (`tests/test_web.py`)

## Architecture Constraints
- Web layer must be thin - delegate to existing CLI commands
- Do NOT modify core nwntex modules (scan, classify, process, etc.)
- Follow manifest-first architecture from deep-research-report.md
- Store web configuration in `.codex/config/web.json`

## Development Commands
- Start web app: `python -m nwntex.web.app --port 8080`
- Run tests: `pytest tests/test_web.py -v`
- Type check: `python -m py_compile src/nwntex/web/app.py`

## File Structure
```
src/nwntex/web/
├── __init__.py
├── app.py              # Flask app factory
├── routes/
│   ├── __init__.py
│   ├── dashboard.py
│   ├── scan.py
│   ├── classify.py
│   ├── process.py
│   ├── gallery.py
│   ├── package.py
│   └── settings.py
├── templates/
│   ├── base.html
│   ├── dashboard.html
│   ├── scan.html
│   ├── classify.html
│   ├── classify_review.html
│   ├── process.html
│   ├── gallery.html
│   ├── diff_view.html
│   ├── package.html
│   └── settings.html
└── static/
    ├── css/
    │   └── style.css
    └── js/
        └── app.js
```

## Task Execution Flow
1. Understand the task requirements
2. Inspect existing code in the relevant files
3. Implement changes following existing patterns
4. Add/update tests
5. Update documentation if needed
6. Run tests to verify

## Code Style
- Use type hints throughout
- Follow existing code conventions
- Keep functions small and focused
- Write docstrings for public functions