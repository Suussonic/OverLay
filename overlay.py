"""
Code Overlay — point d'entrée de compatibilité.

Le code a été refactorisé dans plusieurs modules :
  main.py      — point d'entrée principal   (lancez de préférence : python main.py)
  engine.py    — scan et navigation fichiers
  hotkeys.py   — raccourcis Win32 RegisterHotKey (remplace pynput)
  highlight.py — coloration syntaxique C
  window.py    — interface PySide6 (remplace Tkinter)
  app.manifest — manifest Windows (DPI, UAC, compatibilité)

Raccourcis : Ctrl+Alt+↑ ↓ ← →
"""

# Redirige vers le nouveau point d'entrée
from main import main  # noqa: E402

if __name__ == "__main__":
    main()
