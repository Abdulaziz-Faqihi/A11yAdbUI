"""Language discovery and fallback resolution service."""

import json
import logging
import sys
from pathlib import Path

from a11yadbui.core.models.language import LanguageInfo

logger = logging.getLogger(__name__)

DEFAULT_LANGUAGE = LanguageInfo(code="en", name="English", native_name="English")


class LanguageService:
    """Discovers available language packages from the filesystem and handles fallbacks."""

    def __init__(self, languages_dir: Path | None = None) -> None:
        self._custom_dir = languages_dir

    def get_languages_directory(self) -> Path:
        """Resolve the active languages directory across development and frozen environments."""
        if self._custom_dir is not None:
            return self._custom_dir

        # When running in a frozen standalone package (cx_Freeze / PyInstaller)
        if getattr(sys, "frozen", False):
            candidate = Path(sys.executable).parent / "languages"
            if candidate.is_dir():
                return candidate

        # In development layout: repository root / languages
        repo_root = Path(__file__).resolve().parents[4]
        candidate = repo_root / "languages"
        if candidate.is_dir():
            return candidate

        # Fallback to current working directory
        return Path("languages")

    def discover_languages(self, target_dir: Path | None = None) -> list[LanguageInfo]:
        """Scan the target directory for valid language packages.

        Returns a list of discovered LanguageInfo objects. If no valid packages are found
        or the directory is missing, returns a list containing the built-in English fallback.
        """
        directory = target_dir if target_dir is not None else self.get_languages_directory()

        if not directory.is_dir():
            logger.debug("Languages directory '%s' not found. Using default language.", directory)
            return [DEFAULT_LANGUAGE]

        discovered: list[LanguageInfo] = []
        try:
            entries = sorted(directory.iterdir(), key=lambda p: p.name.lower())
        except OSError as e:
            logger.warning("Error reading languages directory '%s': %s", directory, e)
            return [DEFAULT_LANGUAGE]

        for entry in entries:
            if not entry.is_dir():
                continue

            metadata_file = entry / "language.json"
            if not metadata_file.is_file():
                continue

            try:
                content = metadata_file.read_text(encoding="utf-8")
                data = json.loads(content)
                if not isinstance(data, dict):
                    logger.warning(
                        "Invalid language metadata in '%s': not a JSON object",
                        metadata_file,
                    )
                    continue

                code = str(data.get("code", "")).strip().lower()
                name = str(data.get("name", "")).strip()
                native_name = str(data.get("native_name", "")).strip() or name

                if not code or not name:
                    logger.warning(
                        "Language metadata in '%s' missing required 'code' or 'name'",
                        metadata_file,
                    )
                    continue

                discovered.append(
                    LanguageInfo(
                        code=code,
                        name=name,
                        native_name=native_name,
                        path=entry,
                    )
                )
            except (OSError, json.JSONDecodeError) as e:
                logger.warning("Failed to parse language metadata '%s': %s", metadata_file, e)
                continue

        if not discovered:
            logger.debug(
                "No valid language packages found in '%s'. Using default language.",
                directory,
            )
            return [DEFAULT_LANGUAGE]

        return discovered

    def resolve_effective_language(
        self,
        saved_code: str,
        available: list[LanguageInfo] | None = None,
    ) -> LanguageInfo:
        """Resolve a requested language code against available languages with multi-stage fallback.

        Resolution order:
        1. If saved_code matches an available language, use it.
        2. Fall back to English ('en') if present among available languages.
        3. Fall back to the first available language package.
        4. Fall back to built-in DEFAULT_LANGUAGE.
        """
        langs = available if available is not None else self.discover_languages()
        normalized = (saved_code or "").strip().lower()

        # 1. Exact match among available
        for lang in langs:
            if lang.code.lower() == normalized:
                return lang

        # 2. English fallback from available
        for lang in langs:
            if lang.code.lower() == "en":
                return lang

        # 3. First available language
        if langs:
            return langs[0]

        # 4. Built-in default
        return DEFAULT_LANGUAGE

    def load_language(self, code: str) -> None:
        """Load and activate translations for the given language code."""
        from a11yadbui.localization import set_language

        set_language(code, self.get_languages_directory())
