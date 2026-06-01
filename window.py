"""
Fenêtre overlay PySide6 — séparée du moteur métier (engine.py).

Stratégie « topmost minimale » :
  - Qt.WindowStaysOnTopHint est défini une seule fois dans _setup_window().
  - La fenêtre est cachée au démarrage (withdraw équivalent = jamais show()).
  - Elle n'est jamais visible tant que l'utilisateur n'appuie pas sur
    Ctrl+Alt+↑, ce qui limite l'impact sur le gestionnaire de fenêtres.
  - Qt.Tool empêche l'apparition dans la barre des tâches.
"""
from __future__ import annotations

from PySide6.QtCore import Qt, Slot
from PySide6.QtGui import QColor, QFont, QPalette, QTextCursor
from PySide6.QtWidgets import (
    QFrame,
    QLabel,
    QMainWindow,
    QPlainTextEdit,
    QVBoxLayout,
    QWidget,
)

from engine import FileEngine
from highlight import CSyntaxHighlighter

_BG     = "#0d0d0d"
_FG     = "#e8e8e8"
_ACCENT = "#00ff99"


class OverlayWindow(QMainWindow):
    """
    Fenêtre plein-écran semi-transparente pour afficher des fichiers .c.

    Les slots publics (show_overlay, hide_overlay, next_file, prev_file) sont
    conçus pour être appelés depuis n'importe quel thread via un signal Qt
    (AutoConnection → QueuedConnection automatique inter-thread).
    """

    def __init__(self, engine: FileEngine) -> None:
        super().__init__()
        self._engine = engine
        self._setup_window()
        self._setup_ui()

    # ── Configuration de la fenêtre ───────────────────────────────────────────

    def _setup_window(self) -> None:
        from PySide6.QtWidgets import QApplication

        screen_geo = QApplication.primaryScreen().geometry()
        self.setGeometry(screen_geo)

        # FramelessWindowHint  : sans décoration
        # Tool                 : hors barre des tâches
        # WindowStaysOnTopHint : toujours visible quand affiché
        #   → défini une fois, inactif tant que la fenêtre est cachée
        self.setWindowFlags(
            Qt.FramelessWindowHint
            | Qt.Tool
            | Qt.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WA_TranslucentBackground, False)
        self.setWindowOpacity(0.88)

        palette = self.palette()
        palette.setColor(QPalette.ColorRole.Window, QColor(_BG))
        self.setPalette(palette)
        self.setAutoFillBackground(True)

    def _setup_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # ── En-tête ──────────────────────────────────────────────────────────
        self._header = QLabel()
        self._header.setFont(QFont("Courier New", 13, QFont.Weight.Bold))
        self._header.setStyleSheet(
            f"color: {_ACCENT}; background-color: {_BG}; padding: 6px 16px;"
        )
        layout.addWidget(self._header)

        # ── Séparateur ───────────────────────────────────────────────────────
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet(f"background-color: {_ACCENT};")
        sep.setFixedHeight(1)
        layout.addWidget(sep)

        # ── Zone de code (lecture seule) ─────────────────────────────────────
        from PySide6.QtWidgets import QApplication

        font_size = max(9, min(13, QApplication.primaryScreen().size().width() // 120))
        self._editor = QPlainTextEdit()
        self._editor.setReadOnly(True)
        self._editor.setFont(QFont("Courier New", font_size))
        self._editor.setStyleSheet(
            f"QPlainTextEdit {{"
            f"  color: {_FG};"
            f"  background-color: {_BG};"
            f"  border: none;"
            f"  padding: 10px 16px;"
            f"}}"
        )
        self._editor.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        layout.addWidget(self._editor)

        self._highlighter = CSyntaxHighlighter(self._editor.document())

    # ── Slots publics ─────────────────────────────────────────────────────────

    @Slot()
    def show_overlay(self) -> None:
        """Charge le fichier courant et affiche l'overlay."""
        self._load_current()
        self.show()
        self.raise_()

    @Slot()
    def hide_overlay(self) -> None:
        """Cache l'overlay."""
        self.hide()

    @Slot()
    def next_file(self) -> None:
        """Passe au fichier suivant et rafraîchit si l'overlay est visible."""
        self._engine.next()
        if self.isVisible():
            self._load_current()

    @Slot()
    def prev_file(self) -> None:
        """Passe au fichier précédent et rafraîchit si l'overlay est visible."""
        self._engine.prev()
        if self.isVisible():
            self._load_current()

    # ── Chargement interne ────────────────────────────────────────────────────

    def _load_current(self) -> None:
        entry = self._engine.current
        if not entry:
            self._header.setText("  Aucun fichier .c trouvé")
            self._editor.setPlainText("")
            return

        self._header.setText(
            f"  [{entry.folder}]  /  {entry.filename}"
            f"    ({self._engine.index + 1} / {self._engine.count})"
        )
        self._editor.setPlainText(self._engine.read_current())
        self._editor.moveCursor(QTextCursor.MoveOperation.Start)
