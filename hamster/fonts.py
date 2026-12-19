"""The app's cosy fonts, all built into macOS, chosen in one place."""
from PySide6.QtGui import QFont

TITLE = "Arial Rounded MT Bold"        # launcher titles and buttons (only comes in bold)
BODY = "Hiragino Maru Gothic ProN"     # soft rounded text for everything else
SPEECH = "Chalkboard SE"               # the hamster's hand-lettered speech clouds
FALLBACK = ["Avenir Next", "Helvetica"]


def font(family, size, weight=QFont.Normal):
    f = QFont()
    f.setFamilies([family] + FALLBACK)
    f.setPointSizeF(size)
    f.setWeight(weight)
    return f


def css(family):
    """A font-family value for Qt style sheets, with the fallbacks."""
    return ", ".join(f'"{name}"' for name in [family] + FALLBACK)
