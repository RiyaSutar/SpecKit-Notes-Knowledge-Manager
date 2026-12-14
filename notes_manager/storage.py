"""Local, validated JSON storage with retained backups and interruption detection."""

import hashlib
import json
import os
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

from pydantic import ValidationError

from notes_manager.models import Collection


class StorageError(Exception):
    """A safe message suitable for displaying without exposing saved note data."""


@dataclass(frozen=True)
class StorageState:
    status: str
    collection: Collection | None = None
    digest: str | None = None
    candidates: tuple[Path, ...] = ()
    marker: dict | None = None
    message: str = ""
    backups_unusable: bool = False


class Storage:
    def __init__(self, directory: Path):
        self.directory = Path(directory)
        self.active = self.directory / "notes.json"
        self.marker = self.directory / "pending.json"
        self.backups = self.directory / "backups"

    @staticmethod
    def _read_optional(path: Path) -> bytes | None:
        try:
            return path.read_bytes()
        except FileNotFoundError:
            return None

    @staticmethod
    def _digest(data: bytes | None) -> str | None:
        return hashlib.sha256(data).hexdigest() if data is not None else None

    @staticmethod
    def _parse(data: bytes) -> Collection:
        return Collection.model_validate_json(data)

    def _discover_backups(self, path: Path) -> list[Path]:
        try:
            with os.scandir(path) as entries:
                return sorted(Path(entry.path) for entry in entries if entry.name.endswith(".json"))
        except FileNotFoundError:
            return []

    def _marker_candidate(self, name: object) -> Path:
        if not isinstance(name, str):
            raise ValueError("invalid candidate")
        path = Path(name)
        parts = path.parts
        if path.is_absolute():
            raise ValueError("invalid candidate")
        if len(parts) == 1 and parts[0].startswith(".notes-") and parts[0].endswith(".tmp"):
            return self.directory / path
        if len(parts) == 2 and parts[0] == "backups" and parts[1].endswith(".json"):
            return self.directory / path
        raise ValueError("invalid candidate")

    def inspect(self) -> StorageState:
        try:
            marker_bytes = self._read_optional(self.marker)
            marker = None
            if marker_bytes is not None:
                marker = json.loads(marker_bytes)
                if (
                    not isinstance(marker, dict)
                    or marker.get("operation") not in ("save", "restore")
                    or type(marker.get("had_active")) is not bool
                ):
                    raise ValueError("invalid marker")

            active_bytes = self._read_optional(self.active)
            active = self._parse(active_bytes) if active_bytes is not None else None
            digest = self._digest(active_bytes)
            candidates = []
            if marker is not None or active is None:
                backup_paths = self._discover_backups(self.backups)
                paths = list(backup_paths)
                if marker is not None and "stage" in marker:
                    paths.append(self._marker_candidate(marker["stage"]))
                if marker is not None and "candidates" in marker:
                    if not isinstance(marker["candidates"], list):
                        raise ValueError("invalid candidates")
                    paths.extend(self._marker_candidate(name) for name in marker["candidates"])
                for path in paths:
                    try:
                        self._parse(path.read_bytes())
                    except (OSError, ValidationError):
                        continue
                    if path not in candidates:
                        candidates.append(path)
                backups_unusable = bool(backup_paths) and not any(
                    path in candidates for path in backup_paths
                )
                if marker is None and backups_unusable:
                    return StorageState("invalid", message="Backups could not be read. Keep the files and seek manual recovery.")
            if marker is not None:
                return StorageState(
                    "pending", active, digest, tuple(candidates), marker,
                    "A previous save was interrupted. Its outcome is uncertain; review the saved data and backup before continuing.",
                    backups_unusable,
                )
            if active is not None:
                return StorageState("ready", active, digest)
            if candidates:
                return StorageState("missing_with_backups", candidates=tuple(candidates),
                                    message="The saved notes file is missing; choose how to proceed.")
            return StorageState("missing", message="No saved data was found. Start a new collection.")
        except (OSError, ValueError, UnicodeError, ValidationError):
            return StorageState("invalid", message="Saved data or recovery information could not be read. Keep the files and seek manual recovery.")

    @staticmethod
    def _write_exclusive(path: Path, data: bytes) -> None:
        with path.open("xb") as file:
            file.write(data)
            file.flush()
            os.fsync(file.fileno())

    def _check_active(self, expected: str | None) -> None:
        if self._digest(self._read_optional(self.active)) != expected:
            raise StorageError("Saved notes changed outside the application. Reload before trying again.")

    def save(self, state: StorageState, collection: Collection) -> None:
        if state.status not in ("ready", "missing"):
            raise StorageError("Resolve the storage problem before saving your notes.")
        backup = None
        try:
            validated = Collection.model_validate_json(collection.model_dump_json())
            data = validated.model_dump_json(indent=2).encode("utf-8")
            self.directory.mkdir(parents=True, exist_ok=True)
            if self._read_optional(self.marker) is not None:
                raise StorageError("A previous save requires recovery before continuing.")
            self._check_active(state.digest)
            if state.status == "missing" and self._discover_backups(self.backups):
                raise StorageError("Recovery backups were found. Review them before saving.")
            previous = self._read_optional(self.active)
            if previous is not None:
                self._parse(previous)
                self.backups.mkdir(parents=True, exist_ok=True)
                backup = self.backups / f"{uuid4().hex}.json"
                self._write_exclusive(backup, previous)
                if backup.read_bytes() != previous:
                    raise OSError("backup verification failed")
                self._parse(backup.read_bytes())
            marker_stage = self.directory / f".marker-{uuid4().hex}.tmp"
            stage = self.directory / f".notes-{uuid4().hex}.tmp"
            marker = {
                "operation": "save",
                "had_active": previous is not None,
                "stage": stage.name,
                "backup": backup.name if backup is not None else None,
            }
            self._write_exclusive(marker_stage, json.dumps(marker).encode("utf-8"))
            os.replace(marker_stage, self.marker)
            self._write_exclusive(stage, data)
            self._parse(stage.read_bytes())
            self._check_active(state.digest)
            os.replace(stage, self.active)
            self.marker.unlink()
        except StorageError:
            raise
        except (OSError, ValueError, ValidationError) as error:
            preserved = False
            if state.digest is not None:
                for path in (self.active, backup):
                    if path is not None:
                        try:
                            if self._digest(self._read_optional(path)) == state.digest:
                                preserved = True
                                break
                        except OSError:
                            continue
            if preserved:
                message = ("Could not save your notes. Your previous saved data is preserved; "
                           "review recovery before retrying.")
            else:
                message = ("Could not save your notes. Preservation could not be confirmed; "
                           "keep the files and seek recovery before retrying.")
            raise StorageError(message) from error

    def _check_recovery_state(self, state: StorageState) -> StorageState:
        current = self.inspect()
        if (current.status != state.status or current.digest != state.digest
                or current.marker != state.marker
                or (not state.backups_unusable and current.backups_unusable)):
            raise StorageError("Saved data changed. Reload and review recovery again.")
        return current

    def _backup_bytes(self, data: bytes) -> Path:
        self._parse(data)
        self.backups.mkdir(parents=True, exist_ok=True)
        backup = self.backups / f"{uuid4().hex}.json"
        self._write_exclusive(backup, data)
        copied = backup.read_bytes()
        if copied != data:
            raise OSError("backup verification failed")
        self._parse(copied)
        return backup

    def _retain_staged_candidates(self, state: StorageState) -> None:
        for candidate in state.candidates:
            if candidate.parent == self.directory:
                self._backup_bytes(candidate.read_bytes())

    def _replace_for_recovery(
        self, state: StorageState, data: bytes, operation: str, candidate: Path | None
    ) -> None:
        self._parse(data)
        self._check_recovery_state(state)
        active = self._read_optional(self.active)
        if active is not None:
            self._backup_bytes(active)
        self._retain_staged_candidates(state)
        stage = self.directory / f".notes-{uuid4().hex}.tmp"
        self._write_exclusive(stage, data)
        staged = stage.read_bytes()
        self._parse(staged)
        if staged != data:
            raise OSError("recovery staging verification failed")
        self._check_recovery_state(state)
        if candidate is not None and candidate.read_bytes() != data:
            raise StorageError("The recovery copy changed. Reload and review recovery again.")
        references = []
        if state.marker:
            references = list(state.marker.get("candidates", []))
            if "stage" in state.marker:
                references.append(state.marker["stage"])
        references.extend(str(path.relative_to(self.directory)) for path in state.candidates)
        marker = {
            "operation": operation,
            "had_active": bool(active is not None or state.candidates
                               or (state.marker and state.marker["had_active"])),
            "stage": stage.name,
            "candidates": list(dict.fromkeys(references)),
        }
        marker_stage = self.directory / f".marker-{uuid4().hex}.tmp"
        self._write_exclusive(marker_stage, json.dumps(marker).encode("utf-8"))
        os.replace(marker_stage, self.marker)
        self._check_active(state.digest)
        if candidate is not None and candidate.read_bytes() != data:
            raise StorageError("The recovery copy changed. Review recovery before continuing.")
        if stage.read_bytes() != data:
            raise StorageError("The staged recovery data changed. Review recovery before continuing.")
        os.replace(stage, self.active)
        self.marker.unlink()

    def restore(self, state: StorageState, candidate: Path) -> None:
        if state.status not in ("pending", "missing_with_backups") or candidate not in state.candidates:
            raise StorageError("Select an available recovery copy before restoring.")
        try:
            self._replace_for_recovery(state, candidate.read_bytes(), "restore", candidate)
        except StorageError:
            raise
        except (OSError, ValueError, ValidationError) as error:
            raise StorageError(
                "Could not restore your notes. Keep the saved files and review recovery before retrying."
            ) from error

    def start_new(self, state: StorageState) -> None:
        if state.status == "missing_with_backups":
            allowed = True
        else:
            allowed = (state.status == "pending" and state.collection is None
                       and state.marker is not None and not state.marker["had_active"]
                       and not state.backups_unusable)
        if not allowed:
            raise StorageError("A new collection is not available in this recovery state.")
        try:
            self._replace_for_recovery(
                state, Collection(schema_version=1, notes=[]).model_dump_json(indent=2).encode("utf-8"),
                "save", None,
            )
        except StorageError:
            raise
        except (OSError, ValueError, ValidationError) as error:
            raise StorageError(
                "Could not start a new collection. Keep the saved files and review recovery before retrying."
            ) from error

    def keep_active(self, state: StorageState) -> None:
        if state.status != "pending" or state.collection is None:
            raise StorageError("No valid active collection is available to keep.")
        try:
            self._check_recovery_state(state)
            self._retain_staged_candidates(state)
            self._check_recovery_state(state)
            self.marker.unlink()
        except StorageError:
            raise
        except (OSError, ValueError, ValidationError) as error:
            raise StorageError(
                "Could not keep the active collection. Keep the saved files and review recovery."
            ) from error
