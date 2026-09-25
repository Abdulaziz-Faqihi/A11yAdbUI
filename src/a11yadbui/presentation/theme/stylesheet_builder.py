"""Stylesheet builder generating Qt Style Sheets (QSS) from ThemeTokens."""

from a11yadbui.presentation.theme.theme_tokens import ThemeTokens


def build_stylesheet(tokens: ThemeTokens) -> str:
    """Construct a full Qt Style Sheet string matching the provided theme tokens."""
    return f"""
/* === Base Application Styling === */
QWidget {{
    background-color: {tokens.window_bg};
    color: {tokens.text_primary};
    selection-background-color: {tokens.table_selected_bg};
    selection-color: {tokens.table_selected_text};
}}

QMainWindow, QDialog {{
    background-color: {tokens.window_bg};
    color: {tokens.text_primary};
}}

/* === Group Boxes === */
QGroupBox {{
    background-color: {tokens.surface_bg};
    color: {tokens.text_primary};
    border: {tokens.border_width} solid {tokens.border_color};
    border-radius: {tokens.border_radius};
    margin-top: 1.2em;
    padding: 0.8em 0.5em 0.5em 0.5em;
}}

QGroupBox::title {{
    subcontrol-origin: margin;
    subcontrol-position: top left;
    padding: 0 4px;
    color: {tokens.text_primary};
    font-weight: bold;
    background-color: {tokens.surface_bg};
}}

/* === Push Buttons === */
QPushButton {{
    background-color: {tokens.button_bg};
    color: {tokens.button_text};
    border: {tokens.border_width} solid {tokens.button_border_color};
    border-radius: {tokens.border_radius};
    padding: 5px 14px;
    min-height: 24px;
    font-weight: normal;
}}

QPushButton:hover {{
    background-color: {tokens.button_hover_bg};
    border-color: {tokens.primary_hover};
}}

QPushButton:pressed {{
    background-color: {tokens.button_pressed_bg};
}}

QPushButton:focus {{
    border: {tokens.focus_border_width} solid {tokens.focus_border_color};
    outline: none;
}}

QPushButton:disabled {{
    background-color: {tokens.disabled_bg};
    color: {tokens.disabled_text};
    border-color: {tokens.disabled_border};
}}

/* === Input Controls === */
QLineEdit, QTextEdit, QPlainTextEdit, QSpinBox {{
    background-color: {tokens.input_bg};
    color: {tokens.input_text};
    border: {tokens.border_width} solid {tokens.input_border};
    border-radius: {tokens.border_radius};
    padding: 4px 6px;
    selection-background-color: {tokens.table_selected_bg};
    selection-color: {tokens.table_selected_text};
}}

QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus, QSpinBox:focus {{
    border: {tokens.focus_border_width} solid {tokens.focus_border_color};
    outline: none;
}}

QLineEdit:disabled, QTextEdit:disabled, QPlainTextEdit:disabled, QSpinBox:disabled {{
    background-color: {tokens.disabled_bg};
    color: {tokens.disabled_text};
    border-color: {tokens.disabled_border};
}}

/* === Combo Boxes === */
QComboBox {{
    background-color: {tokens.input_bg};
    color: {tokens.input_text};
    border: {tokens.border_width} solid {tokens.input_border};
    border-radius: {tokens.border_radius};
    padding: 4px 8px;
    min-height: 24px;
}}

QComboBox:focus {{
    border: {tokens.focus_border_width} solid {tokens.focus_border_color};
    outline: none;
}}

QComboBox:disabled {{
    background-color: {tokens.disabled_bg};
    color: {tokens.disabled_text};
    border-color: {tokens.disabled_border};
}}

QComboBox::drop-down {{
    subcontrol-origin: padding;
    subcontrol-position: top right;
    width: 20px;
    border-left: {tokens.border_width} solid {tokens.border_color};
}}

QComboBox QAbstractItemView {{
    background-color: {tokens.surface_bg};
    color: {tokens.text_primary};
    selection-background-color: {tokens.table_selected_bg};
    selection-color: {tokens.table_selected_text};
    border: {tokens.border_width} solid {tokens.border_color};
    padding: 2px;
}}

/* === Check Boxes & Radio Buttons === */
QCheckBox, QRadioButton {{
    color: {tokens.text_primary};
    spacing: 6px;
}}

QCheckBox:focus, QRadioButton:focus {{
    outline: {tokens.focus_border_width} solid {tokens.focus_border_color};
}}

QCheckBox:disabled, QRadioButton:disabled {{
    color: {tokens.disabled_text};
}}

QCheckBox::indicator, QRadioButton::indicator {{
    width: 16px;
    height: 16px;
    border: {tokens.border_width} solid {tokens.border_color};
    background-color: {tokens.input_bg};
}}

QRadioButton::indicator {{
    border-radius: 8px;
}}

QCheckBox::indicator:hover, QRadioButton::indicator:hover {{
    border-color: {tokens.focus_border_color};
}}

QCheckBox::indicator:checked, QRadioButton::indicator:checked {{
    background-color: {tokens.primary_color};
    border-color: {tokens.focus_border_color};
}}

/* === Tables & Item Views === */
QTableWidget, QTableView {{
    background-color: {tokens.table_bg};
    alternate-background-color: {tokens.table_alt_bg};
    color: {tokens.table_text};
    gridline-color: {tokens.table_grid_color};
    border: {tokens.border_width} solid {tokens.border_color};
    selection-background-color: {tokens.table_selected_bg};
    selection-color: {tokens.table_selected_text};
}}

QTableWidget:focus, QTableView:focus {{
    border: {tokens.focus_border_width} solid {tokens.focus_border_color};
    outline: none;
}}

QTableWidget::item:selected, QTableView::item:selected {{
    background-color: {tokens.table_selected_bg};
    color: {tokens.table_selected_text};
}}

QHeaderView::section {{
    background-color: {tokens.table_header_bg};
    color: {tokens.table_header_text};
    border: {tokens.border_width} solid {tokens.table_header_border};
    padding: 5px 8px;
    font-weight: bold;
}}

/* === Tab Widget & Tab Bar === */
QTabWidget::pane {{
    border: {tokens.border_width} solid {tokens.tab_border};
    background-color: {tokens.surface_bg};
    top: -1px;
}}

QTabBar::tab {{
    background-color: {tokens.tab_bg};
    color: {tokens.tab_text};
    border: {tokens.border_width} solid {tokens.tab_border};
    border-bottom: none;
    padding: 6px 14px;
    margin-right: 2px;
    border-top-left-radius: {tokens.border_radius};
    border-top-right-radius: {tokens.border_radius};
}}

QTabBar::tab:hover {{
    background-color: {tokens.tab_hover_bg};
}}

QTabBar::tab:selected {{
    background-color: {tokens.tab_selected_bg};
    color: {tokens.tab_selected_text};
    font-weight: bold;
    border-top: 3px solid {tokens.focus_border_color};
}}

QTabBar::tab:focus {{
    outline: {tokens.focus_border_width} solid {tokens.focus_border_color};
}}

/* === Context Menus & Menu Bar === */
QMenuBar {{
    background-color: {tokens.window_bg};
    color: {tokens.text_primary};
    border-bottom: {tokens.border_width} solid {tokens.border_color};
}}

QMenuBar::item:selected {{
    background-color: {tokens.menu_selected_bg};
    color: {tokens.menu_selected_text};
}}

QMenu {{
    background-color: {tokens.menu_bg};
    color: {tokens.menu_text};
    border: {tokens.border_width} solid {tokens.menu_border};
    padding: 4px;
}}

QMenu::item {{
    padding: 6px 24px 6px 20px;
    border: 1px solid transparent;
    border-radius: {tokens.border_radius};
}}

QMenu::item:selected {{
    background-color: {tokens.menu_selected_bg};
    color: {tokens.menu_selected_text};
}}

QMenu::item:disabled {{
    color: {tokens.text_disabled};
}}

QMenu::separator {{
    height: 1px;
    background-color: {tokens.border_color};
    margin: 4px 6px;
}}

/* === Scrollbars === */
QScrollBar:vertical {{
    background: {tokens.scrollbar_bg};
    width: 14px;
    margin: 0px;
    border: {tokens.border_width} solid {tokens.border_color};
}}

QScrollBar::handle:vertical {{
    background: {tokens.scrollbar_handle_bg};
    min-height: 24px;
    border-radius: {tokens.border_radius};
}}

QScrollBar::handle:vertical:hover {{
    background: {tokens.scrollbar_handle_hover};
}}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    background: none;
    height: 0px;
}}

QScrollBar:horizontal {{
    background: {tokens.scrollbar_bg};
    height: 14px;
    margin: 0px;
    border: {tokens.border_width} solid {tokens.border_color};
}}

QScrollBar::handle:horizontal {{
    background: {tokens.scrollbar_handle_bg};
    min-width: 24px;
    border-radius: {tokens.border_radius};
}}

QScrollBar::handle:horizontal:hover {{
    background: {tokens.scrollbar_handle_hover};
}}

QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
    background: none;
    width: 0px;
}}

/* === Status Bar === */
QStatusBar {{
    background-color: {tokens.status_bg};
    color: {tokens.status_text};
    border-top: {tokens.border_width} solid {tokens.border_color};
}}

/* === Labels === */
QLabel {{
    color: {tokens.text_primary};
}}

/* === Progress Bar === */
QProgressBar {{
    border: {tokens.border_width} solid {tokens.border_color};
    border-radius: {tokens.border_radius};
    text-align: center;
    background-color: {tokens.input_bg};
    color: {tokens.text_primary};
}}

QProgressBar::chunk {{
    background-color: {tokens.primary_color};
}}
""".strip()
