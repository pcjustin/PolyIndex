"""Command-line interface for PolyIndex."""

import argparse
import sys
from pathlib import Path
from typing import Optional

from polyindex.scanner import discover_files
from polyindex.playlist import create_playlist
from polyindex.output import (
    write_stdout,
    write_file,
    generate_multi_playlists,
    make_relative_to_output,
)


def create_parser() -> argparse.ArgumentParser:
    """Create command line argument parser."""
    parser = argparse.ArgumentParser(
        prog="polyindex",
        description="Generate m3u playlists from audio file directories.",
    )
    parser.add_argument(
        "root",
        help="Root directory to scan for audio files",
    )
    parser.add_argument(
        "-o",
        "--output",
        help=(
            "Output file or directory. If directory, generates "
            "one playlist per subdirectory. If file, generates "
            "single playlist. If omitted, prints to stdout."
        ),
    )
    return parser


def main(argv: Optional[list] = None) -> int:
    """Main entry point.

    Args:
        argv: Command line arguments (defaults to sys.argv[1:])

    Returns:
        Exit code (0 for success, non-zero for error)
    """
    parser = create_parser()
    args = parser.parse_args(argv)

    try:
        # Scan directory for audio files
        paths = discover_files(args.root)

        # Output playlist(s)
        if args.output:
            output_path = Path(args.output)
            if output_path.is_dir():
                # Multi-playlist mode
                generate_multi_playlists(args.output, args.root, paths)
            else:
                # Single file mode
                # Ensure paths are relative to the output playlist file location
                # The playlist file sits in 'output_path.parent'
                output_dir = str(output_path.parent)
                transformed_paths = [
                    make_relative_to_output(p, args.root, output_dir)
                    for p in paths
                ]
                playlist = create_playlist(transformed_paths)
                write_file(args.output, playlist)
        else:
            # Stdout mode
            playlist = create_playlist(paths)
            write_stdout(playlist)

        return 0

    except FileNotFoundError as e:
        sys.stderr.write(f"Error: {e}\n")
        return 1
    except NotADirectoryError as e:
        sys.stderr.write(f"Error: {e}\n")
        return 1
    except PermissionError as e:
        sys.stderr.write(f"Error: {e}\n")
        return 1
    except IOError as e:
        sys.stderr.write(f"Error: {e}\n")
        return 1
    except Exception as e:
        sys.stderr.write(f"Unexpected error: {e}\n")
        return 1


if __name__ == "__main__":
    sys.exit(main())
