"""Output formatting and file writing."""

import re
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, TextIO

from polyindex.metadata import read_album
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


def _sanitize_filename(name: str) -> str:
    """Replace filesystem-unsafe characters in a tag value.

    Args:
        name: Raw string (e.g. an album tag)

    Returns:
        String safe to use as a filename
    """
    return re.sub(r'[\\/:*?"<>|]', "_", name).strip() or "Unknown"


def _group_by_album(paths: List[str], scan_root: str) -> Dict[str, List[str]]:
    """Group paths by album, keeping each top-level directory intact.

    Files sharing a top-level directory always stay together (e.g. a
    multi-disc album's "Disc 1"/"Disc 2" subfolders won't get split up
    just because their tracks carry different album tags). The album
    name for a directory is read from its first file (falling back to
    the directory name), and directories are then merged when they
    share that album name, so the same album split across separate
    top-level directories still lands in one playlist.

    Args:
        paths: List of relative paths from scanner (naturally sorted)
        scan_root: Absolute path to the scan root (used to read tags)

    Returns:
        Dict mapping album (or directory) name to list of paths
    """
    root = Path(scan_root)
    by_directory: Dict[str, List[str]] = defaultdict(list)
    for path_str in paths:
        by_directory[Path(path_str).parts[0]].append(path_str)

    groups: Dict[str, List[str]] = defaultdict(list)
    for directory, dir_paths in by_directory.items():
        album = read_album(root / dir_paths[0]) or directory
        groups[_sanitize_filename(album)].extend(dir_paths)
    return dict(groups)


def make_relative_to_output(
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

    After writing the current set of playlists, deletes any leftover
    .m3u files in output_dir that weren't part of this run (avoids
    orphaned playlists from renamed/removed albums), and deletes a
    stale mpd.db in output_dir, if present, to force MPD-based players
    to fully re-index the library.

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

    # Group files by album tag (falls back to top-level directory)
    groups = _group_by_album(all_paths, scan_root)

    if not groups:
        sys.stderr.write(f"Warning: No subdirectories found in {scan_root}\n")
        return

    # Generate playlist for each group, tracking filenames written so
    # leftover .m3u files (e.g. from a renamed/removed album) can be
    # identified afterward. Deleting old files only after the new ones
    # are written avoids losing playlists if generation fails partway.
    written_names = set()
    for album_name, paths in sorted(groups.items()):
        # Transform paths to be relative to output directory
        transformed_paths = [
            make_relative_to_output(p, scan_root, output_dir)
            for p in paths
        ]

        # Create playlist
        playlist = create_playlist(transformed_paths)

        # Determine output filename
        output_file = output_path / f"{album_name}.m3u"

        # Write playlist (reuse existing write_file function)
        write_file(str(output_file), playlist)
        written_names.add(unicodedata.normalize("NFC", output_file.name))

    # Remove orphaned playlists left over from a previous run. Compare
    # NFC-normalized names since some filesystems (e.g. exFAT via macOS)
    # can present a name in a different Unicode normalization form than
    # it was written with. Snapshot the listing first so we're not
    # mutating the directory while iterating it.
    for old_m3u in list(output_path.glob("*.m3u")):
        if unicodedata.normalize("NFC", old_m3u.name) not in written_names:
            # glob/scandir return decomposed (NFD) names for dakuten filenames on
            # macOS exFAT (fskit); os.unlink rejects the NFD form but accepts the
            # composed (NFC) form, so unlink via the NFC-normalized name.
            (old_m3u.parent / unicodedata.normalize("NFC", old_m3u.name)).unlink()

    # Force a full re-index on players (e.g. Chord Poly's MPD) whose
    # database otherwise goes stale and silently ignores newly added
    # albums even after an in-app "rescan".
    mpd_db_path = output_path / "mpd.db"
    if mpd_db_path.exists():
        mpd_db_path.unlink()
        sys.stderr.write(f"Removed stale {mpd_db_path} to force a full re-index\n")
