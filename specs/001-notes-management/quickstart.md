# Quickstart and Validation: Notes & Knowledge Manager

Run commands from the project root on Windows. Use disposable data for failure and recovery
checks; `NOTES_DATA_DIR` may be set to an isolated directory before starting Streamlit.

## Prerequisites and Setup

- Python 3.14 installed and available through the Windows Python launcher.
- Install the implemented project's dependencies in a local virtual environment:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Automated Validation

```powershell
.\.venv\Scripts\python.exe -m pytest
```

Expected: all tests pass, including creation, retrieval, edits, deletion confirmation,
search/filter combinations, favourites, validation, restarts, invalid files, and simulated
write failures. Tests use temporary directories, not real personal data.

## Run and Check

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

1. On a clean local data directory, confirm the missing-data notice, then create two notes with
   distinct titles, content, categories, and tags. Open each and check its creation time.
2. Restart and confirm both notes and their attributes remain. Edit one and verify the other and
   unchanged fields are intact.
3. Search a title or content fragment with different letter case; combine a category and tags.
   Verify only matching notes appear and a no-match query shows an empty-results message.
4. Mark one note as a favourite, check the separate favourites view, restart, and then unmark it.
5. Cancel deletion and confirm both notes remain; confirm deletion and verify only the selected
   note is removed from the active collection after restart. Verify an older backup is not
   automatically restored.
6. With a disposable test collection, check blank inputs, corrupt/unreadable data, and simulated
   failed and interrupted writes, including restart at the documented stages; verify recovery
   status, preserved candidates, explicit recovery choice, and no false success. Never corrupt
   real notes for a test. With a pending write for an existing collection and its active file
   missing, verify restore-or-defer choices and no empty collection. During restoration, verify
   the deletion warning, the original recovery copy remains unchanged, and restart after
   interruption retains all candidates for explicit review. With no marker, exercise a missing
   active file both without a backup and with a valid backup: separately choose restore and the
   warned new-collection option, save and restart after each choice, and verify the original
   backup remains unchanged. Use separate disposable fixtures for both paths.
7. At each user-story checkpoint, navigate that story's changed controls using only the keyboard,
   verify accessible labels and clear feedback, and record the results before the next story.
   Measure first-use tasks against the participant counts and time limits in [spec.md](spec.md).

See [data-model.md](data-model.md) for field rules and
[note-management.md](contracts/note-management.md) for interaction and storage contracts.
