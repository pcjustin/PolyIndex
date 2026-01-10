"""Playlist generation and structure."""

from typing import List


class Playlist:
    """Represents a .m3u playlist with relative paths."""

    def __init__(self, paths: List[str]) -> None:
        """Initialize a playlist with a list of file paths.

        Args:
            paths: List of relative paths (should use forward slashes)
        """
        self.paths = paths

    def to_m3u_string(self) -> str:
        """Generate the playlist as an m3u format string.

        Returns:
            String representation of playlist (one path per line)
        """
        return "\n".join(self.paths)


def create_playlist(paths: List[str]) -> Playlist:
    """Create a playlist from a list of relative paths.

    Args:
        paths: List of relative paths (should use forward slashes)

    Returns:
        Playlist object
    """
    return Playlist(paths)
