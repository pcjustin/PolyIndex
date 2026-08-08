"""Audio metadata reading."""

from pathlib import Path
from typing import Optional

import mutagen


def read_album(file_path: Path) -> Optional[str]:
    """Read the album tag from an audio file.

    Args:
        file_path: Absolute path to the audio file

    Returns:
        Album name, or None if unreadable or the tag is absent
    """
    try:
        audio = mutagen.File(file_path, easy=True)
    except Exception:
        return None

    if audio is None or not audio.tags:
        return None

    album = audio.tags.get("album")
    if not album:
        return None
    return str(album[0])
