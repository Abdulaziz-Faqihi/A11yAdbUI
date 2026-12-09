"""Unit tests for documentation viewer helper."""

from pathlib import Path

from a11yadbui.presentation.helpers.doc_viewer import get_docs_directory, open_documentation


def test_get_docs_directory() -> None:
    docs_dir = get_docs_directory()
    assert isinstance(docs_dir, Path)
    # The docs directory must exist and contain generated html files
    assert docs_dir.is_dir()
    assert (docs_dir / "user_guide_en.html").exists()
    assert (docs_dir / "user_guide_ar.html").exists()
    assert (docs_dir / "whats_new_en.html").exists()
    assert (docs_dir / "whats_new_ar.html").exists()


def test_open_documentation_missing() -> None:
    # Non-existent doc type should return False without raising an error
    result = open_documentation("non_existent_doc_type", language="en", parent=None)
    assert result is False
