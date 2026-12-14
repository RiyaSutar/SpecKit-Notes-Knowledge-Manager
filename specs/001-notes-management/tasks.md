---
description: "Implementation tasks for Notes & Knowledge Manager"
---

# Tasks: Notes & Knowledge Manager

**Input**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md),
[data-model.md](data-model.md), [contracts/](contracts/note-management.md), and
[quickstart.md](quickstart.md)

**Tests**: Required by the specification and constitution. Write each slice's tests first,
observe the relevant new tests fail, implement the behavior, and run them again.

**Organization**: Tasks are grouped by user story and ordered by priority. Paths are relative
to the repository root.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: May run in parallel with other marked tasks in the same explicitly identified batch,
  provided they modify different files and their prerequisites are complete.
- **[Story]**: Maps a story-phase task to its user story in the specification.
- Each task names the file or files it creates, changes, or verifies.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Establish a minimal Python 3.14 project without adding unrelated dependencies.

- [X] T001 Create `requirements.txt` with Python 3.14-compatible Streamlit, Pydantic, and pytest versions; verify the selected Streamlit release supports the planned testing APIs.
- [X] T002 Create the `notes_manager/__init__.py` package marker and `tests/` directory, and confirm `.gitignore` excludes `data/`, virtual environments, and private configuration.
- [X] T003 Create a Python 3.14 virtual environment and install `requirements.txt`; record any compatibility blocker rather than changing the required Python version.

Setup verification: Python 3.14.10; Streamlit 1.67.0 exposes `streamlit.testing.v1.AppTest`;
Pydantic 2.14.4 and pytest 9.2.0 installed; `pip check` passed.

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Establish tested validation and safe local storage before any note-changing UI.

### Tests First

- [X] T004 [P] Write model tests in `tests/test_models.py` for note and collection field constraints, immutable identity and time, invalid types, unknown fields, unsupported versions, and duplicate IDs.
- [X] T005 [P] Write storage tests in `tests/test_storage.py` for valid round trips, missing active files with no backup, with a backup and no marker, and with a pending marker; verify corrupt/unreadable files or markers, backup discovery failures, external-change conflicts, distinct backups, failed writes, and interrupted writes and restart without performing recovery.
- [X] T006 Run the new tests in `tests/test_models.py` and `tests/test_storage.py` and record their expected pre-implementation failures.

Pre-implementation run: collection failed as expected because `notes_manager.models` does not
yet exist. Additional storage read and write failure cases were added before implementation.

### Implementation

- [X] T007 Implement Pydantic models in `notes_manager/models.py` for [data-model.md](data-model.md): `Collection.schema_version`, `Collection.notes`, `Note.id`, `Note.title`, `Note.content`, `Note.created_at`, `Note.category`, `Note.tags`, and `Note.is_favourite`; enforce collection-wide validation and safe field-level errors.
- [X] T008 Implement local JSON load and save in `notes_manager/storage.py` per `specs/001-notes-management/contracts/note-management.md`: discover backups with or without a marker, distinguish missing/valid/invalid data, create distinct backups without overwriting existing ones, sync a pending-operation marker, stage and replace the active file, and detect interruptions and conflicts.
- [X] T009 Run `tests/test_models.py` and `tests/test_storage.py`, verify they pass, and record the foundation checkpoint before story work begins.

Foundation checkpoint: 37 tests passed on Python 3.14.10, including process termination and
restart at backup, marker, staging, replacement, and marker-clear stages.

**Checkpoint**: Validation and safe local storage are available without running Streamlit.

## Phase 3: User Story 1 - Create and View Notes (Priority: P1)

**Goal**: Create validated notes and view their details after restarting.

**Independent Test**: Create a note, restart, and reopen it with all attributes intact.

### Tests First

- [X] T010 [P] [US1] Write creation with a new category and tags, retrieval, duplicate-title, validation, and reload tests in `tests/test_service.py`.
- [X] T011 [P] [US1] Write Streamlit create/list/detail tests in `tests/test_app.py`, including new category and tag labels, validation feedback, a no-backup missing-data notice and empty state, and blocked writes when an unresolved backup is detected.
- [X] T012 [US1] Run the new US1 cases in `tests/test_service.py` and `tests/test_app.py` and record expected failures before implementation.

US1 pre-implementation run: service collection failed because `notes_manager.service` did not
exist; all three UI cases failed because `app.py` did not exist.

### Implementation

- [X] T013 [US1] Implement create with new category and tag labels and list/detail operations in `notes_manager/service.py`, generating identity and creation time and persisting before reporting success.
- [X] T014 [US1] Implement labeled create/list/detail interactions in `app.py`, including category and tag entry, no-backup missing-data notice, blocked writes with an unresolved backup, safe validation and storage-error feedback, creation time, and note details.
- [X] T015 [US1] Run the relevant tests in `tests/test_service.py`, `tests/test_app.py`, `tests/test_models.py`, and `tests/test_storage.py`; verify restart and check changed controls and errors for keyboard use, accessible labels, and usability per `specs/001-notes-management/quickstart.md`, recording results before US2.

US1 checkpoint: 44 automated tests passed. In a browser using disposable data, keyboard-only
navigation reached every create field, the save button, and the note selector; accessible labels
were present, blank-input feedback was announced as an alert, and a created note reopened after
reload with its content, category, tags, and timestamp. Participant studies remain for T042.

**Checkpoint**: US1 is usable independently; data remains local and survives restart.

## Phase 4: User Story 2 - Edit and Delete Notes Safely (Priority: P1)

**Goal**: Edit or explicitly delete one selected note without changing unrelated data.

**Independent Test**: Create two notes, edit one, cancel and confirm its deletion, and verify
the other note remains intact across restart.

### Tests First

- [X] T016 [P] [US2] Add tests in `tests/test_service.py` for editing and removing category and tag labels, partial edits, immutable and untouched fields, duplicate titles, unknown IDs, invalid edits, and selected-note deletion without automatic backup restoration.
- [X] T017 [P] [US2] Add UI tests in `tests/test_app.py` for category/tag editing, delete cancellation and confirmation, reruns, and failed saves without success messages.
- [X] T018 [US2] Run the new US2 cases in `tests/test_service.py` and `tests/test_app.py` and record expected failures before implementation.

US2 pre-implementation run: all five selected cases failed because edit/delete operations and
controls did not yet exist.

### Implementation

- [X] T019 [US2] Implement validated ID-based edits, including category/tag replacement and removal, and deletion in `notes_manager/service.py`, preserving unspecified fields and unrelated notes.
- [X] T020 [US2] Add category/tag edit controls and a rerun-safe explicit delete confirmation/cancellation flow in `app.py`; display actionable errors without private data.
- [X] T021 [US2] Run US2 and regression tests in `tests/test_service.py`, `tests/test_app.py`, and `tests/test_storage.py`; verify all US2 scenarios including deletion without automatic restoration, and check changed controls and errors for keyboard use, accessible labels, and usability per `specs/001-notes-management/quickstart.md`, recording results before US5.

US2 checkpoint: 50 automated tests passed, including switching selection during delete
confirmation. In a browser with disposable notes, keyboard navigation reached edit, save,
delete, cancel, and confirm controls; their accessible labels were present, validation was an
alert, and editing, cancellation, and confirmed deletion behaved as expected.

**Checkpoint**: US2 works with US1 data and preserves unrelated notes.

## Phase 5: User Story 5 - Recover from Storage Problems (Priority: P1)

**Goal**: Inform users about storage problems and preserve recoverable data without silent reset.

**Independent Test**: With a missing active file and no marker, test absence and presence of
backups; separately restore and start a warned new collection, then save and restart after
each choice. Verify the original backup and interrupted-restoration candidates remain intact.

### Tests First

- [X] T022 [P] [US5] Add recovery tests in `tests/test_storage.py` and `tests/test_service.py` for missing active files with and without backups and markers; exercise restore and warned new-collection choices separately, then perform multiple saves and restart and assert the original backup is byte-for-byte unchanged. Cover deferral, blocked invalid active files, invalid or mismatched staging, and interruption at every restoration stage with marker-named candidate preservation.
- [X] T023 [P] [US5] Add UI tests in `tests/test_app.py` for no-marker missing-active restore/new choices, warning and confirmation, no writes before a choice, and saved results after each choice; also cover interrupted first save, pending restore-or-defer, invalid backups, restoration warnings, and no false success after interruption.
- [X] T024 [US5] Run all new recovery-specific cases from T022 and T023 in `tests/test_storage.py`, `tests/test_service.py`, and `tests/test_app.py` and record expected failures before implementing US5 recovery interactions; retain foundation save-failure tests as regressions.

US5 pre-implementation run across storage, service, and UI: 21 recovery cases failed as
expected; two existing invalid-data guards passed.

### Implementation

- [X] T025 [US5] Implement confirmed restore or new collection without a marker, plus pending-operation defer, keep-active, and restoration in `notes_manager/storage.py` and `notes_manager/service.py` per `specs/001-notes-management/contracts/note-management.md`; preserve originals during recovery and all subsequent saves.
- [X] T026 [US5] Integrate missing-active restore/new choices and warning, pending-operation review, restoration confirmation, and invalid-data guidance in `app.py`; never silently restore or start an empty collection over recovery data.
- [X] T027 [US5] Run `tests/test_storage.py`, `tests/test_service.py`, and `tests/test_app.py`; verify both no-marker choices, later saves and restart, pending recovery and interruptions using disposable data, then check changed controls and errors for keyboard use, accessible labels, and usability per `specs/001-notes-management/quickstart.md`, recording results before US3.

US5 checkpoint: 72 automated tests passed, including actual process termination at five
restoration stages and later saves after both choices. With disposable browser fixtures,
keyboard users could select, cancel, confirm restoration or a warned new collection, and defer
pending recovery; labels and alerts were present. Original fixture backups matched their hashes.

**Checkpoint**: US5 prevents silent data loss; filesystem and power-loss limits remain as
documented in [research.md](research.md).

## Phase 6: User Story 3 - Search and Organize Notes (Priority: P2)

**Goal**: Assign categories and tags and find notes by text and combined filters.

**Independent Test**: Search and filter a collection with distinct titles, content, categories,
and tags, and compare the results with the expected subset.

### Tests First

- [X] T028 [P] [US3] Add search and filtering tests in `tests/test_service.py` using at least 20 notes, covering case-insensitive title/content matching, exact categories, all selected tags, combined filters, and no matches.
- [X] T029 [P] [US3] Add UI tests in `tests/test_app.py` for filtering by previously created or edited categories and tags, combined filters, and empty results.
- [X] T030 [US3] Run the new US3 cases in `tests/test_service.py` and `tests/test_app.py` and record expected failures before implementation.

US3 pre-implementation run: all three selected cases failed because search and filter
operations and controls did not yet exist.

### Implementation

- [X] T031 [US3] Implement search, derived category/tag choices, and combined exact-label filters in `notes_manager/service.py`.
- [X] T032 [US3] Add labeled category/tag filter and text search controls with clear no-results feedback in `app.py`, reusing categories and tags from existing notes.
- [X] T033 [US3] Run the relevant cases in `tests/test_service.py` and `tests/test_app.py` plus regressions; verify the 20-note results and check changed controls and errors for keyboard use, accessible labels, and usability per `specs/001-notes-management/quickstart.md`, recording results before US4.

US3 checkpoint: 75 automated tests passed, including 20-note filter combinations and restored
edit fields after a no-results filter. In the browser, search, category, and tag controls had
accessible labels and were keyboard-operable; a no-match search showed clear feedback.

**Checkpoint**: US3 is testable against existing notes without favourites.

## Phase 7: User Story 4 - Manage Favourites (Priority: P2)

**Goal**: Mark, unmark, and separately view favourites with persistent state.

**Independent Test**: Favourite one of two notes, restart, view favourites, and unmark it.

### Tests First

- [X] T034 [P] [US4] Add `tests/test_service.py` cases for favourite/unfavourite persistence, unchanged fields and other notes, and unknown IDs.
- [X] T035 [P] [US4] Add `tests/test_app.py` cases for marking, unmarking, the separate favourites view, and its empty state.
- [X] T036 [US4] Run the new US4 cases in `tests/test_service.py` and `tests/test_app.py` and record expected failures before implementation.

US4 pre-implementation run: both selected cases failed because favourite operations and
controls did not yet exist.

### Implementation

- [X] T037 [US4] Implement ID-based favourite updates and listing in `notes_manager/service.py`, preserving all other note fields.
- [X] T038 [US4] Add labeled favourite/unfavourite controls and a separate favourites view in `app.py`.
- [X] T039 [US4] Run relevant tests in `tests/test_service.py`, `tests/test_app.py`, and `tests/test_storage.py`; verify favourite state after restart and check changed controls and errors for keyboard use, accessible labels, and usability per `specs/001-notes-management/quickstart.md`, recording results before polish.

US4 checkpoint: 77 automated tests passed. Browser checks used the keyboard to mark a note,
open the labelled favourites view, reload, unmark it, and verify the empty state.

**Checkpoint**: All user stories are independently verifiable against the local collection.

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Verify the complete application against the constitution and measurable outcomes.

- [X] T040 Run the full pytest suite from `tests/` on Python 3.14 and record results, including local persistence and all user-story regressions.
- [X] T041 Execute the complete end-to-end and disposable-data recovery checks in `specs/001-notes-management/quickstart.md`, including a final cross-story accessibility regression; document actual outcomes and any blockers.
- [X] T042 Conduct the SC-001 and SC-005 checks from `specs/001-notes-management/spec.md` with 10 first-time participants each, recording counts and times; if unavailable, record them as unverified rather than passed.
- [X] T043 Update `README.md` with setup, local-data location, retained-backup disk usage and recovery guidance, single-writer limitation, privacy boundaries, and links to the design decisions in `specs/001-notes-management/research.md`.

Final validation: 81 pytest cases passed on Python 3.14.10; `pip check` passed. Disposable
browser checks covered creation, restart, editing, combined filters, favourites, cancelled and
confirmed deletion, and the per-story keyboard/label checks. Storage failure, missing data,
recovery choices, and process interruption/restart were verified by isolated automated tests
and recovery browser fixtures. During final review, regression tests exposed and fixed an
unsafe new-collection choice when an interrupted first save had only invalid backups; a valid
staged recovery copy remains available. SC-001 and SC-005 remain **unverified**: no
first-time participants were available, so no participant counts or completion times were
measured.

## Dependencies & Execution Order

### Phase Dependencies

1. Setup (T001-T003) precedes foundation (T004-T009).
2. US1 (T010-T015) depends on the foundation; it provides the note creation/view baseline.
3. US2 (T016-T021) depends on US1 and the foundation.
4. US5 (T022-T027) depends on the foundation and US1; it follows US2 here to honor incremental
   verification and exercise update/delete errors as well as creation errors.
5. US3 (T028-T033) depends on US1 and US2 for creation and editing of category/tag values.
6. US4 (T034-T039) depends on US1; it follows US3 here to avoid concurrent changes to the same
   service and UI files and to verify one feature at a time.
7. Polish (T040-T043) follows all story checkpoints.

### Within Each User Story

- Complete the story's test batch and observe failures before implementing its behavior.
- Implement service behavior before connecting its UI, then run tests and record verification.
- At each checkpoint, verify and record keyboard operation, accessible labels, and usability of
  changed controls and errors before beginning the next story.
- Tests use isolated temporary storage; never use or corrupt real personal notes.

### Parallel Opportunities

- Foundation: T004 and T005 write different test files.
- US1: T010 and T011 write different test files.
- US2: T016 and T017 write different test files.
- US5: T022 and T023 write different test files.
- US3: T028 and T029 write different test files.
- US4: T034 and T035 write different test files.
- Do not run story implementations concurrently: they share files and the constitution requires
  verification of one feature before proceeding.

## Parallel Examples by User Story

- **US1**: Prepare service tests T010 alongside UI tests T011, then run T012.
- **US2**: Prepare service tests T016 alongside UI tests T017, then run T018.
- **US5**: Prepare storage and service tests T022 alongside UI tests T023, then run T024.
- **US3**: Prepare service tests T028 alongside UI tests T029, then run T030.
- **US4**: Prepare service tests T034 alongside UI tests T035, then run T036.

## Implementation Strategy

### MVP First

1. Complete setup and the safe storage foundation.
2. Complete US1 and verify create, view, validation, and restart independently.
3. Before releasing an MVP, complete the P1 US5 error-handling checkpoint so missing or damaged
   saved data is not silently reset; US2 is the other P1 maintenance increment.

### Incremental Delivery

1. Deliver US1, then US2, then US5; verify each checkpoint.
2. Deliver US3 and US4 separately, verifying each before proceeding.
3. Run cross-cutting checks and record any unmet usability validation rather than assuming success.

## Notes

- Gemini, cloud storage, and external APIs remain out of scope.
- No application code is created by this task-generation phase.
