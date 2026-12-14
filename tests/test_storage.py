import json
import subprocess
import sys
from pathlib import Path

import pytest

from notes_manager.models import Collection
from notes_manager.storage import Storage, StorageError
from tests.test_models import valid_note


def collection(title="Saved"):
    return Collection(schema_version=1, notes=[valid_note(title=title)])


def test_missing_without_backup_and_round_trip(tmp_path):
    store = Storage(tmp_path)
    state = store.inspect()
    assert state.status == "missing"
    assert not store.active.exists()
    store.save(state, collection())
    loaded = Storage(tmp_path).inspect()
    assert loaded.status == "ready"
    assert loaded.collection.notes[0].title == "Saved"


def test_missing_with_backup_and_without_marker_blocks_save(tmp_path):
    store = Storage(tmp_path)
    store.backups.mkdir(parents=True)
    backup = store.backups / "existing.json"
    backup.write_text(collection().model_dump_json(), encoding="utf-8")
    state = store.inspect()
    assert state.status == "missing_with_backups"
    assert backup in state.candidates
    with pytest.raises(StorageError):
        store.save(state, Collection(schema_version=1, notes=[]))
    assert not store.active.exists()


def test_backup_appearing_after_inspection_blocks_empty_save(tmp_path):
    store = Storage(tmp_path)
    state = store.inspect()
    store.backups.mkdir(parents=True)
    backup = store.backups / "existing.json"
    backup.write_text(collection().model_dump_json(), encoding="utf-8")
    with pytest.raises(StorageError):
        store.save(state, Collection(schema_version=1, notes=[]))
    assert not store.active.exists()


def test_pending_marker_blocks_writes_after_restart(tmp_path):
    store = Storage(tmp_path)
    store.directory.mkdir(parents=True, exist_ok=True)
    store.marker.write_text(json.dumps({"operation": "save", "had_active": False}), encoding="utf-8")
    state = Storage(tmp_path).inspect()
    assert state.status == "pending"
    with pytest.raises(StorageError):
        store.save(state, Collection(schema_version=1, notes=[]))


@pytest.mark.parametrize("filename,contents", [
    ("notes.json", "not json"),
    ("pending.json", "not json"),
])
def test_invalid_active_or_marker_blocks_save(tmp_path, filename, contents):
    path = tmp_path / filename
    path.write_text(contents, encoding="utf-8")
    store = Storage(tmp_path)
    state = store.inspect()
    assert state.status == "invalid"
    with pytest.raises(StorageError):
        store.save(state, Collection(schema_version=1, notes=[]))
    assert path.read_text(encoding="utf-8") == contents


def test_invalid_backup_blocks_new_collection(tmp_path):
    store = Storage(tmp_path)
    store.backups.mkdir(parents=True)
    backup = store.backups / "bad.json"
    backup.write_text("invalid", encoding="utf-8")
    state = store.inspect()
    assert state.status == "invalid"
    with pytest.raises(StorageError):
        store.save(state, Collection(schema_version=1, notes=[]))
    assert backup.read_text(encoding="utf-8") == "invalid"


def test_failed_backup_discovery_does_not_allow_empty_collection(tmp_path, monkeypatch):
    store = Storage(tmp_path)
    store.backups.mkdir()
    def fail(_path):
        raise PermissionError("private path")
    monkeypatch.setattr(store, "_discover_backups", fail)
    state = store.inspect()
    assert state.status == "invalid"
    with pytest.raises(StorageError):
        store.save(state, Collection(schema_version=1, notes=[]))


@pytest.mark.parametrize("filename", ["notes.json", "pending.json"])
def test_unreadable_active_or_marker_blocks_save(tmp_path, monkeypatch, filename):
    store = Storage(tmp_path)
    target = tmp_path / filename
    target.write_text("data", encoding="utf-8")
    read_bytes = Path.read_bytes
    def deny(path):
        if path == target:
            raise PermissionError("private path")
        return read_bytes(path)
    monkeypatch.setattr(Path, "read_bytes", deny)
    state = store.inspect()
    assert state.status == "invalid"
    with pytest.raises(StorageError):
        store.save(state, Collection(schema_version=1, notes=[]))


def test_external_change_is_a_conflict(tmp_path):
    store = Storage(tmp_path)
    store.save(store.inspect(), collection())
    stale = store.inspect()
    external = collection("External").model_dump_json().encode()
    store.active.write_bytes(external)
    with pytest.raises(StorageError, match="changed"):
        store.save(stale, collection("New"))
    assert store.active.read_bytes() == external


def test_each_save_preserves_previous_generation_in_distinct_backup(tmp_path):
    store = Storage(tmp_path)
    store.save(store.inspect(), collection("one"))
    one = store.active.read_bytes()
    store.save(store.inspect(), collection("two"))
    backups = list(store.backups.glob("*.json"))
    assert len(backups) == 1
    assert backups[0].read_bytes() == one
    store.save(store.inspect(), collection("three"))
    assert len(list(store.backups.glob("*.json"))) == 2
    assert backups[0].read_bytes() == one


def test_failed_active_replace_preserves_backup_and_blocks_restart(tmp_path, monkeypatch):
    store = Storage(tmp_path)
    store.save(store.inspect(), collection("one"))
    previous = store.active.read_bytes()
    import notes_manager.storage as storage
    real_replace = storage.os.replace
    def fail_active(source, target):
        if target == store.active:
            raise OSError("private details")
        return real_replace(source, target)
    monkeypatch.setattr(storage.os, "replace", fail_active)
    with pytest.raises(StorageError) as error:
        store.save(store.inspect(), collection("two"))
    assert "private details" not in str(error.value)
    assert "previous saved data is preserved" in str(error.value)
    assert store.active.read_bytes() == previous
    assert any(p.read_bytes() == previous for p in store.backups.glob("*.json"))
    restarted = Storage(tmp_path).inspect()
    assert restarted.status == "pending"
    assert any(Collection.model_validate_json(p.read_bytes()).notes[0].title == "two"
               for p in restarted.candidates)


def test_failed_marker_publication_does_not_change_active(tmp_path, monkeypatch):
    store = Storage(tmp_path)
    store.save(store.inspect(), collection("one"))
    previous = store.active.read_bytes()
    import notes_manager.storage as storage
    real_replace = storage.os.replace
    def fail_marker(source, target):
        if target == store.marker:
            raise OSError("private details")
        return real_replace(source, target)
    monkeypatch.setattr(storage.os, "replace", fail_marker)
    with pytest.raises(StorageError):
        store.save(store.inspect(), collection("two"))
    assert store.active.read_bytes() == previous
    assert Storage(tmp_path).inspect().status == "ready"


def test_failed_sync_does_not_damage_previous_data(tmp_path, monkeypatch):
    store = Storage(tmp_path)
    store.save(store.inspect(), collection("one"))
    previous = store.active.read_bytes()
    import notes_manager.storage as storage
    def fail_sync(_fd):
        raise OSError("private details")
    monkeypatch.setattr(storage.os, "fsync", fail_sync)
    with pytest.raises(StorageError):
        store.save(store.inspect(), collection("two"))
    assert store.active.read_bytes() == previous
    assert Storage(tmp_path).inspect().status == "ready"


@pytest.mark.parametrize("stage", ["backup", "marker", "staging", "replacement", "clear"])
def test_process_interruption_preserves_previous_data(tmp_path, stage):
    store = Storage(tmp_path)
    store.save(store.inspect(), collection("one"))
    previous = store.active.read_bytes()
    script = """
import os
import sys
from pathlib import Path
from notes_manager.storage import Storage
from tests.test_storage import collection

store = Storage(Path(sys.argv[1]))
stage = sys.argv[2]
write = Storage._write_exclusive
replace = os.replace
unlink = Path.unlink
def interrupt_write(path, data):
    write(path, data)
    if stage == "backup" and path.parent == store.backups:
        os._exit(17)
    if stage == "staging" and path.name.startswith(".notes-"):
        os._exit(17)
def interrupt_replace(source, target):
    replace(source, target)
    if (stage == "marker" and target == store.marker) or (stage == "replacement" and target == store.active):
        os._exit(17)
def interrupt_unlink(path, *args, **kwargs):
    unlink(path, *args, **kwargs)
    if stage == "clear" and path == store.marker:
        os._exit(17)
Storage._write_exclusive = staticmethod(interrupt_write)
os.replace = interrupt_replace
Path.unlink = interrupt_unlink
store.save(store.inspect(), collection("two"))
"""
    result = subprocess.run([sys.executable, "-c", script, str(tmp_path), stage], check=False)
    assert result.returncode == 17
    restarted = Storage(tmp_path).inspect()
    assert restarted.status == ("ready" if stage in ("backup", "clear") else "pending")
    assert store.active.read_bytes() == previous or any(
        p.read_bytes() == previous for p in store.backups.glob("*.json")
    )


@pytest.mark.parametrize("choice", ["restore", "new"])
def test_missing_active_choice_preserves_backup_through_later_saves(tmp_path, choice):
    store = Storage(tmp_path)
    store.backups.mkdir(parents=True)
    backup = store.backups / "original.json"
    original = collection("Recoverable").model_dump_json().encode()
    backup.write_bytes(original)
    state = store.inspect()
    if choice == "restore":
        store.restore(state, backup)
        assert store.inspect().collection.notes[0].title == "Recoverable"
    else:
        store.start_new(state)
        assert store.inspect().collection.notes == []
    for title in ("later one", "later two"):
        store.save(store.inspect(), collection(title))
    assert Storage(tmp_path).inspect().collection.notes[0].title == "later two"
    assert backup.read_bytes() == original


def test_pending_prior_collection_missing_active_only_allows_restore_or_defer(tmp_path):
    store = Storage(tmp_path)
    store.backups.mkdir(parents=True)
    backup = store.backups / "original.json"
    original = collection().model_dump_json().encode()
    backup.write_bytes(original)
    store.marker.write_text(json.dumps({"operation": "save", "had_active": True}), encoding="utf-8")
    state = store.inspect()
    before_marker = store.marker.read_bytes()
    with pytest.raises(StorageError):
        store.start_new(state)
    assert store.marker.read_bytes() == before_marker
    assert backup.read_bytes() == original
    store.restore(state, backup)
    assert store.inspect().status == "ready"
    assert backup.read_bytes() == original


def test_pending_first_save_can_be_abandoned_or_valid_active_kept(tmp_path):
    store = Storage(tmp_path)
    store.marker.write_text(json.dumps({"operation": "save", "had_active": False}), encoding="utf-8")
    store.start_new(store.inspect())
    assert store.inspect().collection.notes == []
    store.marker.write_text(json.dumps({"operation": "save", "had_active": False}), encoding="utf-8")
    store.keep_active(store.inspect())
    assert store.inspect().status == "ready"


def test_pending_first_save_with_only_invalid_backups_blocks_new_collection(tmp_path):
    store = Storage(tmp_path)
    store.backups.mkdir()
    backup = store.backups / "unreadable.json"
    backup.write_bytes(b"invalid")
    store.marker.write_text(json.dumps({"operation": "save", "had_active": False}), encoding="utf-8")
    with pytest.raises(StorageError):
        store.start_new(store.inspect())
    assert backup.read_bytes() == b"invalid"
    assert store.marker.exists()
    assert not store.active.exists()


def test_invalid_backups_do_not_hide_valid_pending_staged_candidate(tmp_path):
    store = Storage(tmp_path)
    store.backups.mkdir()
    (store.backups / "invalid.json").write_bytes(b"invalid")
    stage = tmp_path / ".notes-recovery.tmp"
    stage.write_bytes(collection("staged").model_dump_json().encode())
    store.marker.write_text(json.dumps({
        "operation": "save", "had_active": False, "stage": stage.name
    }), encoding="utf-8")
    state = store.inspect()
    assert stage in state.candidates
    with pytest.raises(StorageError):
        store.start_new(state)
    store.restore(state, stage)
    assert store.inspect().collection.notes[0].title == "staged"


@pytest.mark.parametrize("replacement", [b"invalid", collection("Different").model_dump_json().encode()])
def test_restore_rejects_invalid_or_mismatched_staging(tmp_path, monkeypatch, replacement):
    store = Storage(tmp_path)
    store.backups.mkdir(parents=True)
    backup = store.backups / "original.json"
    original = collection().model_dump_json().encode()
    backup.write_bytes(original)
    write = store._write_exclusive
    def tamper(path, data):
        write(path, replacement if path.name.startswith(".notes-") else data)
    monkeypatch.setattr(store, "_write_exclusive", tamper)
    with pytest.raises(StorageError):
        store.restore(store.inspect(), backup)
    assert backup.read_bytes() == original
    assert not store.active.exists()
    assert not store.marker.exists()


@pytest.mark.parametrize("stage", ["active_backup", "staging", "marker", "replacement", "clear"])
def test_restore_interruption_preserves_candidates_on_restart(tmp_path, stage):
    store = Storage(tmp_path)
    store.save(store.inspect(), collection("current"))
    active = store.active.read_bytes()
    store.backups.mkdir(exist_ok=True)
    backup = store.backups / "original.json"
    original = collection("old").model_dump_json().encode()
    backup.write_bytes(original)
    store.marker.write_text(json.dumps({"operation": "save", "had_active": True}), encoding="utf-8")
    prior_marker = store.marker.read_bytes()
    script = """
import os
import sys
from pathlib import Path
from notes_manager.storage import Storage
store = Storage(Path(sys.argv[1]))
candidate = store.backups / "original.json"
stage = sys.argv[2]
write = Storage._write_exclusive
replace = os.replace
unlink = Path.unlink
def interrupt_write(path, data):
    write(path, data)
    if stage == "active_backup" and path.parent == store.backups:
        os._exit(17)
    if stage == "staging" and path.name.startswith(".notes-"):
        os._exit(17)
def interrupt_replace(source, target):
    replace(source, target)
    if (stage == "marker" and target == store.marker) or (stage == "replacement" and target == store.active):
        os._exit(17)
def interrupt_unlink(path, *args, **kwargs):
    unlink(path, *args, **kwargs)
    if stage == "clear" and path == store.marker:
        os._exit(17)
Storage._write_exclusive = staticmethod(interrupt_write)
os.replace = interrupt_replace
Path.unlink = interrupt_unlink
store.restore(store.inspect(), candidate)
"""
    result = subprocess.run([sys.executable, "-c", script, str(tmp_path), stage], check=False)
    assert result.returncode == 17
    assert backup.read_bytes() == original
    if stage in ("active_backup", "staging"):
        assert store.marker.read_bytes() == prior_marker
        assert store.active.read_bytes() == active
    restarted = Storage(tmp_path).inspect()
    assert restarted.status == ("ready" if stage == "clear" else "pending")
    assert store.active.read_bytes() == active or any(
        p.read_bytes() == active for p in store.backups.glob("*.json")
    )
    if stage != "clear":
        assert backup in restarted.candidates


def test_invalid_active_cannot_be_restored_over(tmp_path):
    store = Storage(tmp_path)
    store.backups.mkdir(parents=True)
    backup = store.backups / "original.json"
    backup.write_bytes(collection().model_dump_json().encode())
    store.active.write_bytes(b"broken")
    with pytest.raises(StorageError):
        store.restore(store.inspect(), backup)
    assert store.active.read_bytes() == b"broken"


def test_restoration_marker_preserves_prior_marker_named_candidate(tmp_path, monkeypatch):
    store = Storage(tmp_path)
    candidate = tmp_path / ".notes-prior.tmp"
    original = collection("staged").model_dump_json().encode()
    candidate.write_bytes(original)
    store.marker.write_text(json.dumps({
        "operation": "save", "had_active": False, "stage": candidate.name
    }), encoding="utf-8")
    import notes_manager.storage as storage
    replace = storage.os.replace
    def interrupt(source, target):
        replace(source, target)
        if target == store.marker:
            raise OSError("interrupted after marker")
    monkeypatch.setattr(storage.os, "replace", interrupt)
    with pytest.raises(StorageError):
        store.restore(store.inspect(), candidate)
    assert candidate.read_bytes() == original
    assert candidate in Storage(tmp_path).inspect().candidates
