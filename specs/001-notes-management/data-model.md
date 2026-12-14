# Data Model: Notes & Knowledge Manager

## Collection

- `schema_version`: integer `1`; reject unsupported versions without writing or discarding data.
- `notes`: list of Note records; IDs must be unique.
- JSON is UTF-8. Invalid JSON, an invalid collection or record, duplicate IDs, and unknown fields
  are load errors; do not silently discard or rewrite any saved content.
- A missing file is a distinct state from an existing empty collection. Starting a new collection
  requires a user action and is blocked when a pending marker identifies a prior active
  collection. With no marker, discover backups before offering either recovery or a warned
  new-collection choice; unreadable or invalid active data and unresolved backup discovery
  failures block mutations.
- Store category and tag labels in their notes; derive filter choices from saved notes rather
  than maintaining independent category or tag records.

## Note

| Field | Type | Rules |
|-------|------|-------|
| `id` | UUID string | Generated once; unique and immutable, including when titles duplicate. |
| `title` | string | Must contain a non-whitespace character; preserve entered text. |
| `content` | string | Must contain a non-whitespace character; preserve entered text. |
| `created_at` | ISO 8601 timestamp | Timezone-aware UTC creation time; immutable. |
| `category` | string or null | Optional; trim label whitespace; empty becomes null. |
| `tags` | list of strings | Zero or more distinct nonblank, trimmed labels; exact label matching. |
| `is_favourite` | boolean | Defaults to false on creation. |

Pydantic validates both incoming values and loaded records. Values failing validation are
rejected with safe field-level messages. Existing schema-version-1 fields must be retained on
every update; unknown fields or newer versions block loading rather than being dropped.

## Transitions and Relationships

- Create generates the ID and creation time, validates the whole record, and persists the new
  collection before reporting success.
- Edit replaces only supplied editable fields after validation; ID, creation time, favourite
  state, unspecified fields, and other notes remain unchanged.
- Favourite/unfavourite changes only `is_favourite`. Deletion removes only the selected ID after
  explicit confirmation; cancel leaves the collection untouched. The active collection excludes
  confirmed deletions, but an older backup may still contain them.
- Search uses case-insensitive substring matching on title or content. Category matching and
  tag membership are exact; every selected tag must be present. Active conditions combine
  with AND.
- A successful change produces a complete validated collection. Before replacing existing data,
  preserve its previous valid generation in a distinct backup as described in
  [research.md](research.md). Existing backups remain unchanged through later saves without
  separate explicit consent. Storage failures are surfaced, not converted to an empty collection.
- An interruption marker is local storage metadata, not a note. Pending writes and recovery
  candidates are handled according to [note-management.md](contracts/note-management.md);
  backups are never restored silently.
