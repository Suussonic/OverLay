"""
Coloration syntaxique C pour QPlainTextEdit.

Gère :
  - mots-clés, nombres, chaînes, caractères littéraux
  - directives préprocesseur (#include, #define…)
  - commentaires mono-ligne (//)
  - commentaires multi-lignes (/* … */) avec suivi d'état inter-blocs
"""
from __future__ import annotations

from PySide6.QtCore import QRegularExpression
from PySide6.QtGui import QColor, QSyntaxHighlighter, QTextCharFormat


def _fmt(color: str) -> QTextCharFormat:
    f = QTextCharFormat()
    f.setForeground(QColor(color))
    return f


# ── Formats ───────────────────────────────────────────────────────────────────
_COMMENT_FMT = _fmt("#6a9955")

# ── Règles mono-lignes (appliquées dans l'ordre, la suivante peut écraser) ────
_RULES: list[tuple[QRegularExpression, QTextCharFormat]] = [
    # Nombres : hex, float/exp, entiers avec suffixe (u, l, f…)
    (
        QRegularExpression(
            r"\b(?:0[xX][\da-fA-F]+|\d+\.?\d*(?:[eE][+-]?\d+)?[fFlLuU]*)\b"
        ),
        _fmt("#b5cea8"),
    ),
    # Mots-clés C89/C99/C11
    (
        QRegularExpression(
            r"\b(?:auto|break|case|char|const|continue|default|do|double|else|enum|"
            r"extern|float|for|goto|if|inline|int|long|NULL|register|restrict|return|"
            r"short|signed|sizeof|static|struct|switch|typedef|union|unsigned|void|"
            r"volatile|while|true|false)\b"
        ),
        _fmt("#569cd6"),
    ),
    # Chaînes de caractères (avec séquences d'échappement)
    (QRegularExpression(r'"(?:[^"\\]|\\.)*"'), _fmt("#ce9178")),
    # Caractères littéraux
    (QRegularExpression(r"'(?:[^'\\]|\\.)'"), _fmt("#ce9178")),
    # Directives préprocesseur (en début de ligne)
    (QRegularExpression(r"^\s*#[^\n]*"), _fmt("#c586c0")),
    # Commentaires mono-ligne // (appliqué en dernier pour écraser les faux positifs)
    (QRegularExpression(r"//[^\n]*"), _COMMENT_FMT),
]

# ── Commentaires multi-lignes ─────────────────────────────────────────────────
_BLOCK_START = QRegularExpression(r"/\*")
_BLOCK_END   = QRegularExpression(r"\*/")
_IN_COMMENT  = 1   # valeur du blockState quand on est à l'intérieur d'un /* */


class CSyntaxHighlighter(QSyntaxHighlighter):
    """QSyntaxHighlighter pour le langage C."""

    def highlightBlock(self, text: str) -> None:
        # ── 1. Règles mono-lignes ─────────────────────────────────────────────
        for regex, fmt in _RULES:
            it = regex.globalMatch(text)
            while it.hasNext():
                m = it.next()
                self.setFormat(m.capturedStart(), m.capturedLength(), fmt)

        # ── 2. Commentaires /* … */ (multi-lignes) ────────────────────────────
        # Le formatage /* */ est appliqué APRÈS les règles mono-lignes pour
        # écraser tout formatage incorrect à l'intérieur d'un bloc commentaire.
        self.setCurrentBlockState(0)

        if self.previousBlockState() == _IN_COMMENT:
            # Le bloc précédent était dans un commentaire : on cherche la fermeture
            m_end = _BLOCK_END.match(text, 0)
            if not m_end.hasMatch():
                # Toute la ligne est un commentaire
                self.setCurrentBlockState(_IN_COMMENT)
                self.setFormat(0, len(text), _COMMENT_FMT)
                return
            end = m_end.capturedStart() + m_end.capturedLength()
            self.setFormat(0, end, _COMMENT_FMT)
            pos = end
        else:
            pos = 0

        # Cherche de nouveaux /* à partir de pos
        while pos < len(text):
            m_start = _BLOCK_START.match(text, pos)
            if not m_start.hasMatch():
                break
            start = m_start.capturedStart()
            m_end = _BLOCK_END.match(text, start + 2)
            if not m_end.hasMatch():
                # Commentaire non fermé : continue sur les prochains blocs
                self.setCurrentBlockState(_IN_COMMENT)
                self.setFormat(start, len(text) - start, _COMMENT_FMT)
                break
            end = m_end.capturedStart() + m_end.capturedLength()
            self.setFormat(start, end - start, _COMMENT_FMT)
            pos = end
