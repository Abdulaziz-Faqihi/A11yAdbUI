"""Update information domain model."""

from dataclasses import dataclass


@dataclass(frozen=True)
class UpdateInfo:
    """Represents release details and download payload for a software update."""

    version: str
    release_notes: str
    download_url: str
    expected_hash: str = ""
    release_date: str = ""
