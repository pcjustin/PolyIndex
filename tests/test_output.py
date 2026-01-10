"""Tests for output module."""

import tempfile
from pathlib import Path
from io import StringIO
import sys

import pytest

from polyindex.playlist import Playlist
from polyindex.output import write_stdout, write_file


class TestWriteStdout:
    """Tests for write_stdout function."""

    def test_empty_playlist_stdout(self, capsys) -> None:
        """Test writing empty playlist to stdout."""
        playlist = Playlist([])
        write_stdout(playlist)
        captured = capsys.readouterr()
        assert captured.out == ""

    def test_single_file_stdout(self, capsys) -> None:
        """Test writing single file playlist to stdout."""
        playlist = Playlist(["song.mp3"])
        write_stdout(playlist)
        captured = capsys.readouterr()
        assert captured.out == "song.mp3\n"

    def test_multiple_files_stdout(self, capsys) -> None:
        """Test writing multiple files to stdout."""
        playlist = Playlist(["track01.mp3", "track02.mp3", "track03.mp3"])
        write_stdout(playlist)
        captured = capsys.readouterr()
        expected = "track01.mp3\ntrack02.mp3\ntrack03.mp3\n"
        assert captured.out == expected

    def test_unicode_output(self, capsys) -> None:
        """Test writing unicode filenames to stdout."""
        playlist = Playlist(["日本語/曲01.mp3", "日本語/曲02.flac"])
        write_stdout(playlist)
        captured = capsys.readouterr()
        expected = "日本語/曲01.mp3\n日本語/曲02.flac\n"
        assert captured.out == expected


class TestWriteFile:
    """Tests for write_file function."""

    def test_write_to_file(self) -> None:
        """Test writing playlist to a file."""
        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = Path(tmpdir) / "playlist.m3u"
            playlist = Playlist(["track01.mp3", "track02.mp3"])
            write_file(str(output_path), playlist)

            assert output_path.exists()
            content = output_path.read_text(encoding="utf-8")
            assert content == "track01.mp3\ntrack02.mp3\n"

    def test_empty_playlist_file(self) -> None:
        """Test writing empty playlist to file."""
        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = Path(tmpdir) / "empty.m3u"
            playlist = Playlist([])
            write_file(str(output_path), playlist)

            assert output_path.exists()
            content = output_path.read_text(encoding="utf-8")
            assert content == ""

    def test_overwrite_existing_file(self) -> None:
        """Test that existing file is overwritten."""
        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = Path(tmpdir) / "playlist.m3u"

            # Write initial content
            output_path.write_text("old content")

            # Overwrite with new playlist
            playlist = Playlist(["new_song.mp3"])
            write_file(str(output_path), playlist)

            content = output_path.read_text(encoding="utf-8")
            assert content == "new_song.mp3\n"

    def test_utf8_encoding(self) -> None:
        """Test that files are written in UTF-8 encoding."""
        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = Path(tmpdir) / "unicode.m3u"
            playlist = Playlist(["日本語/曲01.mp3", "Русский/песня02.flac"])
            write_file(str(output_path), playlist)

            # Read back with UTF-8 encoding
            content = output_path.read_text(encoding="utf-8")
            assert "日本語/曲01.mp3" in content
            assert "Русский/песня02.flac" in content

    def test_nested_paths(self) -> None:
        """Test writing playlist with nested directory paths."""
        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = Path(tmpdir) / "playlist.m3u"
            paths = ["artist/album/track01.mp3", "artist/album/track02.flac"]
            playlist = Playlist(paths)
            write_file(str(output_path), playlist)

            content = output_path.read_text(encoding="utf-8")
            expected = "artist/album/track01.mp3\nartist/album/track02.flac\n"
            assert content == expected

    def test_invalid_directory_raises_error(self) -> None:
        """Test that writing to invalid directory raises IOError."""
        # Try to write to a path with nonexistent parent directory
        output_path = "/nonexistent/directory/that/does/not/exist/playlist.m3u"
        playlist = Playlist(["song.mp3"])

        with pytest.raises(IOError):
            write_file(output_path, playlist)
