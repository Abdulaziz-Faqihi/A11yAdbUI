"""Unit tests for the centralized theme system."""

from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication, QPushButton, QTableWidget

from a11yadbui.core.enums.settings_enums import ThemeMode
from a11yadbui.presentation.theme import (
    DARK_THEME_TOKENS,
    HIGH_CONTRAST_THEME_TOKENS,
    LIGHT_THEME_TOKENS,
    ThemeTokens,
    apply_theme,
    build_stylesheet,
    create_palette,
    get_theme_tokens,
)


def _get_qapp() -> QApplication:
    app = QApplication.instance()
    if app is None:
        return QApplication([])
    assert isinstance(app, QApplication)
    return app


def test_theme_tokens_definition() -> None:
    """Validate light, dark, and high contrast theme tokens have valid semantic values."""
    for tokens in (LIGHT_THEME_TOKENS, DARK_THEME_TOKENS, HIGH_CONTRAST_THEME_TOKENS):
        assert isinstance(tokens, ThemeTokens)
        assert tokens.name in ("Light", "Dark", "High Contrast")
        assert tokens.window_bg.startswith("#")
        assert tokens.surface_bg.startswith("#")
        assert tokens.text_primary.startswith("#")
        assert tokens.focus_border_color.startswith("#")
        assert tokens.primary_color.startswith("#")
        assert tokens.table_selected_bg.startswith("#")
        assert tokens.table_selected_text.startswith("#")
        assert tokens.button_bg.startswith("#")
        assert tokens.button_text.startswith("#")
        assert tokens.menu_bg.startswith("#")
        assert tokens.menu_selected_bg.startswith("#")
        assert tokens.scrollbar_bg.startswith("#")


def test_get_theme_tokens_resolution() -> None:
    """Verify get_theme_tokens correctly resolves enums, strings, and fallback defaults."""
    assert get_theme_tokens(ThemeMode.LIGHT) == LIGHT_THEME_TOKENS
    assert get_theme_tokens(ThemeMode.DARK) == DARK_THEME_TOKENS
    assert get_theme_tokens(ThemeMode.HIGH_CONTRAST) == HIGH_CONTRAST_THEME_TOKENS
    assert get_theme_tokens(ThemeMode.SYSTEM) == LIGHT_THEME_TOKENS

    # String inputs
    assert get_theme_tokens("light") == LIGHT_THEME_TOKENS
    assert get_theme_tokens("dark") == DARK_THEME_TOKENS
    assert get_theme_tokens("high_contrast") == HIGH_CONTRAST_THEME_TOKENS
    assert get_theme_tokens("system") == LIGHT_THEME_TOKENS
    assert get_theme_tokens("unknown_theme") == LIGHT_THEME_TOKENS


def test_high_contrast_accessibility_tokens() -> None:
    """High contrast theme must provide maximum contrast, yellow focus, and yellow selection."""
    hc = HIGH_CONTRAST_THEME_TOKENS
    assert hc.window_bg == "#000000"
    assert hc.surface_bg == "#000000"
    assert hc.text_primary == "#ffffff"
    assert hc.border_color == "#ffffff"
    assert hc.border_width == "2px"
    assert hc.focus_border_color == "#ffff00"  # Bright yellow focus ring
    assert hc.focus_border_width == "3px"  # Thick focus border for low vision
    assert hc.table_selected_bg == "#ffff00"  # Yellow selection
    assert hc.table_selected_text == "#000000"  # Black text on yellow
    assert hc.menu_selected_bg == "#ffff00"
    assert hc.menu_selected_text == "#000000"


def test_build_stylesheet_contains_essential_selectors() -> None:
    """Verify stylesheet generator emits styling rules for all required Qt controls."""
    for tokens in (LIGHT_THEME_TOKENS, DARK_THEME_TOKENS, HIGH_CONTRAST_THEME_TOKENS):
        qss = build_stylesheet(tokens)
        assert isinstance(qss, str)
        assert len(qss) > 500

        # Essential widget selectors
        assert "QWidget" in qss
        assert "QMainWindow" in qss
        assert "QGroupBox" in qss
        assert "QPushButton" in qss
        assert "QPushButton:focus" in qss
        assert "QLineEdit" in qss
        assert "QLineEdit:focus" in qss
        assert "QComboBox" in qss
        assert "QCheckBox" in qss
        assert "QRadioButton" in qss
        assert "QTableWidget" in qss
        assert "QTableWidget:focus" in qss
        assert "QHeaderView::section" in qss
        assert "QTabWidget::pane" in qss
        assert "QTabBar::tab" in qss
        assert "QTabBar::tab:selected" in qss
        assert "QMenu" in qss
        assert "QMenu::item:selected" in qss
        assert "QScrollBar:vertical" in qss
        assert "QStatusBar" in qss
        assert "QProgressBar" in qss

        # Token color presence
        assert tokens.window_bg in qss
        assert tokens.text_primary in qss
        assert tokens.focus_border_color in qss


def test_create_palette() -> None:
    """Verify create_palette populates correct QPalette ColorRoles."""
    tokens = DARK_THEME_TOKENS
    palette = create_palette(tokens)

    assert isinstance(palette, QPalette)
    assert palette.color(QPalette.ColorRole.Window) == QColor(tokens.window_bg)
    assert palette.color(QPalette.ColorRole.WindowText) == QColor(tokens.text_primary)
    assert palette.color(QPalette.ColorRole.Base) == QColor(tokens.surface_bg)
    assert palette.color(QPalette.ColorRole.Highlight) == QColor(tokens.table_selected_bg)
    assert palette.color(QPalette.ColorRole.HighlightedText) == QColor(tokens.table_selected_text)
    assert palette.color(QPalette.ColorRole.Button) == QColor(tokens.button_bg)
    assert palette.color(QPalette.ColorRole.ButtonText) == QColor(tokens.button_text)
    assert palette.color(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Text) == QColor(
        tokens.disabled_text
    )


def test_apply_theme_switches_qapplication_style() -> None:
    """Dynamic theme switching updates QApplication stylesheet and palette in place."""
    qapp = _get_qapp()

    # 1. Apply Dark theme
    tokens_dark = apply_theme(ThemeMode.DARK, qapp)
    assert tokens_dark == DARK_THEME_TOKENS
    assert tokens_dark.window_bg in qapp.styleSheet()
    assert qapp.palette().color(QPalette.ColorRole.Window) == QColor(tokens_dark.window_bg)

    # 2. Switch to High Contrast theme
    tokens_hc = apply_theme(ThemeMode.HIGH_CONTRAST, qapp)
    assert tokens_hc == HIGH_CONTRAST_THEME_TOKENS
    assert "#ffff00" in qapp.styleSheet()
    assert qapp.palette().color(QPalette.ColorRole.Highlight) == QColor("#ffff00")
    assert qapp.palette().color(QPalette.ColorRole.HighlightedText) == QColor("#000000")

    # 3. Switch to Light theme
    tokens_light = apply_theme(ThemeMode.LIGHT, qapp)
    assert tokens_light == LIGHT_THEME_TOKENS
    assert tokens_light.window_bg in qapp.styleSheet()

    # Create dummy widgets to verify they can render without errors under the theme
    btn = QPushButton("Test Button")
    table = QTableWidget(3, 3)
    btn.show()
    table.show()
    qapp.processEvents()
    btn.close()
    table.close()
