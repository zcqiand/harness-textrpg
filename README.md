# harness-textrpg — Journey-to-the-West Chapter-Based Text Adventure

English | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [日本語](README.ja.md)

Case repo #7 of Book 3: a Journey-to-the-West chapter-based text adventure RPG (3 chapters: Before Two-Boundaries Mountain / Thrice Beating the White Bone Demon / Flame Mountain; the highlight is story-branch locks).
FastAPI engine + a four-state React frontend (session setup / exploration / ending map / unlock highlights) + a five-piece deployment kit (web+api dual containers, a first for the repo family).
The story is fully data-driven: 3 chapters / 12 locks / 4 endings all come from `data/chapters/*.json`, with zero story hard-coded in the code.

## Quick Start

Backend (Python 3.11+; pytest all green with no API key, no network, no Docker):

```bash
pip install -e ./backend
pytest -q                # 74 tests all green (incl. 12 anchors ×2 parameterized)

APP_PORT=8806 python -c "from text_rpg.webserver import main; main()"
# APP_PORT is required and fail-fast (missing it raises RuntimeError; no default-port fallback)
# Smoke test: curl http://127.0.0.1:8806/api/health → {"ok":true,"mode":"mock"} (mode follows LLM_MODE: mock/live)
# Note: `uvicorn text_rpg.webserver:app` (the CLI form) does not consume APP_PORT and binds uvicorn's default 8000 —
# APP_PORT is only read inside webserver.main(); always start the server and smoke-test via the main() entry above.
```

Frontend (Node ≥20; npm dependencies always go through npmmirror — the repo's `frontend/.npmrc` pins `registry=https://registry.npmmirror.com`):

```bash
cd frontend
npm ci
npm run build            # tsc strict + vite build
npm run test             # vitest, 15 tests all green
```

Pinned dependencies: on the Python side see `version-lock.json` and `backend/pyproject.toml` (same commit in both); on the frontend side `frontend/package-lock.json` is authoritative.

## Highlight: Story-Branch Locks

The core of this repo is not the story text but the testability of the lock mechanism. Each branch choice can carry a lock (the `lock` field in `data/chapters/*.json`); lock conditions support three kinds (flag / attr threshold / item, AND-ed across the whole list); when a condition is not met the backend returns structured `missing` details (type/key/have/need) plus human-readable `denial` text, and each lock is evaluated exactly once in the backend. Four layers of guarantees surround it:

1. **Lock registry** (`backend/src/text_rpg/locks.py`) — the union of the locks across chapter packs; the server-wide single lock dictionary;
2. **Startup self-audit** — before serving, three things are checked: dangling `choice.lock` references, empty `denial` texts, and missing test anchors; any one of them becoming an error refuses startup (`webserver.py::_audit_gate`), so bad data can never boot a server;
3. **ANCHORS assertion framework** (`backend/src/text_rpg/lock_anchors.py`) — every registered lock registers one positive and one negative pytest case id in the anchor table; `tests/test_lock_assertions.py` asserts pass and block per lock via 12 anchors ×2 parameterization; incomplete anchor coverage keeps the tests red;
4. **Data-driven proof** (`tests/test_data_driven.py`) — copy `data/` into a temporary directory and change exactly one spot in one chapter-pack JSON (swap `lock_ch03_fan_gate`'s requires to a nonexistent key); the same lock's ruling on the same state flips from pass to block, with `missing` naming the changed key directly — proving that lock behavior is entirely data-driven and that neither the tests nor the engine hard-code any lock logic.

The functional spec (acceptance criteria name real tests item by item) is in `docs/功能规格.md`.

## Companion Books and Chapter Mapping

> When this case repo later binds to other books, add a book subsection under this section.

### Book 1: *Harness Engineering: Getting Started with Codex AI Game Development*

- Book positioning: xr-know-022; code blocks in chapters 12, 14 and 17 carry `source=` anchors into this repo
- Companion version: `v3.0.0-20261121` (registry-frozen tag; the code at that tag is authoritative)

| Chapter | Chapter Title | Corresponding Source Files |
| :--- | :--- | :--- |
| 12 | Text-Adventure RPG | `backend/src/text_rpg/routes.py` + `backend/src/text_rpg/engine.py` + `backend/src/text_rpg/chapters.py` + `frontend/src/views/SetupView.tsx` + `frontend/src/views/JourneyView.tsx` + `frontend/src/views/EndingView.tsx` |
| 14 | NPCs with Memory | `backend/src/text_rpg/routes.py` + `backend/src/text_rpg/contracts.py` + `backend/src/text_rpg/locks.py` + `backend/src/text_rpg/lock_anchors.py` + `backend/src/text_rpg/persistence.py` |
| 17 | Capstone Project | `backend/src/text_rpg/routes.py` + `backend/src/text_rpg/engine.py` + `backend/src/text_rpg/chapters.py` + `frontend/src/views/EndingView.tsx` |
