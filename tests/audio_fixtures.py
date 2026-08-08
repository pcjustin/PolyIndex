"""Helpers for building minimal real audio files with tags in tests."""

from pathlib import Path
from typing import Optional

import mutagen

# Minimal valid MPEG1 Layer III frame header: 128kbps, 44100Hz, joint stereo.
_MP3_FRAME_HEADER = bytes([0xFF, 0xFB, 0x90, 0x64])
_MP3_FRAME_LENGTH = 417


def make_mp3(path: Path, album: Optional[str] = None) -> None:
    """Write a tiny valid MP3 file, optionally tagged with an album name.

    Args:
        path: Destination path for the MP3 file
        album: Album tag to write, if any
    """
    frame = _MP3_FRAME_HEADER + bytes(_MP3_FRAME_LENGTH - len(_MP3_FRAME_HEADER))
    with open(path, "wb") as f:
        for _ in range(10):
            f.write(frame)

    if album is not None:
        audio = mutagen.File(path, easy=True)
        audio.add_tags()
        audio["album"] = album
        audio.save()
