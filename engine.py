"""
Moteur de fichiers — aucune dépendance UI.

Responsabilité unique : scanner récursivement les fichiers .c du workspace
et maintenir l'état de navigation (index courant).
"""
from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class FileEntry:
    folder: str
    filename: str
    filepath: str


class FileEngine:
    """Scan récursif et navigation dans les fichiers .c du workspace."""

    def __init__(self, workspace: str) -> None:
        self._workspace = workspace
        self._files: list[FileEntry] = self._scan()
        self._index: int = 0

    # ── Scan ─────────────────────────────────────────────────────────────────

    def _scan(self) -> list[FileEntry]:
        result: list[FileEntry] = []
        for root, dirs, filenames in os.walk(self._workspace):
            dirs.sort()
            for fn in sorted(filenames):
                if fn.lower().endswith(".c"):
                    fp = os.path.join(root, fn)
                    folder = os.path.relpath(root, self._workspace)
                    result.append(FileEntry(folder=folder, filename=fn, filepath=fp))
        return result

    # ── Propriétés ───────────────────────────────────────────────────────────

    @property
    def files(self) -> list[FileEntry]:
        return list(self._files)

    @property
    def current(self) -> FileEntry | None:
        return self._files[self._index] if self._files else None

    @property
    def index(self) -> int:
        return self._index

    @property
    def count(self) -> int:
        return len(self._files)

    # ── Navigation ───────────────────────────────────────────────────────────

    def next(self) -> None:
        if self._files:
            self._index = (self._index + 1) % len(self._files)

    def prev(self) -> None:
        if self._files:
            self._index = (self._index - 1) % len(self._files)

    # ── Lecture ──────────────────────────────────────────────────────────────

    def read_current(self) -> str:
        """Lit le contenu du fichier courant. Retourne le code ou un message d'erreur."""
        if not self.current:
            return "// Aucun fichier .c trouvé"
        try:
            with open(self.current.filepath, encoding="utf-8", errors="replace") as fh:
                return fh.read()
        except OSError as exc:
            return f"// Erreur de lecture : {exc}"
