# Research and Design Decisions: Notes & Knowledge Manager

## Local Storage and Recovery

**Decision**: Store a versioned JSON collection in `data/`, with uniquely named retained
previous-generation backups and a synced pending-operation marker. Validate and preserve the previous collection
before staging and replacing the active file. On restart, a pending marker blocks writes until
the user reviews valid candidates and explicitly chooses a recovery action. Never automatically
overwrite corrupt data or restore a backup. Restoring a backup requires warning that deleted
notes may return and newer changes may be replaced; preserve both candidates through recovery.
If a pending operation refers to an existing collection whose active file is missing, offer
candidate restoration or deferral, not an empty collection. Copy the chosen recovery data to a
separately validated staging file for replacement; never consume the original recovery copy.
If the active file is missing without a marker, discover backups and offer a warned choice
between restoring a valid backup and starting a new empty collection. Save each new backup to
a distinct exclusively created path; no backup is automatically overwritten or deleted.
See [note-management.md](contracts/note-management.md) for the full protocol and messages.

**Rationale**: Same-directory staging avoids exposing a partially written target, and a
previous-generation backup supports recovery when interruption occurs around replacement.
Retaining every backup can increase disk usage; report insufficient space and leave saved data
intact. Backup removal requires separate user consent and is not part of these recovery choices.
Flush the buffered file before calling `os.fsync`, then close it before `os.replace`. Python's
documented atomic-rename guarantee is a POSIX requirement, not an explicit Windows crash-atomicity
guarantee; file synchronization and replacement depend on the filesystem and operating system.
Test process interruption on the target Windows filesystem; do not claim protection against
power loss or hardware failure. Directory synchronization has no documented Windows-portable
Python procedure in the sources reviewed.
Only one active session/writer is supported; detect external changes before saving and reject
conflicts rather than silently overwrite them.
If the process stops after clearing the marker but before the success message, restart cannot
distinguish that case from a confirmed operation; load valid data without claiming confirmation.

**Alternatives considered**: Writing directly to the target risks truncation; a database adds a
dependency and contradicts the initial JSON constraint. Silent recovery or defaulting malformed
data to an empty list risks data loss.

**Sources**: [Python `os.replace`](https://docs.python.org/3/library/os.html#os.replace),
[Python `os.fsync`](https://docs.python.org/3/library/os.html#os.fsync), and
[Python temporary files](https://docs.python.org/3/library/tempfile.html#tempfile.NamedTemporaryFile).

## Model and Validation

**Decision**: Use Pydantic for the note and collection schema, with stable IDs, UTC creation
times, strict validation, and rejection of unknown saved fields and schema versions.

**Rationale**: Structured validation at both the storage and service boundaries catches invalid
inputs and malformed persisted data before any write. Rejecting unsupported data prevents a
rewrite from discarding unrecognized fields.

**Alternatives considered**: Hand-written dictionary checks would duplicate schema logic;
silently ignoring unknown data would risk losing it during an update.

**Sources**: [Pydantic JSON validation](https://pydantic.dev/docs/validation/latest/concepts/json/)
and [strict mode](https://pydantic.dev/docs/validation/latest/concepts/strict_mode/).

## UI and Service Boundaries

**Decision**: Use Streamlit for a labeled, keyboard-operable local UI; keep note rules and file
operations in separate UI-independent modules. Use an explicit confirmation step for deletion.
Show safe and actionable errors rather than raw exceptions or note content. Bind the server to
localhost and disable Streamlit usage statistics by default to support the local privacy boundary.

**Rationale**: Separating concerns keeps business rules testable without running the UI and
prevents reruns from bypassing delete confirmation. Forms batch inputs, while widget state is
per browser session; multiple tabs are separate sessions, not a concurrency guarantee. Use
meaningful labels and stable widget keys; verify keyboard use manually.

**Alternatives considered**: A monolithic UI mixes persistence with interactions; an additional
web framework adds complexity without serving the specified local use case.

**Sources**: [Streamlit widget behavior](https://docs.streamlit.io/develop/concepts/architecture/widget-behavior),
[forms](https://docs.streamlit.io/develop/api-reference/execution-flow/st.form), and
[session state](https://docs.streamlit.io/develop/concepts/architecture/session-state).

## Test and Delivery Strategy

**Decision**: Write failing pytest cases before each feature slice, then implement and run the
relevant tests. Cover isolated model/service behavior, temporary-directory storage and injected
failures, and Streamlit interactions; manually verify keyboard use and the specified first-time
participant outcomes.

**Rationale**: Automated behavioral checks protect existing notes, while accessibility and
usability require checks beyond unit tests.

**Alternatives considered**: Relying only on UI tests obscures business rules and failure
injection; using only unit tests cannot demonstrate the end-to-end user journeys.

**Source**: [Streamlit app testing](https://docs.streamlit.io/develop/api-reference/app-testing).
Headless interaction tests do not establish browser accessibility.

## Scope and Dependencies

**Decision**: Target Python 3.14 with Streamlit, Pydantic, and pytest; use the standard library
for storage and IDs. Keep all note data local; defer Gemini, accounts, cloud, and synchronization.

**Rationale**: These are constitution and specification constraints, and no integration is
needed for the core workflows. Confirm dependency releases support Python 3.14 and the chosen
Streamlit testing and widget APIs when implementation begins.

**Alternatives considered**: External services and additional frameworks increase privacy,
operational, and maintenance costs and are outside the approved scope.
