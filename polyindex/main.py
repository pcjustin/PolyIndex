"""Command-line interface for PolyIndex."""

import argparse
import sys
from pathlib import Path
from typing import Optional

from polyindex.scanner import discover_files
from polyindex.playlist import create_playlist
from polyindex.output import write_stdout, write_file, generate_multi_playlists


def create_parser() -> argparse.ArgumentParser:
    """Create and configure argument parser.

    Returns:
        Configured ArgumentParser object
    """
    parser = argparse.ArgumentParser(
        prog="polyindex",
        description="Generate .m3u playlists from directory structures",
    )

    parser.add_argument(
        "root",
        help="Root directory to scan for audio files",
    )

    parser.add_argument(
        "-o",
        "--output",
        help="Output file path (if not specified, writes to stdout)",
        type=str,
    )

    return parser


def main(argv: Optional[list] = None) -> int:
    """Main entry point for CLI.

    Args:
        argv: Command-line arguments (if None, uses sys.argv[1:])

    Returns:
        Exit code (0 for success, non-zero for errors)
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
                playlist = create_playlist(paths)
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
