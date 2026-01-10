"""Output formatting and file writing."""

import sys
from pathlib import Path
from typing import TextIO

from polyindex.playlist import Playlist


def write_stdout(playlist: Playlist) -> None:
    """Write playlist to standard output.

    Args:
        playlist: Playlist object to write
    """
    output = playlist.to_m3u_string()
    if output:
        sys.stdout.write(output)
        sys.stdout.write("\n")
    else:
        sys.stdout.write("")


def write_file(file_path: str, playlist: Playlist) -> None:
    """Write playlist to a file.

    Writes playlist in UTF-8 encoding to the specified file path.
    Creates or overwrites the file without prompting.

    Args:
        file_path: Path where playlist should be written
        playlist: Playlist object to write

    Raises:
        IOError: If file cannot be written
    """
    try:
        path = Path(file_path)
        output = playlist.to_m3u_string()
        with open(path, "w", encoding="utf-8") as f:
            if output:
                f.write(output)
                f.write("\n")
            else:
                f.write("")
    except IOError as e:
        raise IOError(f"Failed to write playlist to {file_path}: {e}") from e
