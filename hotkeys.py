"""
Gestionnaire de raccourcis via la bibliothèque 'keyboard'.

Contrairement à RegisterHotKey (Win32), les touches NE sont PAS bloquées :
elles continuent d'être transmises aux autres applications après le callback.
Cela permet d'utiliser ←/→ normalement dans un éditeur et que ² soit
toujours écrit, tout en déclenchant les actions de l'overlay.
"""
from __future__ import annotations

from collections.abc import Callable

import keyboard as kb


class HotkeyManager:
    """
    Enregistre des raccourcis globaux et distribue les événements via callbacks.

    Usage :
        hk = HotkeyManager()
        hk.register(1, 'ctrl+alt+up', my_callback)
        hk.start()   # active les raccourcis
    """

    def __init__(self) -> None:
        self._pending: list[tuple[int, str, Callable[[], None]]] = []

    def register(
        self,
        hk_id: int,
        hotkey: str,
        callback: Callable[[], None],
    ) -> None:
        """Déclare un raccourci. Doit être appelé avant start()."""
        self._pending.append((hk_id, hotkey, callback))

    def start(self) -> None:
        """Active tous les raccourcis enregistrés (non-bloquants pour les autres apps)."""
        for _id, hotkey, callback in self._pending:
            try:
                kb.add_hotkey(hotkey, callback, suppress=False)
            except Exception as e:
                print(
                    f"[HotkeyManager] Impossible d'enregistrer '{hotkey}': {e}"
                )
