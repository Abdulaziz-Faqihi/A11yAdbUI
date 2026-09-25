"""Theme token definitions for Light, Dark, and High Contrast themes."""

from dataclasses import dataclass

from a11yadbui.core.enums.settings_enums import ThemeMode


@dataclass(frozen=True)
class ThemeTokens:
    """Semantic tokens defining application colors, borders, and styles."""

    name: str
    mode: ThemeMode

    # Window & Surfaces
    window_bg: str
    surface_bg: str
    surface_variant_bg: str
    dialog_bg: str

    # Text
    text_primary: str
    text_secondary: str
    text_disabled: str

    # Borders
    border_color: str
    border_width: str
    border_radius: str

    # Focus indicators
    focus_border_color: str
    focus_border_width: str
    focus_outline: str

    # Primary & Accent
    primary_color: str
    primary_hover: str
    primary_pressed: str
    primary_text: str

    # Buttons
    button_bg: str
    button_hover_bg: str
    button_pressed_bg: str
    button_text: str
    button_border_color: str

    # Inputs (QLineEdit, QTextEdit, QPlainTextEdit, QSpinBox, QComboBox)
    input_bg: str
    input_text: str
    input_border: str
    input_placeholder: str

    # Tables (QTableWidget, QTableView)
    table_bg: str
    table_alt_bg: str
    table_grid_color: str
    table_text: str
    table_selected_bg: str
    table_selected_text: str
    table_header_bg: str
    table_header_text: str
    table_header_border: str

    # Tabs (QTabWidget, QTabBar)
    tab_bg: str
    tab_selected_bg: str
    tab_hover_bg: str
    tab_text: str
    tab_selected_text: str
    tab_border: str

    # Menus (QMenu, QMenuBar)
    menu_bg: str
    menu_text: str
    menu_border: str
    menu_selected_bg: str
    menu_selected_text: str

    # Scrollbars
    scrollbar_bg: str
    scrollbar_handle_bg: str
    scrollbar_handle_hover: str

    # Status & Feedback
    status_bg: str
    status_text: str
    error_color: str
    warning_color: str
    success_color: str
    info_color: str

    # Disabled States
    disabled_bg: str
    disabled_text: str
    disabled_border: str


LIGHT_THEME_TOKENS = ThemeTokens(
    name="Light",
    mode=ThemeMode.LIGHT,
    # Window & Surfaces
    window_bg="#f5f6f8",
    surface_bg="#ffffff",
    surface_variant_bg="#eef1f5",
    dialog_bg="#ffffff",
    # Text
    text_primary="#1a1a1a",
    text_secondary="#555555",
    text_disabled="#888888",
    # Borders
    border_color="#cccccc",
    border_width="1px",
    border_radius="4px",
    # Focus
    focus_border_color="#0066cc",
    focus_border_width="2px",
    focus_outline="none",
    # Primary & Accent
    primary_color="#0066cc",
    primary_hover="#0052a3",
    primary_pressed="#003d7a",
    primary_text="#ffffff",
    # Buttons
    button_bg="#e6e9ee",
    button_hover_bg="#d8dde4",
    button_pressed_bg="#c7cfd9",
    button_text="#1a1a1a",
    button_border_color="#b0b8c4",
    # Inputs
    input_bg="#ffffff",
    input_text="#1a1a1a",
    input_border="#b0b8c4",
    input_placeholder="#757575",
    # Tables
    table_bg="#ffffff",
    table_alt_bg="#f9fafb",
    table_grid_color="#e0e0e0",
    table_text="#1a1a1a",
    table_selected_bg="#0066cc",
    table_selected_text="#ffffff",
    table_header_bg="#e9ecf0",
    table_header_text="#1a1a1a",
    table_header_border="#cccccc",
    # Tabs
    tab_bg="#e4e7eb",
    tab_selected_bg="#ffffff",
    tab_hover_bg="#eceff3",
    tab_text="#333333",
    tab_selected_text="#0066cc",
    tab_border="#cccccc",
    # Menus
    menu_bg="#ffffff",
    menu_text="#1a1a1a",
    menu_border="#cccccc",
    menu_selected_bg="#0066cc",
    menu_selected_text="#ffffff",
    # Scrollbars
    scrollbar_bg="#f0f0f0",
    scrollbar_handle_bg="#b0b8c4",
    scrollbar_handle_hover="#8e98a5",
    # Status & Feedback
    status_bg="#f0f2f5",
    status_text="#333333",
    error_color="#cc0000",
    warning_color="#b36b00",
    success_color="#008000",
    info_color="#0066cc",
    # Disabled States
    disabled_bg="#e9ecef",
    disabled_text="#888888",
    disabled_border="#d0d5dd",
)


DARK_THEME_TOKENS = ThemeTokens(
    name="Dark",
    mode=ThemeMode.DARK,
    # Window & Surfaces
    window_bg="#1e1e1e",
    surface_bg="#252526",
    surface_variant_bg="#2d2d30",
    dialog_bg="#252526",
    # Text
    text_primary="#f0f0f0",
    text_secondary="#cccccc",
    text_disabled="#777777",
    # Borders
    border_color="#3f3f46",
    border_width="1px",
    border_radius="4px",
    # Focus
    focus_border_color="#3b82f6",
    focus_border_width="2px",
    focus_outline="none",
    # Primary & Accent
    primary_color="#2563eb",
    primary_hover="#1d4ed8",
    primary_pressed="#1e40af",
    primary_text="#ffffff",
    # Buttons
    button_bg="#333338",
    button_hover_bg="#3f3f46",
    button_pressed_bg="#4f4f58",
    button_text="#f0f0f0",
    button_border_color="#52525b",
    # Inputs
    input_bg="#18181b",
    input_text="#f0f0f0",
    input_border="#52525b",
    input_placeholder="#9ca3af",
    # Tables
    table_bg="#18181b",
    table_alt_bg="#202024",
    table_grid_color="#333338",
    table_text="#f0f0f0",
    table_selected_bg="#2563eb",
    table_selected_text="#ffffff",
    table_header_bg="#2d2d30",
    table_header_text="#f0f0f0",
    table_header_border="#3f3f46",
    # Tabs
    tab_bg="#2d2d30",
    tab_selected_bg="#1e1e1e",
    tab_hover_bg="#38383e",
    tab_text="#cccccc",
    tab_selected_text="#60a5fa",
    tab_border="#3f3f46",
    # Menus
    menu_bg="#252526",
    menu_text="#f0f0f0",
    menu_border="#3f3f46",
    menu_selected_bg="#2563eb",
    menu_selected_text="#ffffff",
    # Scrollbars
    scrollbar_bg="#1e1e1e",
    scrollbar_handle_bg="#52525b",
    scrollbar_handle_hover="#71717a",
    # Status & Feedback
    status_bg="#18181b",
    status_text="#cccccc",
    error_color="#f87171",
    warning_color="#fbbf24",
    success_color="#4ade80",
    info_color="#60a5fa",
    # Disabled States
    disabled_bg="#26262b",
    disabled_text="#777777",
    disabled_border="#3f3f46",
)


HIGH_CONTRAST_THEME_TOKENS = ThemeTokens(
    name="High Contrast",
    mode=ThemeMode.HIGH_CONTRAST,
    # Window & Surfaces
    window_bg="#000000",
    surface_bg="#000000",
    surface_variant_bg="#000000",
    dialog_bg="#000000",
    # Text
    text_primary="#ffffff",
    text_secondary="#ffffff",
    text_disabled="#808080",
    # Borders
    border_color="#ffffff",
    border_width="2px",
    border_radius="0px",
    # Focus
    focus_border_color="#ffff00",
    focus_border_width="3px",
    focus_outline="none",
    # Primary & Accent
    primary_color="#000000",
    primary_hover="#ffff00",
    primary_pressed="#ffffff",
    primary_text="#ffffff",
    # Buttons
    button_bg="#000000",
    button_hover_bg="#1a1a1a",
    button_pressed_bg="#333333",
    button_text="#ffffff",
    button_border_color="#ffffff",
    # Inputs
    input_bg="#000000",
    input_text="#ffffff",
    input_border="#ffffff",
    input_placeholder="#ffff00",
    # Tables
    table_bg="#000000",
    table_alt_bg="#0a0a0a",
    table_grid_color="#ffffff",
    table_text="#ffffff",
    table_selected_bg="#ffff00",
    table_selected_text="#000000",
    table_header_bg="#000000",
    table_header_text="#ffffff",
    table_header_border="#ffffff",
    # Tabs
    tab_bg="#000000",
    tab_selected_bg="#000000",
    tab_hover_bg="#1a1a1a",
    tab_text="#ffffff",
    tab_selected_text="#ffff00",
    tab_border="#ffffff",
    # Menus
    menu_bg="#000000",
    menu_text="#ffffff",
    menu_border="#ffffff",
    menu_selected_bg="#ffff00",
    menu_selected_text="#000000",
    # Scrollbars
    scrollbar_bg="#000000",
    scrollbar_handle_bg="#ffffff",
    scrollbar_handle_hover="#ffff00",
    # Status & Feedback
    status_bg="#000000",
    status_text="#ffffff",
    error_color="#ff5555",
    warning_color="#ffff55",
    success_color="#55ff55",
    info_color="#55ffff",
    # Disabled States
    disabled_bg="#000000",
    disabled_text="#808080",
    disabled_border="#808080",
)


def get_theme_tokens(mode: ThemeMode | str) -> ThemeTokens:
    """Retrieve theme tokens for a given ThemeMode or string representation.

    Defaults to LIGHT_THEME_TOKENS if mode is SYSTEM or unrecognized.
    """
    if isinstance(mode, str):
        try:
            mode = ThemeMode(mode.lower())
        except ValueError:
            mode = ThemeMode.SYSTEM

    if mode == ThemeMode.DARK:
        return DARK_THEME_TOKENS
    if mode == ThemeMode.HIGH_CONTRAST:
        return HIGH_CONTRAST_THEME_TOKENS
    # Both SYSTEM and LIGHT resolve to LIGHT_THEME_TOKENS
    return LIGHT_THEME_TOKENS
