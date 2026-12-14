# Note Management Contracts

These are UI and internal boundary contracts, not network APIs. All operations apply to the
single local collection and identify notes by immutable ID, not title.

## User Interface

| Interaction | Input | Success | Rejection or cancellation |
|-------------|-------|---------|---------------------------|
| Create | Title, content, optional category and tags | Note is persisted and displayed with creation time. | Blank required fields show an actionable error; nothing is saved. |
| View | Select a note from all notes or favourites | Complete details are displayed. | Empty collection or no matches has a clear message. |
| Edit | Select a note, modify editable fields, save | Changed fields persist; all others are retained. | Validation or storage failure is reported; saved state remains recoverable. |
| Delete | Select a note, request deletion, explicitly confirm | Selected note alone is removed from the active collection. | Cancel makes no changes; failure is reported. An older backup may retain the note. |
| Search/filter | Text, optional category, optional tags | Case-insensitive title/content substring and exact category/all-tag filters combine with AND. | No matches displays an empty-results message. |
| Favourite | Select a note and mark or unmark it | State persists; the separate favourites view reflects it. | Failure is reported without a false success. |

All controls have meaningful accessible labels and are keyboard operable. Error messages name
the operation and an appropriate next action, without showing note content, secrets, or raw
exception details.

## Service and Storage Boundaries

- The service accepts validated user inputs and IDs, applies selection and update rules, and
  delegates persistence. Unknown IDs and invalid inputs produce explicit errors.
- Storage reads distinguish missing data, valid data, and invalid/unreadable data. Missing data
  is reported; discover app-managed backups and recovery copies in `data/backups/` even when
  no pending marker exists. Only an explicit user action can start a collection.
  Invalid/unreadable data blocks changes and is never replaced automatically.
- Before changing an existing collection, validate it and the proposed collection. Preserve the
  last valid collection in a uniquely named, exclusively created backup under `data/backups/`.
  Flush, sync, close, and validate the backup before changing the active collection; if backup
  preparation fails, do not change the active collection. Never overwrite or delete an existing
  backup without separate explicit user consent. Later saves after either recovery choice use
  new backup paths and leave the original backup unchanged, including across restart.
- Before replacing the active collection, stage and sync an interruption marker identifying
  the pending operation without note content, then replace the marker file. Stage complete
  validated JSON in the same directory, flush and sync it, close it, and replace the active file.
  Clear the marker only after replacement succeeds; report success only after completion. The
  marker distinguishes whether a prior active file existed; it must not claim there was no
  earlier collection merely because the active file was missing while backups existed.
- On a detected failure, retain valid candidates and the marker where needed; report
  "Could not save your notes. Your previous saved data is preserved; review recovery before
  retrying." If there was no prior active file, do not claim that earlier backups do not exist.
  If preservation cannot be confirmed, say so and direct the user to retain the files rather
  than claim success.
  Never include note contents or raw exceptions.
- On restart with a pending marker, do not mutate candidates or silently select a backup. Report
  "A previous save was interrupted. Its outcome is uncertain; review the saved data and backup
  before continuing." Validate the active file, backup, and any recovery copy named in the
  marker; identify usable candidates and block normal writes until the user resolves the pending
  operation.
- An unreadable or malformed marker is itself an unresolved recovery state: preserve all files,
  block writes, and instruct the user to copy the files and seek manual recovery.
- If an interrupted first save has no prior active file and no backups, the user may explicitly
  abandon the pending save and start a new collection. Preserve any staged candidate until that
  choice; never infer that an invalid or unreadable active file is absent. If it produced a valid
  active file, the user may explicitly keep it. If backups exist, preserve them and require
  explicit recovery or a renewed, warned new-collection choice before any normal writes.
- If a pending marker identifies a previously existing collection but the active file is
  missing, preserve all files and block normal writes. Show: "The saved notes file is missing
  after an interrupted save. Choose a valid recovery copy to restore, or defer recovery."
  Offer each valid backup or recovery copy for explicit restoration, plus a defer option that
  changes nothing. If none are valid, explain that manual recovery is needed and preserve all
  files; do not offer a new empty collection.
- If the active file is missing and no marker is present, discover and validate backups before
  offering a new collection. If no backups exist, report the missing data and allow the user
  to start a new collection. If at least one valid backup exists, offer two explicit choices:
  restore a selected valid backup, or start a new empty collection. Before confirming the
  latter, warn: "Recoverable notes in the existing backup will not be included in the new
  collection. The backup will be preserved." Neither choice authorizes backup deletion or
  replacement; unresolved choice blocks normal writes. Only after explicit confirmation may
  the application create a validated empty active collection using the safe write protocol.
  Cancelling leaves all files unchanged.
- If backup discovery fails, or backups exist but none can be validated, report the problem,
  preserve all files, and block creation rather than claiming there are no saved notes. An
  absent `data/backups/` directory counts as no backups only when its absence is confirmed.
- If the active candidate is valid, the user may explicitly keep it or restore a valid backup
  or recovery copy. A user may also defer any pending recovery without changing files. Before
  restoration, warn that deleted notes may reappear and newer changes may be replaced; require
  explicit confirmation. The same restoration warning and confirmation apply to a missing
  active file with a valid backup and no marker. In-app restoration is limited to these
  recovery states; ordinary undo is out of scope.
- For a confirmed restoration, never rename, overwrite, or delete the selected original recovery
  copy. If the active file exists and is valid, preserve it in a separate validated, flushed,
  synced recovery copy without replacing any existing candidate. If the active file is genuinely
  missing, preserve the available candidates instead; invalid or unreadable active files remain
  blocked as described below.
- Copy the selected candidate to a distinct same-directory staging file; flush, sync, and close
  it, then validate the staged JSON and verify it matches the selected candidate. Persist a
  synced restoration marker naming the original candidate and any preserved active copy before
  changing the active file. Recheck that the active file has not changed, then replace it using
  only the staging file. Keep the original recovery copy and preserved active copy after
  completion; clear the marker only after replacement succeeds.
- If restoration fails, do not report success. If it is interrupted before the marker is
  cleared, retain the original recovery copy, any preserved active copy, and other candidates;
  on restart use the pending marker to offer explicit review again. Before the new restoration
  marker is published, any prior marker remains authoritative; if none exists, missing-active
  backup discovery applies. Neither the active file nor any original candidate may have been
  changed. If interruption occurs after marker clearance,
  the confirmation limitation below applies. A cancelled restoration changes nothing. Never
  silently restore a backup, including after deletion.
- If the active file is invalid or unreadable, leave it untouched, block normal writes, and
  instruct the user to copy the files and repair or recover them explicitly outside the
  application. Never overwrite an invalid file or treat it as an empty collection.
- Once the marker has been cleared, a crash before the success message is indistinguishable from
  a completed write on restart. Load valid data normally, but never claim that the earlier
  action was confirmed. An interruption before a marker is published cannot be detected from
  the marker; the active collection must not yet have been changed. Filesystem and power-loss
  limits are documented in [research.md](../research.md).
- Only one active session/writer is supported. A detected external change between load and save
  is an explicit conflict and must not be overwritten. No silent recovery from backups.
- Tests use isolated temporary storage and exercise valid, missing, invalid, and failed-write
  states without logging note data.
