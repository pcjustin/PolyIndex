"""Directory scanning and audio file discovery."""

import re
import unicodedata
from pathlib import Path
from typing import List, Union


AUDIO_EXTENSIONS = {
    ".mp3",
    ".flac",
    ".wav",
    ".ogg",
    ".m4a",
    ".opus",
    ".aac",
    ".dsf",
}


def is_audio_file(path: Path) -> bool:
    """Check if a file is an audio file based on extension.

    Args:
        path: Path object to check

    Returns:
        True if file has a recognized audio extension (case-insensitive)
    """
    return path.suffix.lower() in AUDIO_EXTENSIONS


def natural_sort_key(s: str) -> List[Union[str, int]]:
    """Generate a key for natural sorting.

    Splits string into a list of strings and integers.
    e.g., "file10.mp3" -> ["file", 10, ".mp3"]

    Args:
        s: String to generate key for

    Returns:
        List of strings and integers
    """
    return [
        int(text) if text.isdigit() else text.lower()
        for text in re.split(r"(\d+)", s)
    ]


def discover_files(root_path: str) -> List[str]:
    """Recursively discover all audio files in a directory tree.

    Scans the directory tree from root_path, finding all audio files
    and returning them as sorted relative paths using forward slashes.
    Uses natural sorting (e.g. 1.mp3, 2.mp3, 10.mp3).
    Normalizes all paths to NFC (composed) form for better compatibility.

    Args:
        root_path: Root directory path to scan (must exist and be readable)

    Returns:
        Sorted list of relative paths (as strings with forward slashes)

    Raises:
        FileNotFoundError: If root_path does not exist
        PermissionError: If root_path is not readable
        NotADirectoryError: If root_path is not a directory
    """
    root = Path(root_path)

    # Validate root directory
    if not root.exists():
        raise FileNotFoundError(f"Directory not found: {root_path}")
    if not root.is_dir():
        raise NotADirectoryError(f"Not a directory: {root_path}")
    if not root.stat().st_mode & 0o400:  # Check read permission
        msg = f"Permission denied reading directory: {root_path}"
        raise PermissionError(msg)

    # Discover all audio files
    audio_files = []
    for item in root.rglob("*"):
        if (
            item.is_file()
            and is_audio_file(item)
            and not item.name.startswith("._")
            and not item.name.startswith(".")
        ):
            # Get relative path and normalize to forward slashes
            rel_path = item.relative_to(root)
            # Convert to POSIX path (forward slashes)
            posix_path = rel_path.as_posix()
            # Normalize to NFC
            nfc_path = unicodedata.normalize("NFC", posix_path)
            audio_files.append(nfc_path)

    # Sort using natural sort key
    return sorted(audio_files, key=natural_sort_key)
