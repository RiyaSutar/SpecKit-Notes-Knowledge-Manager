from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from notes_manager.models import Collection
from notes_manager.service import NoteService
from notes_manager.storage import Storage, StorageError
from tests.test_models import valid_note


APP = str(Path(__file__).resolve().parents[1] / "app.py")


def run_app(monkeypatch, tmp_path):
    monkeypatch.setenv("NOTES_DATA_DIR", str(tmp_path))
    app = AppTest.from_file(APP, default_timeout=15)
    return app.run()


def test_create_list_details_and_restart(monkeypatch, tmp_path):
    app = run_app(monkeypatch, tmp_path)
    assert not app.exception
    assert any("No saved data" in item.value for item in app.info)
    assert any("No notes yet" in item.value for item in app.info)
    app.text_input(key="create_title").set_value("My note")
    app.text_area(key="create_content").set_value("My content")
    app.text_input(key="create_category").set_value("Work")
    app.text_input(key="create_tags").set_value("alpha, beta")
    app.button(key="create_submit").click().run()
    assert not app.exception
    assert any("saved" in item.value.lower() for item in app.success)
    restarted = run_app(monkeypatch, tmp_path)
    assert [item.value for item in restarted.text] == ["My note", "My content"]
    rendered = " ".join(item.value for item in restarted.markdown)
    assert "Work" in rendered
    assert "alpha" in rendered


def test_blank_input_shows_validation_error(monkeypatch, tmp_path):
    app = run_app(monkeypatch, tmp_path)
    app.button(key="create_submit").click().run()
    assert any("blank" in item.value for item in app.error)
    assert not (tmp_path / "notes.json").exists()


def test_missing_active_with_backup_blocks_creation(monkeypatch, tmp_path):
    backups = tmp_path / "backups"
    backups.mkdir()
    (backups / "old.json").write_text(
        Collection(schema_version=1, notes=[valid_note()]).model_dump_json(),
        encoding="utf-8",
    )
    app = run_app(monkeypatch, tmp_path)
    assert not app.exception
    assert any("missing" in item.value.lower() for item in app.warning)
    assert not (tmp_path / "notes.json").exists()
    assert not any(button.key == "create_submit" and not button.disabled for button in app.button)


def create_via_app(app, title, content):
    app.text_input(key="create_title").set_value(title)
    app.text_area(key="create_content").set_value(content)
    app.button(key="create_submit").click().run()


def test_edit_categories_and_tags_and_delete_confirmation(monkeypatch, tmp_path):
    app = run_app(monkeypatch, tmp_path)
    create_via_app(app, "Original", "Content")
    app.text_input(key="edit_category").set_value("Edited")
    app.text_input(key="edit_tags").set_value("new, labels")
    app.button(key="edit_submit").click().run()
    assert any("saved" in item.value.lower() for item in app.success)
    assert Storage(tmp_path).inspect().collection.notes[0].tags == ["new", "labels"]
    app.button(key="delete_request").click().run()
    app.button(key="delete_cancel").click().run()
    assert len(Storage(tmp_path).inspect().collection.notes) == 1
    app.button(key="delete_request").click().run()
    app.button(key="delete_confirm").click().run()
    assert Storage(tmp_path).inspect().collection.notes == []
    assert not app.exception


def test_edit_save_failure_has_error_not_success(monkeypatch, tmp_path):
    app = run_app(monkeypatch, tmp_path)
    create_via_app(app, "Original", "Content")
    def fail(_self, _state, _collection):
        raise StorageError("Could not save your notes. Review recovery.")
    monkeypatch.setattr(Storage, "save", fail)
    app.text_input(key="edit_title").set_value("Changed")
    app.button(key="edit_submit").click().run()
    assert any("Could not save" in item.value for item in app.error)
    assert not app.success
    assert Storage(tmp_path).inspect().collection.notes[0].title == "Original"


def test_switching_note_cancels_pending_deletion(monkeypatch, tmp_path):
    service = NoteService(Storage(tmp_path))
    first = service.create("First", "One")
    second = service.create("Second", "Two")
    app = run_app(monkeypatch, tmp_path)
    app.button(key="delete_request").click().run()
    app.selectbox(key="note_selection").set_value(second.id).run()
    assert not app.exception
    assert not any(button.key == "delete_confirm" for button in app.button)
    assert app.text_input(key="edit_title").value == second.title
    assert NoteService(Storage(tmp_path)).list_notes() == [first, second]


@pytest.mark.parametrize("choice", ["restore", "new"])
def test_missing_active_recovery_choices_warn_confirm_and_preserve(monkeypatch, tmp_path, choice):
    backups = tmp_path / "backups"
    backups.mkdir()
    backup = backups / "original.json"
    original = Collection(schema_version=1, notes=[valid_note(title="Old")]).model_dump_json().encode()
    backup.write_bytes(original)
    app = run_app(monkeypatch, tmp_path)
    assert not (tmp_path / "notes.json").exists()
    if choice == "restore":
        app.button(key="restore_request").click().run()
        assert any("deleted" in item.value.lower() for item in app.warning)
        app.button(key="restore_confirm").click().run()
        assert Storage(tmp_path).inspect().collection.notes[0].title == "Old"
    else:
        app.button(key="new_request").click().run()
        assert any("not be included" in item.value for item in app.warning)
        app.button(key="new_confirm").click().run()
        assert Storage(tmp_path).inspect().collection.notes == []
    create_via_app(app, "Later", "Content")
    assert backup.read_bytes() == original
    assert NoteService(Storage(tmp_path)).list_notes()[-1].title == "Later"


def test_pending_recovery_offers_defer_and_no_false_success(monkeypatch, tmp_path):
    store = Storage(tmp_path)
    store.marker.write_text('{"operation":"save","had_active":false}', encoding="utf-8")
    before = store.marker.read_bytes()
    app = run_app(monkeypatch, tmp_path)
    assert any("interrupted" in item.value.lower() for item in app.warning)
    app.button(key="recovery_defer").click().run()
    assert store.marker.read_bytes() == before
    assert not app.success
    assert not store.active.exists()


def test_pending_first_save_can_start_new_after_confirmation(monkeypatch, tmp_path):
    store = Storage(tmp_path)
    store.marker.write_text('{"operation":"save","had_active":false}', encoding="utf-8")
    app = run_app(monkeypatch, tmp_path)
    app.button(key="new_request").click().run()
    app.button(key="new_confirm").click().run()
    assert store.inspect().collection.notes == []


def test_pending_first_save_with_only_invalid_backups_blocks_new(monkeypatch, tmp_path):
    store = Storage(tmp_path)
    store.backups.mkdir()
    (store.backups / "invalid.json").write_text("invalid", encoding="utf-8")
    store.marker.write_text('{"operation":"save","had_active":false}', encoding="utf-8")
    app = run_app(monkeypatch, tmp_path)
    assert app.error
    assert not any(button.key == "new_request" for button in app.button)
    assert not store.active.exists()


def test_pending_missing_prior_collection_offers_restore_or_defer_only(monkeypatch, tmp_path):
    store = Storage(tmp_path)
    store.backups.mkdir()
    backup = store.backups / "old.json"
    backup.write_text(Collection(schema_version=1, notes=[valid_note()]).model_dump_json(), encoding="utf-8")
    store.marker.write_text('{"operation":"save","had_active":true}', encoding="utf-8")
    app = run_app(monkeypatch, tmp_path)
    assert app.button(key="restore_request")
    assert app.button(key="recovery_defer")
    assert not any(button.key == "new_request" for button in app.button)
    assert not store.active.exists()


def test_invalid_backup_shows_error_and_blocks_creation(monkeypatch, tmp_path):
    backups = tmp_path / "backups"
    backups.mkdir()
    backup = backups / "invalid.json"
    backup.write_text("invalid", encoding="utf-8")
    app = run_app(monkeypatch, tmp_path)
    assert app.error
    assert not any(button.key in ("new_confirm", "create_submit") for button in app.button)
    assert backup.read_text(encoding="utf-8") == "invalid"


def test_failed_restoration_shows_error_not_success(monkeypatch, tmp_path):
    backups = tmp_path / "backups"
    backups.mkdir()
    (backups / "old.json").write_text(
        Collection(schema_version=1, notes=[valid_note()]).model_dump_json(), encoding="utf-8"
    )
    app = run_app(monkeypatch, tmp_path)
    app.button(key="restore_request").click().run()
    def fail(_self, _state, _candidate):
        raise StorageError("Could not restore. Keep the saved files.")
    monkeypatch.setattr(Storage, "restore", fail)
    app.button(key="restore_confirm").click().run()
    assert app.error
    assert not app.success
    assert not (tmp_path / "notes.json").exists()


def test_search_filters_use_created_and_edited_labels(monkeypatch, tmp_path):
    service = NoteService(Storage(tmp_path))
    first = service.create("Alpha", "Needle", category="Old", tags=["common", "first"])
    second = service.create("Beta", "Needle", category="Home", tags=["common", "second"])
    service.edit(first.id, category="Work", tags=["common", "new"])
    app = run_app(monkeypatch, tmp_path)
    app.text_input(key="search").set_value("NEEDLE").run()
    app.selectbox(key="category_filter").set_value("Work").run()
    app.multiselect(key="tags_filter").set_value(["common", "new"]).run()
    assert app.selectbox(key="note_selection").value == first.id
    assert len(app.selectbox(key="note_selection").options) == 1
    app.text_input(key="search").set_value("no matching text").run()
    assert any("No notes match" in item.value for item in app.info)
    app.text_input(key="search").set_value("").run()
    assert app.text_input(key="edit_title").value == first.title
    assert app.text_input(key="edit_category").value == "Work"
    assert app.text_input(key="edit_tags").value == "common, new"


def test_favourites_view_mark_unmark_and_empty_state(monkeypatch, tmp_path):
    service = NoteService(Storage(tmp_path))
    first = service.create("First", "One")
    second = service.create("Second", "Two")
    app = run_app(monkeypatch, tmp_path)
    app.radio(key="view").set_value("Favourites").run()
    assert any("No favourite notes" in item.value for item in app.info)
    app.radio(key="view").set_value("All notes").run()
    app.button(key="favourite_toggle").click().run()
    assert NoteService(Storage(tmp_path)).get(first.id).is_favourite
    assert not NoteService(Storage(tmp_path)).get(second.id).is_favourite
    app.radio(key="view").set_value("Favourites").run()
    assert app.selectbox(key="note_selection").value == first.id
    app.button(key="favourite_toggle").click().run()
    assert any("No favourite notes" in item.value for item in app.info)
    assert not NoteService(Storage(tmp_path)).get(first.id).is_favourite
