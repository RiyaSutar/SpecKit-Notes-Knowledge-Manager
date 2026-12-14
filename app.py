"""Streamlit interface for the local notes manager."""

import os
from pathlib import Path

import streamlit as st

from notes_manager.service import NoteService, ServiceError
from notes_manager.storage import Storage, StorageError


st.set_page_config(page_title="Notes & Knowledge Manager")
st.title("Notes & Knowledge Manager")

if "notice" in st.session_state:
    st.success(st.session_state.pop("notice"))

storage = Storage(Path(os.environ.get("NOTES_DATA_DIR", "data")))
service = NoteService(storage)
state = storage.inspect()

if state.status == "invalid":
    st.error(state.message)
    st.stop()
if state.status in ("missing_with_backups", "pending"):
    st.warning(state.message)
    if state.collection is None and state.backups_unusable:
        st.error("Existing backups could not be read. Keep the files and seek manual recovery.")
    if state.status == "pending" and state.collection is None and state.marker["had_active"]:
        st.warning(
            "The saved notes file is missing after an interrupted save. "
            "Choose a valid recovery copy to restore, or defer recovery."
        )
    if state.status == "pending":
        if st.button("Defer recovery", key="recovery_defer"):
            st.info("Recovery deferred. No files were changed.")
        if state.collection is not None and st.button("Keep active collection", key="keep_active"):
            try:
                service.keep_active()
                st.session_state["notice"] = "Active collection kept."
                st.rerun()
            except StorageError as error:
                st.error(str(error))
    if state.candidates:
        candidate = st.selectbox(
            "Choose a recovery copy", state.candidates,
            format_func=lambda path: f"Recovery copy {state.candidates.index(path) + 1}",
        )
        if st.button("Restore selected recovery copy", key="restore_request"):
            st.session_state["recovery_action"] = "restore"
            st.session_state["recovery_candidate"] = str(candidate)
        if (st.session_state.get("recovery_action") == "restore"
                and st.session_state.get("recovery_candidate") == str(candidate)):
            st.warning("Restoring may bring back deleted notes and replace newer changes.")
            if st.button("Confirm restoration", key="restore_confirm"):
                try:
                    service.restore(candidate)
                    st.session_state.pop("recovery_action", None)
                    st.session_state["notice"] = "Recovery copy restored."
                    st.rerun()
                except StorageError as error:
                    st.error(str(error))
    elif state.status == "pending" and state.collection is None and state.marker["had_active"]:
        st.error("No valid recovery copy is available. Keep the files and seek manual recovery.")
    can_start_new = (
        state.status == "missing_with_backups"
        or (state.status == "pending" and state.collection is None
            and not state.marker["had_active"] and not state.backups_unusable)
    )
    if can_start_new:
        if st.button("Start a new empty collection", key="new_request"):
            st.session_state["recovery_action"] = "new"
        if st.session_state.get("recovery_action") == "new":
            st.warning(
                "Recoverable notes in the existing backup will not be included in the new collection. "
                "The backup will be preserved."
            )
            if st.button("Confirm new collection", key="new_confirm"):
                try:
                    service.start_new()
                    st.session_state.pop("recovery_action", None)
                    st.session_state["notice"] = "New empty collection started."
                    st.rerun()
                except StorageError as error:
                    st.error(str(error))
    if st.session_state.get("recovery_action") and st.button("Cancel recovery choice", key="recovery_cancel"):
        st.session_state.pop("recovery_action", None)
        st.rerun()
    st.stop()
if state.status == "missing":
    st.info(state.message)

with st.form("create_note"):
    st.subheader("Create a note")
    title = st.text_input("Title", key="create_title")
    content = st.text_area("Content", key="create_content")
    category = st.text_input("Category (optional)", key="create_category")
    tags = st.text_input("Tags (comma-separated, optional)", key="create_tags")
    submitted = st.form_submit_button("Save note", key="create_submit")
    if submitted:
        try:
            service.create(title, content, category, [tag.strip() for tag in tags.split(",") if tag.strip()])
            st.success("Note saved.")
        except (ServiceError, StorageError) as error:
            st.error(str(error))

st.subheader("Your notes")
try:
    all_notes = service.list_notes()
    view = st.radio("Note view", ["All notes", "Favourites"], horizontal=True, key="view")
    if all_notes:
        search = st.text_input("Search notes", key="search")
        category_filter = st.selectbox(
            "Filter by category", [None, *service.categories()],
            format_func=lambda label: label if label is not None else "All categories",
            key="category_filter",
        )
        tag_filter = st.multiselect("Filter by tags", service.tags(), key="tags_filter")
        notes = service.search(search, category_filter, tag_filter)
        if view == "Favourites":
            notes = [note for note in notes if note.is_favourite]
    else:
        notes = []
    if notes:
        titles = {note.id: f"{note.title} ({note.id[:8]})" for note in notes}
        selected = st.selectbox("Choose a note", list(titles), format_func=titles.get, key="note_selection")
        note = service.get(selected)
        st.markdown("**Title**")
        st.text(note.title)
        st.markdown("**Content**")
        st.text(note.content)
        st.write("Created:", note.created_at.isoformat())
        st.write("Category:", note.category or "None")
        st.write("Tags:", ", ".join(note.tags) if note.tags else "None")
        st.write("Favourite:", "Yes" if note.is_favourite else "No")
        favourite_label = "Remove from favourites" if note.is_favourite else "Mark as favourite"
        if st.button(favourite_label, key="favourite_toggle"):
            try:
                service.set_favourite(note.id, not note.is_favourite)
                st.session_state["notice"] = "Favourite status saved."
                st.rerun()
            except (ServiceError, StorageError) as error:
                st.error(str(error))
        edit_keys = ("edit_title", "edit_content", "edit_category", "edit_tags")
        if (st.session_state.get("edit_selection") != note.id
                or any(key not in st.session_state for key in edit_keys)):
            st.session_state["edit_selection"] = note.id
            st.session_state["edit_title"] = note.title
            st.session_state["edit_content"] = note.content
            st.session_state["edit_category"] = note.category or ""
            st.session_state["edit_tags"] = ", ".join(note.tags)
            st.session_state.pop("delete_pending", None)
        with st.form("edit_note"):
            st.subheader("Edit selected note")
            edit_title = st.text_input("Edit title", key="edit_title")
            edit_content = st.text_area("Edit content", key="edit_content")
            edit_category = st.text_input("Edit category (optional)", key="edit_category")
            edit_tags = st.text_input("Edit tags (comma-separated, optional)", key="edit_tags")
            if st.form_submit_button("Save changes", key="edit_submit"):
                try:
                    service.edit(
                        note.id, title=edit_title, content=edit_content, category=edit_category,
                        tags=[tag.strip() for tag in edit_tags.split(",") if tag.strip()],
                    )
                    st.session_state["notice"] = "Changes saved."
                    st.rerun()
                except (ServiceError, StorageError) as error:
                    st.error(str(error))
        if st.button("Delete selected note", key="delete_request"):
            st.session_state["delete_pending"] = note.id
        if st.session_state.get("delete_pending") == note.id:
            st.warning("Delete this note? Older backups may still contain it.")
            if st.button("Cancel deletion", key="delete_cancel"):
                st.session_state.pop("delete_pending", None)
                st.rerun()
            if st.button("Confirm deletion", key="delete_confirm"):
                try:
                    service.delete(note.id)
                    st.session_state.pop("delete_pending", None)
                    st.session_state["notice"] = "Note deleted."
                    st.rerun()
                except (ServiceError, StorageError) as error:
                    st.error(str(error))
    elif view == "Favourites" and not any(note.is_favourite for note in all_notes):
        st.session_state.pop("delete_pending", None)
        st.info("No favourite notes yet.")
    elif all_notes:
        st.session_state.pop("delete_pending", None)
        st.info("No notes match your search and filters.")
    else:
        st.info("No notes yet. Create a note to get started.")
except StorageError as error:
    st.error(str(error))
