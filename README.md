# PolyIndex

PolyIndex is a Python CLI tool that generates `.m3u` playlists from audio file directory structures. It scans directories recursively, discovers audio files, and outputs deterministic playlists with relative paths.

## Features

- **Recursive directory scanning** - Discovers all audio files in directory trees
- **Deterministic output** - Same input always produces identical output (lexicographically sorted)
- **Single or multiple playlists** - Generate one playlist or separate playlists per subdirectory
- **No metadata parsing** - Identifies files by extension only
- **Cross-platform paths** - Uses forward slashes for maximum portability
- **UTF-8 support** - Handles Unicode filenames correctly
- **Stdlib-only** - No external dependencies
- **Fast** - Pure Python, efficient file discovery

## Supported Audio Formats

- `.mp3` - MPEG Audio
- `.flac` - Free Lossless Audio Codec
- `.wav` - Waveform Audio
- `.ogg` - Ogg Vorbis
- `.m4a` - MPEG-4 Audio
- `.opus` - Opus Audio
- `.aac` - Advanced Audio Coding
- `.dsf` - DSD Stream File

## Installation

No installation required. Run directly as a Python module:

```bash
python -m polyindex /path/to/music
```

## Usage

### Basic Usage

Generate playlist from a directory and print to stdout:

```bash
python -m polyindex /path/to/music
```

### Output to File

Save playlist to a file:

```bash
python -m polyindex /path/to/music -o playlist.m3u
```

Or use shell redirection:

```bash
python -m polyindex /path/to/music > playlist.m3u
```

### Multi-Playlist Mode

When `-o` points to a **directory**, PolyIndex generates separate `.m3u` files for each top-level subdirectory:

```bash
python -m polyindex /path/to/music -o /output/directory
```

This creates one playlist file per album/subdirectory:
```
/output/directory/Album1.m3u
/output/directory/Album2.m3u
/output/directory/Album3.m3u
```

Each playlist contains only files from that subdirectory, with paths relative to the output directory.

### Command-line Options

- `root` - (Required) Root directory to scan for audio files
- `-o, --output` - (Optional) Output destination:
  - If **file path**: Creates a single `.m3u` file
  - If **directory**: Creates separate `.m3u` files for each top-level subdirectory
  - If omitted: Writes single playlist to stdout

## Examples

### Scan a Music Library

```bash
python -m polyindex ~/Music
```

Output:
```
artist/album/track01.mp3
artist/album/track02.mp3
another_artist/work/song01.flac
```

### Generate Playlist for External Drive

```bash
python -m polyindex /Volumes/MyDrive/MUSIC -o /Volumes/MyDrive/playlist.m3u
```

### Generate Playlists for Each Album

```bash
python -m polyindex /Volumes/SD_CARD/MUSIC -o /Volumes/SD_CARD
```

Creates:
```
/Volumes/SD_CARD/Album1.m3u
/Volumes/SD_CARD/Album2.m3u
/Volumes/SD_CARD/Album3.m3u
...
```

Each `.m3u` file contains only tracks from that album, with paths relative to `/Volumes/SD_CARD`:
```
MUSIC/Album1/track01.mp3
MUSIC/Album1/track02.mp3
...
```

### Use with Pipe

```bash
python -m polyindex /path/to/music | head -20
```

## How It Works

1. **Scan** - Recursively walks the directory tree from the root
2. **Filter** - Keeps only files with recognized audio extensions (case-insensitive)
3. **Normalize** - Converts file paths to POSIX format (forward slashes)
4. **Sort** - Sorts paths lexicographically for deterministic output
5. **Output** - Writes one path per line to stdout or specified file

## Design Principles

- **Zero implicit behavior** - No hidden rules or configuration
- **Pure functions** - Scanner and playlist builder have no side effects
- **Deterministic** - Same input always produces identical output
- **Simple** - Minimal code, no framework dependencies
- **Read-only** - Never modifies source directory or files

## Testing

First, install the development dependencies:

```bash
pip install -r requirements.txt
```

Then run the test suite:

```bash
python -m pytest tests/ -v
```

Tests use temporary directories to verify:
- File discovery and filtering
- Path normalization (forward slashes on all platforms)
- UTF-8 encoding
- Deterministic sorting
- Error handling (missing directories, permission errors)
- Integration between scanner, playlist, and output modules

## Architecture

PolyIndex follows a three-module design:

- **scanner.py** - Directory traversal and audio file discovery
- **playlist.py** - Playlist structure and formatting
- **output.py** - Writing to stdout or files
- **main.py** - CLI argument parsing and orchestration

Each module is independent and testable with no side effects except at I/O boundaries.

## Limitations

- Does not follow symbolic links
- Does not parse audio file metadata
- Does not generate .m3u8 (extended format) playlists
- Does not support custom file ordering or filtering
- No recursive symlink protection (will detect loops and report error)

## License

[Specify your license here]

## Contributing

Contributions are welcome. Please ensure:
- All tests pass: `python -m pytest tests/ -v`
- Code follows PEP 8
- Type hints are present on all functions
- New features include unit tests
