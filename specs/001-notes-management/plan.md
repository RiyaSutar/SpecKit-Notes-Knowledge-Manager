# Implementation Plan: Notes & Knowledge Manager

**Branch**: `master` (existing; no feature branch created) | **Date**: 2026-11-30 |
**Spec**: [spec.md](spec.md)

**Input**: Feature specification from [spec.md](spec.md)

## Summary

Build a single-user local note manager with Streamlit, a small service layer, Pydantic note
validation, and local JSON storage. Implement create/view, safe edit/delete, search and
organization, favourites, and explicit storage-error handling in independently tested slices.
Keep Gemini and all external services out of scope.

## Technical Context

**Language/Version**: Python 3.14.

**Primary Dependencies**: Streamlit and Pydantic; use Python standard-library facilities for
files, JSON, timestamps, identifiers, and temporary files.

**Storage**: One versioned local JSON collection under ignored `data/`, with uniquely named
retained JSON backups, an interruption marker, and same-directory staged replacement.
The [storage contract](contracts/note-management.md) defines backup discovery, explicit
missing-active choices, and restoration without consuming recovery candidates.

**Testing**: pytest for unit, storage integration, and Streamlit interaction tests; manual
keyboard/accessibility and first-time-user validation.

**Target Platform**: Local Windows development and a browser; use portable Python APIs where
possible. Local filesystems supporting same-directory replacement are assumed.

**Project Type**: Local single-user Streamlit application.

**Performance Goals**: Meet the specification's timed first-use checks and exact search/filter
results over at least 20 notes. No throughput or collection-size targets are specified.

**Constraints**: Local data only; no external APIs or cloud storage. Never overwrite malformed
data, report errors without exposing private data, and require explicit delete confirmation.
One active application session/writer is supported; simultaneous editing is outside this scope.

**Scale/Scope**: One personal collection; create, view, edit, delete, search, categories, tags,
and favourites. No accounts, sharing, synchronization, or Gemini integration.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Design and verification | Before research | After design |
|-----------|-------------------------|-----------------|--------------|
| Simplicity First | One app, four small responsibility layers, standard-library storage; no speculative framework. | Pass | Pass |
| User-Friendly Interface | Labeled keyboard-operable controls, confirmation and actionable safe errors; check changed controls at each story checkpoint. | Pass | Pass |
| Data Integrity | Validate before writes; retain distinct backups, use a marker and staged writes, discover backups even without a marker, and test recovery. | Pass | Pass |
| Modular Architecture | UI, service, model, and storage modules are separately testable. | Pass | Pass |
| Test-Driven Quality | Write failing pytest cases before each slice, then pass relevant suites and persistence failure tests. | Pass | Pass |
| Security and Privacy | Local ignored data; no credentials, external calls, or note content in errors/logs. | Pass | Pass |
| Incremental Development | Deliver and verify each feature slice before proceeding; record design decisions in research. | Pass | Pass |
| Technology constraints | Python 3.14, Streamlit, local JSON, Pydantic validation, pytest; no Gemini or cloud. | Pass | Pass |

No exceptions or governance violations are proposed.

Each story checkpoint MUST record a keyboard, accessible-label, and basic usability check for
its changed controls and error messages before the next story starts. The restoration scenario
belongs to US5, so US2's checkpoint does not depend on later recovery functionality.

## Project Structure

### Documentation (this feature)

```text
specs/001-notes-management/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── note-management.md
└── tasks.md             # Later /speckit-tasks output; not created by this command
```

### Source Code (repository root)

```text
app.py                    # Streamlit entry point and UI
notes_manager/
├── models.py             # Note and collection validation
├── service.py            # Operations and search/filter rules
└── storage.py            # JSON reads, staged writes, backup, errors
tests/
├── test_models.py
├── test_service.py
├── test_storage.py
└── test_app.py
data/                     # Ignored local notes and backup
requirements.txt
```

**Structure Decision**: Use one small Python project with clear module boundaries; the files
above are proposed implementation artifacts, not files created by the planning phase.

## Complexity Tracking

No constitution exceptions require tracking.
