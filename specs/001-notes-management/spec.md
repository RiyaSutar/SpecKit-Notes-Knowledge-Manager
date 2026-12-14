# Feature Specification: Notes & Knowledge Manager

**Feature Branch**: Not created

**Created**: 2026-11-30

**Status**: Draft

**Input**: Personal note management with local persistence, search, categories, tags, and favourites.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create and View Notes (Priority: P1)

As a user, I want to save a note and view it later so that I can retain personal knowledge.

**Why this priority**: Creating and retrieving notes is the foundation for all other journeys.

**Independent Test**: Create a note, restart the application, and open it from the note list.

**Acceptance Scenarios**:

1. **Given** a usable local store, **When** a user saves a note with a title and content,
   **Then** the note appears in the list with its creation time and can be opened in full.
2. **Given** a saved note, **When** the user restarts the application, **Then** its title,
   content, category, tags, favourite status, and creation time remain unchanged.
3. **Given** a blank or whitespace-only title or content, **When** the user attempts to save,
   **Then** an actionable validation message appears and no note is saved.
4. **Given** the note interface, **When** the user navigates and activates its controls using a
   keyboard, **Then** the controls are operable and have meaningful accessible labels.
5. **Given** a note is created or viewed, **When** the action completes, **Then** the note data
   remains local and is not sent to an external service.

---

### User Story 2 - Edit and Delete Notes Safely (Priority: P1)

As a user, I want to update or delete a specific note without losing other saved information.

**Why this priority**: Users must be able to maintain notes while avoiding accidental loss.

**Independent Test**: Save two notes, edit one, and confirm or cancel its deletion while checking
that the other remains unchanged.

**Acceptance Scenarios**:

1. **Given** two saved notes, **When** the user changes one note's title, content, category, or
   tags and saves it, **Then** the requested changes persist and its unchanged fields and the
   other note remain unchanged.
2. **Given** a saved note, **When** the user requests deletion and cancels confirmation,
   **Then** the note remains available.
3. **Given** a saved note, **When** the user confirms its deletion, **Then** only that note is
   removed from the active collection and remains absent after restart; an older backup is not
   restored automatically.
4. **Given** invalid edits or a failed save, **When** the user attempts an update,
   **Then** an actionable error is shown and the previously saved note remains intact.
---

### User Story 3 - Search and Organize Notes (Priority: P2)

As a user, I want to categorize, tag, search, and filter notes so that I can find relevant
information quickly.

**Why this priority**: Organization and discovery make a growing collection usable.

**Independent Test**: Create notes with distinct titles, content, categories, and tags, then
find the expected subset using search and filters.

**Acceptance Scenarios**:

1. **Given** saved notes, **When** a user searches for text, **Then** the list contains notes
   whose titles or content include that text, regardless of letter case.
2. **Given** notes with categories and tags, **When** a user selects a category or tags,
   **Then** only notes matching the selected category and all selected tags are shown.
3. **Given** a search and filters, **When** the user applies them together, **Then** only notes
   satisfying every active condition appear; no matches produce a clear empty-results message.
4. **Given** a note, **When** the user assigns or changes its category or tags and saves,
   **Then** its new organization is available for viewing and filtering.

---

### User Story 4 - Manage Favourites (Priority: P2)

As a user, I want to mark and unmark favourites and view them separately so that important notes
are easy to revisit.

**Why this priority**: Favourites provide an additional quick-access view of existing notes.

**Independent Test**: Mark one of two notes as a favourite, open the favourites view, and
unmark it.

**Acceptance Scenarios**:

1. **Given** a non-favourite note, **When** the user marks it as a favourite, **Then** it appears
   in the favourites view and its status persists after restart.
2. **Given** a favourite note, **When** the user unmarks it, **Then** it no longer appears in
   the favourites view but remains in the full note list.
3. **Given** no favourite notes, **When** the user opens the favourites view, **Then** a clear
   empty-state message is shown.

---

### User Story 5 - Recover from Storage Problems (Priority: P1)

As a user, I want storage problems to be explained without overwriting my notes so that I can
take action without unexpected data loss.

**Why this priority**: Saved personal data must be protected even when storage is unavailable.

**Independent Test**: Open with a missing active file, with and without a backup and pending
marker; exercise recovery choices, subsequent saves, and interrupted restoration while verifying
that existing candidates remain intact.

**Acceptance Scenarios**:

1. **Given** no saved data file, no backup, and no pending operation, **When** the application
   opens, **Then** it reports that no saved data was found and allows a new collection to be
   started.
2. **Given** an unreadable or corrupted data file, **When** the application attempts to open it,
   **Then** it reports the problem and does not overwrite the file or present an empty collection
   as successfully loaded.
3. **Given** a write fails while the application is running, **When** the failure is detected,
   **Then** an actionable error is shown, no success is reported, and the last valid collection
   remains recoverable.
4. **Given** a validation or storage error, **When** the message is shown, **Then** it explains
   an appropriate next action without displaying note contents or secrets.
5. **Given** a detectable interruption during a write, **When** the application restarts,
   **Then** it reports that the operation's outcome may be uncertain, preserves the recovery
   candidates, and requires the user to choose how to proceed without silently restoring data.
6. **Given** a completed write whose confirmation was interrupted, **When** the application
   restarts without evidence of an incomplete operation, **Then** it displays the valid saved
   collection without claiming that the interrupted action succeeded.
7. **Given** a pending interrupted write for a previously existing collection and a missing
   active file, **When** the application restarts, **Then** it preserves all recovery copies,
   offers restoration from any valid candidate or deferral, and does not create an empty
   collection or overwrite recoverable data.
8. **Given** recovery offers an older backup that may contain deleted notes, **When** the user
   requests its restoration, **Then** the user is warned that deleted notes may return and newer
   changes may be replaced; restoration requires explicit confirmation.
9. **Given** restoration is interrupted before its recovery marker is cleared, **When** the
   application restarts, **Then** the original recovery copy and any preserved active candidate
   remain available for explicit recovery and no unconfirmed restoration is reported as successful.
10. **Given** the active file is missing, no operation is pending, and a valid backup exists,
    **When** the application opens, **Then** it offers explicit choices to restore the backup or
    start a new empty collection; the latter warns that recoverable notes will not be included.
11. **Given** either choice is confirmed, **When** the user saves notes and restarts, **Then**
    the selected collection persists and the original backup remains unchanged.
12. **Given** the active file is missing and backup discovery fails or finds only unreadable or
    invalid backups, **When** the application opens, **Then** it reports the problem, preserves
    the files, and blocks new collection creation until the problem is resolved.

### Edge Cases

- An empty collection shows a clear empty state and allows a first note to be created.
- A missing saved data file triggers backup discovery even without a pending marker. A new
  collection is saved only after user action and never while a pending operation indicates a
  previously existing active collection.
- Existing backups are not overwritten or deleted without separate explicit user consent;
  starting a new collection does not grant consent to alter them.
- Corrupted or unreadable saved data is preserved, and changes are blocked until the problem is
  resolved rather than overwriting it.
- Duplicate titles are allowed; editing or deleting a note affects only the selected note.
- Empty or whitespace-only title or content is rejected without changing saved data.
- Notes may have no category or tags; removing either does not remove the note.
- A search or filter with no matches shows an empty-results message.
- A cancelled deletion or failed operation leaves all previously saved notes intact.
- A confirmed deletion removes the note from the active collection, not necessarily older
  backups; restoring an older backup requires a warning and explicit confirmation.
- An interruption may occur after a write completes but before confirmation reaches the user;
  its outcome cannot always be identified on restart.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Users MUST be able to create a note with a nonblank title and content and
  optionally assign one category and multiple tags.
- **FR-002**: The system MUST record a creation timestamp for each note and preserve it on edits.
- **FR-003**: Users MUST be able to list all notes and view each note's complete details.
- **FR-004**: Users MUST be able to edit a selected note's title, content, category, and tags
  without altering unchanged fields or other notes.
- **FR-005**: The system MUST reject blank or whitespace-only titles and content and report
  validation errors without changing saved data.
- **FR-006**: Users MUST be able to delete a selected note only after explicit confirmation;
  cancelling MUST preserve it, and confirmation MUST remove it from the active collection while
  leaving other notes unchanged. Older backups MUST NOT be restored automatically.
- **FR-007**: Users MUST be able to search titles and content using case-insensitive substring
  matching.
- **FR-008**: Users MUST be able to filter by category and by one or more tags; combined search
  and filters MUST return only notes meeting every active condition.
- **FR-009**: Users MUST be able to mark and unmark notes as favourites and view favourites
  separately from the full list.
- **FR-010**: Notes and their attributes MUST persist locally across application restarts.
- **FR-011**: The system MUST report missing, unreadable, or corrupted saved data and MUST NOT
  silently overwrite unreadable or corrupted data or claim it was loaded successfully. When a
  pending write identifies a prior collection but the active file is missing, it MUST preserve
  all recovery copies and offer a choice of valid recovery candidate or deferral; it MUST NOT
  create an empty collection or overwrite recovery data. With no pending marker and a missing
  active file, it MUST discover backups and, when a valid backup exists, offer explicit choices
  to restore it or start a new empty collection with a warning that recoverable notes are excluded.
  Backup discovery failures or only invalid or unreadable backups MUST be reported and block
  new collection creation.
- **FR-012**: Failed or interrupted writes MUST preserve the last valid saved collection, if one
  exists, as a recovery candidate. Detected failures MUST produce an actionable error without a success
  message; detected interrupted operations MUST be reported on restart with an explicit recovery
  choice. A completed write interrupted before confirmation MUST NOT be reported as confirmed.
- **FR-013**: User-facing controls MUST have clear labels, be keyboard operable, and expose
  meaningful accessible labels. Errors MUST NOT disclose note contents or secrets.
- **FR-014**: Note data MUST remain local; cloud storage, external APIs, and Gemini integration
  are out of scope for this feature.
- **FR-015**: Automated tests MUST cover creation, retrieval, edits, deletion, search, filtering,
  favourites, validation, persistence, and storage failure cases.
- **FR-016**: Restoring a backup MUST require explicit confirmation after warning that deleted
  notes may return and newer changes may be replaced; recovery MUST preserve existing candidates
  through interruption and restart without consuming the selected recovery copy. Backups MUST
  NOT be overwritten or deleted without separate explicit user consent, including during
  subsequent saves after either recovery choice.

### Key Entities *(include if feature involves data)*

- **Note**: A uniquely selectable personal record with title, content, creation timestamp,
  optional category, zero or more tags, and favourite status.
- **Category**: An optional label used to group notes; each note has at most one category.
- **Tag**: A label used to classify notes; a note may have multiple tags.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In a usability check, at least 90% of 10 first-time participants create and
  reopen a note without assistance within 2 minutes each.
- **SC-002**: In a test collection of at least 20 notes, every defined search and filter
  acceptance scenario returns exactly the expected notes.
- **SC-003**: In tests of edits, cancelled and confirmed deletions, and restarts, 100% of
  unrelated notes and unchanged fields remain intact.
- **SC-004**: In tests of missing, unreadable, and corrupted data, failed writes, and
  interruption at each documented write stage, 100% of cases preserve the last valid data and
  show the appropriate error or recovery status when detection is possible.
- **SC-005**: In a usability check, at least 90% of 10 first-time participants can mark a note
  as a favourite and locate it in the favourites view without assistance within 1 minute.

## Assumptions

- The initial application manages one local personal collection; accounts, sharing, and
  synchronization are outside this feature.
- A note has at most one optional category and any number of tags. Category and tag selection
  uses exact label matching; all selected tags must match.
- Search uses case-insensitive substring matching on title and content; an empty search adds no
  restriction. Search, category, and tag filters may be combined.
- Duplicate titles are permitted. Confirmed deletion is permanent in the active collection;
  older backups may retain deleted notes. Backup restoration requires a warning and explicit
  confirmation; ordinary undo and secure erasure are out of scope.
- An absent data file is treated as a missing collection, not proof that earlier data never
  existed. Users are informed before they choose to save a new collection.
- In-app backup restoration is available during recovery from a missing active file or a
  pending operation, not as ordinary undo. Existing backup files remain until separately
  authorized removal; choosing a new collection is not such authorization.
- The project constitution governs technology, modularity, testing, and design decisions.
