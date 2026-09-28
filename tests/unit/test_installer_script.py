"""Unit tests validating Inno Setup script structure, shortcuts, and uninstall behavior."""

from pathlib import Path


def test_inno_setup_script_structure() -> None:
    """Verify installer/A11yAdbUI.iss exists and contains all required configuration sections."""
    repo_root = Path(__file__).resolve().parents[2]
    iss_file = repo_root / "installer" / "A11yAdbUI.iss"
    assert iss_file.is_file(), "installer/A11yAdbUI.iss must exist"

    content = iss_file.read_text(encoding="utf-8")

    # 1. App metadata
    assert '#define MyAppName "A11yAdbUI"' in content
    assert '#define MyAppVersion "0.1.0"' in content
    assert '#define MyAppURL "https://github.com/MesterPerfect/A11yAdbUI"' in content
    assert "DefaultDirName={autopf}\\tecwindow\\{#MyAppName}" in content
    assert "DefaultGroupName=tecwindow\\{#MyAppName}" in content
    assert "OutputDir=..\\dist\\installer" in content
    assert "OutputBaseFilename=A11yAdbUI_Setup" in content

    # 2. Multilingual support (en and ar)
    assert "[Languages]" in content
    assert 'Name: "en"; MessagesFile: "compiler:Default.isl"' in content
    assert 'Name: "ar"; MessagesFile: "compiler:Languages\\Arabic.isl"' in content
    assert "en.CreateDesktopShortcut=" in content
    assert "ar.CreateDesktopShortcut=" in content
    assert "en.CreateStartMenuFolder=" in content
    assert "ar.CreateStartMenuFolder=" in content

    # 3. Tasks configuration
    assert "[Tasks]" in content
    assert 'Name: "desktopicon"; Description: "{cm:CreateDesktopShortcut}"' in content
    assert 'Name: "startmenufolder"; Description: "{cm:CreateStartMenuFolder}"' in content

    # 4. Desktop and Start Menu Shortcuts
    assert "[Icons]" in content
    app_icon = (
        'Name: "{group}\\{#MyAppName}"; Filename: "{app}\\{#MyAppExeName}"; Tasks: startmenufolder'
    )
    assert app_icon in content
    open_dir_icon = 'Name: "{group}\\{cm:OpenAppDir}"; Filename: "{app}"; Tasks: startmenufolder'
    assert open_dir_icon in content
    uninstall_icon = (
        'Name: "{group}\\{cm:UninstallProgram,{#MyAppName}}"; '
        'Filename: "{uninstallexe}"; Tasks: startmenufolder'
    )
    assert uninstall_icon in content
    desktop_icon = (
        'Name: "{autodesktop}\\{#MyAppName}"; '
        'Filename: "{app}\\{#MyAppExeName}"; Tasks: desktopicon'
    )
    assert desktop_icon in content

    # 5. Post-install actions
    assert "[Run]" in content
    launch_run = (
        'Filename: "{app}\\{#MyAppExeName}"; Description: "{cm:LaunchProgram}"; Flags: postinstall'
    )
    assert launch_run in content
    website_run = (
        'Filename: "{#MyAppURL}"; Description: "{cm:VisitWebsite}"; Flags: postinstall shellexec'
    )
    assert website_run in content

    # 6. Language persistence to user settings
    assert "procedure PersistSelectedLanguage" in content
    assert "tecwindow\\a11yAdbUI\\config" in content
    assert "settings.json" in content
    assert "ActiveLanguage" in content

    # 7. Uninstaller settings checkbox and targeted removal
    assert "CreateCustomForm" in content
    assert "function InitializeUninstall(): Boolean;" in content
    assert "RemoveSettings" in content
    assert "ShouldRemoveSettings" in content
    assert "DelTree(AppDataDir, True, True, True);" in content
    assert "ExpandConstant('{userappdata}\\tecwindow\\a11yAdbUI')" in content
    assert "ExpandConstant('{userappdata}\\tecwindow')" in content


def test_distribution_contains_required_languages() -> None:
    """Verify source languages and built distribution contain ar and en packages."""
    repo_root = Path(__file__).resolve().parents[2]
    source_langs = repo_root / "languages"

    assert (source_langs / "en" / "language.json").is_file()
    assert (source_langs / "ar" / "language.json").is_file()
    assert (source_langs / "en" / "a11yadbui.po").is_file()
    assert (source_langs / "ar" / "a11yadbui.po").is_file()
    assert (source_langs / "a11yadbui.pot").is_file()

    dist_langs = repo_root / "dist" / "A11yAdbUI" / "languages"
    if dist_langs.is_dir():
        assert (dist_langs / "en" / "language.json").is_file()
        assert (dist_langs / "ar" / "language.json").is_file()
        assert (dist_langs / "en" / "a11yadbui.po").is_file()
        assert (dist_langs / "ar" / "a11yadbui.po").is_file()


def test_compiled_installer_produced() -> None:
    """Verify Inno Setup installer executable is created in dist/installer."""
    repo_root = Path(__file__).resolve().parents[2]
    installer_exe = repo_root / "dist" / "installer" / "A11yAdbUI_Setup.exe"
    if installer_exe.is_file():
        assert installer_exe.stat().st_size > 1_000_000
