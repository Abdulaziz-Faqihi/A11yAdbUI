"""Theme manager for applying themes dynamically to the Qt application."""

from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication

from a11yadbui.core.enums.settings_enums import ThemeMode
from a11yadbui.presentation.theme.stylesheet_builder import build_stylesheet
from a11yadbui.presentation.theme.theme_tokens import ThemeTokens, get_theme_tokens


def create_palette(tokens: ThemeTokens) -> QPalette:
    """Build a QPalette matching the semantic theme tokens."""
    palette = QPalette()

    # Active and Inactive roles
    palette.setColor(QPalette.ColorRole.Window, QColor(tokens.window_bg))
    palette.setColor(QPalette.ColorRole.WindowText, QColor(tokens.text_primary))
    palette.setColor(QPalette.ColorRole.Base, QColor(tokens.surface_bg))
    palette.setColor(QPalette.ColorRole.AlternateBase, QColor(tokens.table_alt_bg))
    palette.setColor(QPalette.ColorRole.ToolTipBase, QColor(tokens.surface_bg))
    palette.setColor(QPalette.ColorRole.ToolTipText, QColor(tokens.text_primary))
    palette.setColor(QPalette.ColorRole.Text, QColor(tokens.text_primary))
    palette.setColor(QPalette.ColorRole.Button, QColor(tokens.button_bg))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor(tokens.button_text))
    palette.setColor(QPalette.ColorRole.Highlight, QColor(tokens.table_selected_bg))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor(tokens.table_selected_text))
    palette.setColor(QPalette.ColorRole.BrightText, QColor(tokens.focus_border_color))
    palette.setColor(QPalette.ColorRole.Link, QColor(tokens.primary_color))
    palette.setColor(QPalette.ColorRole.LinkVisited, QColor(tokens.primary_hover))

    # Disabled group roles
    palette.setColor(
        QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, QColor(tokens.disabled_text)
    )
    palette.setColor(
        QPalette.ColorGroup.Disabled, QPalette.ColorRole.Text, QColor(tokens.disabled_text)
    )
    palette.setColor(
        QPalette.ColorGroup.Disabled, QPalette.ColorRole.ButtonText, QColor(tokens.disabled_text)
    )
    palette.setColor(
        QPalette.ColorGroup.Disabled, QPalette.ColorRole.Button, QColor(tokens.disabled_bg)
    )
    palette.setColor(
        QPalette.ColorGroup.Disabled, QPalette.ColorRole.Base, QColor(tokens.disabled_bg)
    )

    return palette


def apply_theme(theme: ThemeMode | str, qapp: QApplication | None = None) -> ThemeTokens:
    """Apply the chosen theme stylesheet and palette to the running application.

    Returns the active ThemeTokens instance.
    """
    tokens = get_theme_tokens(theme)
    stylesheet = build_stylesheet(tokens)
    palette = create_palette(tokens)

    app = qapp or QApplication.instance()
    if app is not None and isinstance(app, QApplication):
        app.setPalette(palette)
        app.setStyleSheet(stylesheet)

    return tokens
