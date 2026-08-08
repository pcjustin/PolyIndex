# PolyIndex

PolyIndex is a Python CLI tool that generates `.m3u` playlists from audio file directory structures. It scans directories recursively, discovers audio files, and outputs deterministic playlists with relative paths.

## Features

- **Recursive directory scanning** - Discovers all audio files in directory trees
- **Deterministic output** - Same input always produces identical output (lexicographically sorted)
- **Single or multiple playlists** - Generate one playlist, or one playlist per album
- **Album-aware grouping** - Multi-playlist mode reads each file's album tag, so a split album still ends up in one playlist
- **Cross-platform paths** - Uses forward slashes for maximum portability
- **UTF-8 support** - Handles Unicode filenames correctly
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

Install the dependencies, then run as a Python module:

```bash
pip install -r requirements.txt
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

When `-o` points to a **directory**, PolyIndex generates one `.m3u` file per album:

```bash
python -m polyindex /path/to/music -o /output/directory
```

Files under the same top-level directory always stay in one playlist (so a multi-disc album's `Disc 1/`, `Disc 2/` subfolders never get split apart, even if their tracks carry different album tags). That directory's album name comes from its first file's album tag (read via [mutagen](https://mutagen.readthedocs.io/)), falling back to the directory name itself if untagged. Separate top-level directories are then merged together whenever they resolve to the same album name — so the same album split across sibling folders still lands in one playlist:

```
/output/directory/Greatest Hits.m3u
/output/directory/Album2.m3u
/output/directory/Album3.m3u
```

Characters that aren't safe in filenames (e.g. `/` in an album name like "AC/DC") are replaced with `_`.

PolyIndex also renames source audio files whose names contain characters illegal in Windows filenames (`\ / : * ? " < > |`) to the same `_`-substituted form. Some players' filesystem/media scanners fail to index files with these characters (e.g. MPD-based players can silently drop a track whose name contains a literal `"`), so this rename happens unconditionally during scanning, before playlists are written.

Before writing the current set of playlists, every existing `.m3u` file in `output_dir` is deleted — this clears out orphaned playlists left behind by renamed or removed albums. If `output_dir` also contains an `mpd.db` file, it's deleted after playlists are generated. This forces MPD-based players (e.g. Chord Poly) to fully rebuild their index instead of relying on a stale or incremental "rescan" that may silently skip newly added albums.

### Command-line Options

- `root` - (Required) Root directory to scan for audio files
- `-o, --output` - (Optional) Output destination:
  - If **file path**: Creates a single `.m3u` file
  - If **directory**: Creates one `.m3u` file per album (grouped by album tag, falling back to top-level directory)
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
3. **Sanitize** - Renames files with Windows-illegal characters in their names
4. **Normalize** - Converts file paths to POSIX format (forward slashes)
5. **Sort** - Sorts paths lexicographically for deterministic output
6. **Output** - Writes one path per line to stdout or specified file (in multi-playlist mode, removes existing `.m3u` files and a stale `mpd.db` first)

## Design Principles

- **Zero implicit behavior** - No hidden rules or configuration
- **Pure functions** - Scanner and playlist builder have no side effects
- **Deterministic** - Same input always produces identical output
- **Simple** - Minimal code, no framework dependencies
- **Read-only, with narrow exceptions** - Never modifies audio file contents or tags. It does rename audio files containing Windows-illegal characters, and in multi-playlist mode clears existing `.m3u` files plus a stale `mpd.db` from the output directory, all for player compatibility (see Multi-Playlist Mode above)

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

PolyIndex follows a small, module-per-concern design:

- **scanner.py** - Directory traversal and audio file discovery
- **metadata.py** - Reading album tags from audio files
- **playlist.py** - Playlist structure and formatting
- **output.py** - Writing to stdout or files, and grouping by album for multi-playlist mode
- **main.py** - CLI argument parsing and orchestration

Each module is independent and testable with no side effects except at I/O boundaries.

## Limitations

- Does not follow symbolic links
- Only reads the album tag for grouping; does not parse or write other metadata (artist, title, track number, etc.)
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
