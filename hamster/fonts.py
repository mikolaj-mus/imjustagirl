"""The app's cosy fonts, chosen in one place. The first choices are built into
macOS; the Windows look-alikes come next, then plain fallbacks."""
from PySide6.QtGui import QFont

TITLE = "Arial Rounded MT Bold"        # launcher titles and buttons (only comes in bold)
BODY = "Hiragino Maru Gothic ProN"     # soft rounded text for everything else
SPEECH = "Chalkboard SE"               # the hamster's hand-lettered speech clouds

# per family: what to use where it is missing (Windows first, then anything)
FALLBACKS = {
    TITLE: ["Segoe UI Black", "Avenir Next", "Helvetica"],
    BODY: ["Segoe UI", "Avenir Next", "Helvetica"],
    SPEECH: ["Comic Sans MS", "Avenir Next", "Helvetica"],
}


def _families(family):
    return [family] + FALLBACKS.get(family, ["Segoe UI", "Avenir Next", "Helvetica"])


def font(family, size, weight=QFont.Normal):
    f = QFont()
    f.setFamilies(_families(family))
    f.setPointSizeF(size)
    f.setWeight(weight)
    return f


def css(family):
    """A font-family value for Qt style sheets, with the fallbacks."""
    return ", ".join(f'"{name}"' for name in _families(family))
