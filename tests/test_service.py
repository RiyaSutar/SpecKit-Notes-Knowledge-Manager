import pytest

from notes_manager.service import NoteService, ServiceError
from notes_manager.models import Collection
from notes_manager.storage import Storage
from tests.test_models import valid_note


def test_create_and_reload_with_new_category_tags_and_duplicate_titles(tmp_path):
    service = NoteService(Storage(tmp_path))
    first = service.create("Same", "First content", category=" Work ", tags=[" one ", "two"])
    second = service.create("Same", "Second content")
    assert first.id != second.id
    reopened = NoteService(Storage(tmp_path))
    notes = reopened.list_notes()
    assert len(notes) == 2
    assert reopened.get(first.id) == first
    assert first.category == "Work"
    assert first.tags == ["one", "two"]
    assert first.created_at.utcoffset().total_seconds() == 0


@pytest.mark.parametrize("title,content", [(" ", "valid"), ("valid", "\n")])
def test_invalid_create_does_not_save_or_expose_input(tmp_path, title, content):
    service = NoteService(Storage(tmp_path))
    with pytest.raises(ServiceError) as error:
        service.create(title, content)
    assert "must not be blank" in str(error.value)
    assert not (tmp_path / "notes.json").exists()


def test_get_unknown_id_has_safe_error(tmp_path):
    with pytest.raises(ServiceError, match="not found"):
        NoteService(Storage(tmp_path)).get("unknown")


def test_edit_preserves_identity_unchanged_fields_and_other_notes(tmp_path):
    service = NoteService(Storage(tmp_path))
    first = service.create("Same", "First", "old", ["a", "b"])
    second = service.create("Same", "Second")
    changed = service.edit(first.id, content="Changed", category=" new ", tags=[" c "])
    assert changed.content == "Changed"
    assert changed.category == "new"
    assert changed.tags == ["c"]
    assert changed.id == first.id
    assert changed.created_at == first.created_at
    assert changed.title == first.title
    assert changed.is_favourite == first.is_favourite
    assert service.get(second.id) == second
    changed = service.edit(first.id, category="", tags=[])
    assert changed.category is None and changed.tags == []
    assert NoteService(Storage(tmp_path)).get(first.id) == changed


def test_invalid_edit_or_unknown_id_does_not_change_storage(tmp_path):
    service = NoteService(Storage(tmp_path))
    note = service.create("Title", "Content")
    previous = service.storage.active.read_bytes()
    with pytest.raises(ServiceError):
        service.edit(note.id, title=" ")
    with pytest.raises(ServiceError):
        service.edit(note.id, id="replacement")
    with pytest.raises(ServiceError, match="not found"):
        service.edit("unknown", title="New")
    assert service.storage.active.read_bytes() == previous


def test_delete_removes_selected_id_without_restoring_backup(tmp_path):
    service = NoteService(Storage(tmp_path))
    first = service.create("Same", "First")
    second = service.create("Same", "Second")
    service.delete(first.id)
    assert NoteService(Storage(tmp_path)).list_notes() == [second]
    with pytest.raises(ServiceError, match="not found"):
        service.delete(first.id)


@pytest.mark.parametrize("choice", ["restore", "new"])
def test_recovery_choice_then_create_and_restart_keeps_original_backup(tmp_path, choice):
    service = NoteService(Storage(tmp_path))
    first = service.create("Saved", "Contents")
    service.create("Second", "More")
    backup = next(service.storage.backups.glob("*.json"))
    original = backup.read_bytes()
    service.storage.active.unlink()
    if choice == "restore":
        service.restore(backup)
        assert service.get(first.id) == first
    else:
        service.start_new()
        assert service.list_notes() == []
    service.create("Later", "New")
    service.create("Even later", "More")
    assert backup.read_bytes() == original
    assert NoteService(Storage(tmp_path)).list_notes()[-1].title == "Even later"


def test_search_and_combined_filters_over_twenty_notes(tmp_path):
    store = Storage(tmp_path)
    notes = [
        valid_note(
            title=f"Title {index}",
            content="Special content" if index % 2 == 0 else "ordinary",
            category="Work" if index % 3 == 0 else "Home",
            tags=["common", "even"] if index % 2 == 0 else ["common", "odd"],
        )
        for index in range(20)
    ]
    store.save(store.inspect(), Collection(schema_version=1, notes=notes))
    service = NoteService(store)
    assert service.search("tItLe 1") == [note for note in notes if "title 1" in note.title.casefold()]
    assert service.search("SPECIAL") == [note for note in notes if "Special" in note.content]
    assert service.search("special", category="Work", tags=["common", "even"]) == [
        note for note in notes if "Special" in note.content and note.category == "Work"
    ]
    assert service.search(category="work") == []
    assert service.search(tags=["even", "odd"]) == []
    assert service.search("not present") == []
    assert service.categories() == ["Home", "Work"]
    assert service.tags() == ["common", "even", "odd"]


def test_choices_reflect_edited_category_and_tags(tmp_path):
    service = NoteService(Storage(tmp_path))
    note = service.create("A", "B", category="Old", tags=["old"])
    service.edit(note.id, category="New", tags=["new"])
    assert service.categories() == ["New"]
    assert service.tags() == ["new"]


def test_favourite_and_unfavourite_persist_without_other_changes(tmp_path):
    service = NoteService(Storage(tmp_path))
    first = service.create("First", "One", "Work", ["tag"])
    second = service.create("Second", "Two")
    marked = service.set_favourite(first.id, True)
    assert marked.model_dump(exclude={"is_favourite"}) == first.model_dump(exclude={"is_favourite"})
    assert NoteService(Storage(tmp_path)).favourites() == [marked]
    assert service.get(second.id) == second
    unmarked = service.set_favourite(first.id, False)
    assert unmarked == first
    assert NoteService(Storage(tmp_path)).favourites() == []
    with pytest.raises(ServiceError, match="not found"):
        service.set_favourite("unknown", True)
    assert service.get(second.id) == second
