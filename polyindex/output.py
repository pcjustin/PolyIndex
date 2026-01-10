"""Output formatting and file writing."""

import sys
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, TextIO

from polyindex.playlist import Playlist, create_playlist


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


def _group_by_top_level(paths: List[str]) -> Dict[str, List[str]]:
    """Group paths by their top-level directory.

    Args:
        paths: List of relative paths from scanner

    Returns:
        Dict mapping top-level directory name to list of paths
    """
    groups: Dict[str, List[str]] = defaultdict(list)
    for path_str in paths:
        parts = Path(path_str).parts
        if len(parts) >= 1:
            top_level = parts[0]
            groups[top_level].append(path_str)
    return dict(groups)


def _make_relative_to_output(
    file_path: str, scan_root: str, output_dir: str
) -> str:
    """Transform path to be relative to output directory.

    Args:
        file_path: Path relative to scan_root (e.g., "subdir/file.mp3")
        scan_root: Absolute path to scan root (e.g., "/Volumes/SD/MUSIC")
        output_dir: Absolute path to output directory (e.g., "/Volumes/SD")

    Returns:
        Path relative to output_dir (e.g., "MUSIC/subdir/file.mp3")
    """
    scan_root_path = Path(scan_root).resolve()
    output_dir_path = Path(output_dir).resolve()

    # Construct absolute path
    absolute_file_path = scan_root_path / file_path

    # Make it relative to output directory
    try:
        relative_path = absolute_file_path.relative_to(output_dir_path)
        return relative_path.as_posix()
    except ValueError:
        # scan_root is not under output_dir, use absolute path
        return absolute_file_path.as_posix()


def generate_multi_playlists(
    output_dir: str, scan_root: str, all_paths: List[str]
) -> None:
    """Generate separate .m3u files for each top-level subdirectory.

    Args:
        output_dir: Directory where .m3u files should be written
        scan_root: Original scan root directory
        all_paths: All discovered audio file paths (relative to scan_root)

    Raises:
        FileNotFoundError: If output directory doesn't exist
        NotADirectoryError: If output path is not a directory
        IOError: If file writing fails
    """
    output_path = Path(output_dir)

    # Validate output directory
    if not output_path.exists():
        msg = f"Output directory does not exist: {output_dir}"
        raise FileNotFoundError(msg)
    if not output_path.is_dir():
        msg = f"Output path is not a directory: {output_dir}"
        raise NotADirectoryError(msg)

    # Group files by top-level directory
    groups = _group_by_top_level(all_paths)

    if not groups:
        sys.stderr.write(f"Warning: No subdirectories found in {scan_root}\n")
        return

    # Generate playlist for each group
    for top_level_dir, paths in sorted(groups.items()):
        # Transform paths to be relative to output directory
        transformed_paths = [
            _make_relative_to_output(p, scan_root, output_dir)
            for p in paths
        ]

        # Create playlist
        playlist = create_playlist(transformed_paths)

        # Determine output filename
        output_file = output_path / f"{top_level_dir}.m3u"

        # Write playlist (reuse existing write_file function)
        write_file(str(output_file), playlist)
