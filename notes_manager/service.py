"""Note operations independent of the user interface."""

from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from pydantic import ValidationError

from notes_manager.models import Collection, Note
from notes_manager.storage import Storage, StorageError


class ServiceError(Exception):
    """A validation or selection error that is safe to show to users."""


class NoteService:
    def __init__(self, storage: Storage):
        self.storage = storage

    def _collection(self) -> Collection:
        state = self.storage.inspect()
        if state.status == "missing":
            return Collection(schema_version=1, notes=[])
        if state.status != "ready" or state.collection is None:
            raise StorageError(state.message or "Resolve the storage problem before continuing.")
        return state.collection

    def list_notes(self) -> list[Note]:
        return self._collection().notes

    def get(self, note_id: str) -> Note:
        for note in self.list_notes():
            if note.id == note_id:
                return note
        raise ServiceError("The selected note was not found. Refresh and try again.")

    def create(
        self, title: str, content: str, category: str | None = None, tags: list[str] | None = None
    ) -> Note:
        state = self.storage.inspect()
        if state.status == "missing":
            current = Collection(schema_version=1, notes=[])
        elif state.status == "ready" and state.collection is not None:
            current = state.collection
        else:
            raise StorageError(state.message or "Resolve the storage problem before saving.")
        try:
            note = Note(
                id=str(uuid4()),
                title=title,
                content=content,
                created_at=datetime.now(timezone.utc),
                category=category,
                tags=tags if tags is not None else [],
            )
        except ValidationError as error:
            fields = {item["loc"][0] for item in error.errors() if item["loc"]}
            if "title" in fields or "content" in fields:
                raise ServiceError("Title and content must not be blank.") from error
            raise ServiceError("Check the category and tags; tags must be distinct and nonblank.") from error
        updated = Collection(schema_version=1, notes=[*current.notes, note])
        self.storage.save(state, updated)
        return note

    def edit(self, note_id: str, **changes: object) -> Note:
        if set(changes) - {"title", "content", "category", "tags"}:
            raise ServiceError("Only title, content, category, and tags can be edited.")
        state = self.storage.inspect()
        if state.status != "ready" or state.collection is None:
            raise StorageError(state.message or "Resolve the storage problem before saving.")
        original = next((note for note in state.collection.notes if note.id == note_id), None)
        if original is None:
            raise ServiceError("The selected note was not found. Refresh and try again.")
        try:
            updated_note = Note.model_validate(original.model_dump() | changes)
        except ValidationError as error:
            raise ServiceError(
                "Check the note fields: title and content must not be blank, and tags must be distinct and nonblank."
            ) from error
        updated = Collection(
            schema_version=1,
            notes=[updated_note if note.id == note_id else note for note in state.collection.notes],
        )
        self.storage.save(state, updated)
        return updated_note

    def delete(self, note_id: str) -> None:
        state = self.storage.inspect()
        if state.status != "ready" or state.collection is None:
            raise StorageError(state.message or "Resolve the storage problem before saving.")
        notes = [note for note in state.collection.notes if note.id != note_id]
        if len(notes) == len(state.collection.notes):
            raise ServiceError("The selected note was not found. Refresh and try again.")
        self.storage.save(state, Collection(schema_version=1, notes=notes))

    def restore(self, candidate: Path) -> None:
        self.storage.restore(self.storage.inspect(), candidate)

    def start_new(self) -> None:
        self.storage.start_new(self.storage.inspect())

    def keep_active(self) -> None:
        self.storage.keep_active(self.storage.inspect())

    def categories(self) -> list[str]:
        return sorted({note.category for note in self.list_notes() if note.category is not None})

    def tags(self) -> list[str]:
        return sorted({tag for note in self.list_notes() for tag in note.tags})

    def search(
        self, text: str = "", category: str | None = None, tags: list[str] | None = None
    ) -> list[Note]:
        query = text.casefold()
        selected_tags = set(tags or [])
        return [
            note for note in self.list_notes()
            if (query in note.title.casefold() or query in note.content.casefold())
            and (category is None or note.category == category)
            and selected_tags.issubset(note.tags)
        ]

    def favourites(self) -> list[Note]:
        return [note for note in self.list_notes() if note.is_favourite]

    def set_favourite(self, note_id: str, is_favourite: bool) -> Note:
        if type(is_favourite) is not bool:
            raise ServiceError("Choose a valid favourite status.")
        state = self.storage.inspect()
        if state.status != "ready" or state.collection is None:
            raise StorageError(state.message or "Resolve the storage problem before saving.")
        original = next((note for note in state.collection.notes if note.id == note_id), None)
        if original is None:
            raise ServiceError("The selected note was not found. Refresh and try again.")
        updated_note = Note.model_validate(original.model_dump() | {"is_favourite": is_favourite})
        updated = Collection(
            schema_version=1,
            notes=[updated_note if note.id == note_id else note for note in state.collection.notes],
        )
        self.storage.save(state, updated)
        return updated_note
