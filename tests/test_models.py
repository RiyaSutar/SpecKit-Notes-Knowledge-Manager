from datetime import datetime, timezone
from uuid import uuid4

import pytest
from pydantic import ValidationError

from notes_manager.models import Collection, Note


def valid_note(**changes):
    values = {
        "id": str(uuid4()),
        "title": "Title",
        "content": "Content",
        "created_at": datetime.now(timezone.utc),
        "category": None,
        "tags": [],
        "is_favourite": False,
    }
    return Note(**(values | changes))


def test_note_preserves_text_and_normalizes_labels():
    note = valid_note(title=" Title ", category=" Work ", tags=[" a ", "b"])
    assert note.title == " Title "
    assert note.category == "Work"
    assert note.tags == ["a", "b"]
    assert valid_note(category="  ").category is None


@pytest.mark.parametrize(
    "changes",
    [
        {"title": " \n"},
        {"content": ""},
        {"title": 42},
        {"id": "not-a-uuid"},
        {"created_at": datetime.now()},
        {"created_at": 1234567890},
        {"created_at": "1234567890"},
        {"tags": [" ", "x"]},
        {"tags": [" x ", "x"]},
        {"is_favourite": 1},
        {"unknown": "value"},
    ],
)
def test_invalid_notes_are_rejected(changes):
    with pytest.raises(ValidationError):
        valid_note(**changes)


def test_identity_and_creation_time_are_immutable():
    note = valid_note()
    with pytest.raises(ValidationError):
        note.id = str(uuid4())
    with pytest.raises(ValidationError):
        note.created_at = datetime.now(timezone.utc)


def test_collection_rejects_duplicate_ids_and_unsupported_schema():
    note = valid_note()
    with pytest.raises(ValidationError):
        Collection(schema_version=1, notes=[note, note])
    with pytest.raises(ValidationError):
        Collection(schema_version=2, notes=[])
    with pytest.raises(ValidationError):
        Collection(schema_version=True, notes=[])
    with pytest.raises(ValidationError):
        Collection(schema_version=1, notes=[], unknown=True)


def test_collection_json_round_trip():
    original = Collection(schema_version=1, notes=[valid_note()])
    assert Collection.model_validate_json(original.model_dump_json()) == original


@pytest.mark.parametrize("data", ['{}', '{"notes": []}', '{"schema_version": 1}'])
def test_incomplete_saved_collection_is_rejected(data):
    with pytest.raises(ValidationError):
        Collection.model_validate_json(data)
