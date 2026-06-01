"""
Code Overlay — Navigateur de fichiers C
========================================
Raccourcis :
  ↑            Afficher l'overlay
  Ctrl+Alt+↓   Cacher l'overlay
  →            Fichier suivant
  ²            Quitter le programme

Dépendances : pip install PySide6
Plateforme  : Windows uniquement (RegisterHotKey)

Architecture :
  main.py      — point d'entrée, pont thread-safe (Bridge)
  engine.py    — scan et navigation dans les fichiers .c (sans UI)
  hotkeys.py   — raccourcis globaux via Win32 RegisterHotKey
  highlight.py — coloration syntaxique C (QSyntaxHighlighter)
  window.py    — fenêtre overlay PySide6
"""
from __future__ import annotations

import ctypes
import os
import sys

# ── DPI awareness avant tout import Qt ───────────────────────────────────────
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)  # PROCESS_PER_MONITOR_DPI_AWARE
except OSError:
    pass  # Windows < 8.1 : SetProcessDPIAware() déjà géré par le manifest

from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QApplication

from engine import FileEngine
from hotkeys import HotkeyManager
from window import OverlayWindow

WORKSPACE = os.path.dirname(os.path.abspath(__file__))

# IDs des raccourcis (valeurs arbitraires > 0, uniques dans le processus)
_HK_SHOW = 1
_HK_HIDE = 2
_HK_NEXT = 3
_HK_PREV = 4
_HK_QUIT = 5


class _Bridge(QObject):
    """
    Pont thread-safe entre HotkeyManager (thread dédié) et OverlayWindow
    (thread Qt principal).

    Principe : signal émis depuis un thread non-Qt → Qt détecte le changement
    de thread et utilise automatiquement une QueuedConnection, ce qui poste
    l'appel de slot dans la boucle d'événements du thread principal.
    Aucun mutex explicite nécessaire.
    """

    sig_show = Signal()
    sig_hide = Signal()
    sig_next = Signal()
    sig_prev = Signal()
    sig_quit = Signal()


def main() -> None:
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    engine = FileEngine(WORKSPACE)
    window = OverlayWindow(engine)

    bridge = _Bridge()
    bridge.sig_show.connect(window.show_overlay)
    bridge.sig_hide.connect(window.hide_overlay)
    bridge.sig_next.connect(window.next_file)
    bridge.sig_prev.connect(window.prev_file)
    bridge.sig_quit.connect(app.quit)

    hk = HotkeyManager()
    hk.register(_HK_SHOW, 'up',             bridge.sig_show.emit)
    hk.register(_HK_HIDE, 'ctrl+alt+down',  bridge.sig_hide.emit)
    hk.register(_HK_NEXT, 'right',           bridge.sig_next.emit)
    hk.register(_HK_PREV, 'left',            bridge.sig_prev.emit)
    hk.register(_HK_QUIT, '²',               bridge.sig_quit.emit)
    hk.start()

    print(f"Overlay prêt — {engine.count} fichier(s) chargé(s)")
    print("↑ Afficher  |  Ctrl+Alt+↓ Cacher  |  ← → Naviguer  |  ² Quitter")
    print("Ctrl+C dans ce terminal pour quitter")

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
