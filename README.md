# Notes & Knowledge Manager

A local Streamlit app for creating, viewing, editing, deleting, searching, categorizing,
tagging, and favouriting personal notes.

## Setup

Install Python 3.14, then run these commands from the project directory on Windows:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open the local address displayed by Streamlit. The included configuration binds the server to
`127.0.0.1` and disables Streamlit usage statistics. Do not expose the app to a network if
your notes are private.

Run the automated tests with:

```powershell
.\.venv\Scripts\python.exe -m pytest
```

## Using notes

Enter a title and content to save a note. Category is optional; separate tags with commas.
Use the note selector to view details, edit fields, mark favourites, or request deletion.
Deletion requires a separate confirmation. Search matches title and content without regard to
case; category and tag filters use exact labels, and all selected tags must match.

## Local data and recovery

By default, the active collection is stored in `data\notes.json` relative to the directory
from which you launch the app. Each change to an existing collection retains a separate
previous-generation file in `data\backups\`. Backups are never automatically removed and can
grow indefinitely; monitor disk space. Backups may contain notes deleted from the active
collection. Deletion is not secure erasure.

If the active file is missing but valid backups exist, choose either a backup to restore or a
new empty collection. Starting new excludes the recoverable notes but retains the backups.
Restoration may bring back deleted notes and replace newer changes, and requires confirmation.
An interrupted operation requires explicit recovery or deferral. A missing active file after an
interrupted operation on a previous collection cannot be replaced with a new empty collection.

For invalid or unreadable files, or when no valid recovery copy is available, the app blocks
changes. Keep copies of the entire data directory, including backups, marker, and staging
files, and seek manual recovery. Do not overwrite or delete recovery files until you have
confirmed the data you need is safe. Storage failures are reported without claiming success.
Recovery protects against tested process interruptions, but filesystem and power-loss
guarantees vary; keep independent backups of important notes.

The app supports **one active session/writer**. Close other tabs and app instances before
editing. It detects some external changes but does not provide multi-writer locking.

The default `data\` directory and local secrets are Git-ignored. Notes remain local; no cloud
storage, Gemini, or external API integration is included. Protect access to your computer and
your independent backups. For isolated tests, `NOTES_DATA_DIR` can override the data directory;
an override outside `data\` may not be ignored by Git.

See the [design decisions](specs/001-notes-management/research.md) and
[validation guide](specs/001-notes-management/quickstart.md) for details.
