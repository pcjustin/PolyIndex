"""Tests for output module."""

import tempfile
from pathlib import Path
from io import StringIO
import sys

import pytest

from polyindex.playlist import Playlist
from polyindex.output import (
    write_stdout,
    write_file,
    _group_by_album,
    make_relative_to_output,
    generate_multi_playlists,
)
from tests.audio_fixtures import make_mp3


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


class TestGroupByAlbum:
    """Tests for _group_by_album function."""

    def test_empty_list(self) -> None:
        """Test grouping empty list."""
        result = _group_by_album([], "/nonexistent")
        assert result == {}

    def test_single_subdirectory(self) -> None:
        """Test grouping files in single subdirectory."""
        paths = ["album/track01.mp3", "album/track02.mp3"]
        result = _group_by_album(paths, "/nonexistent")
        assert result == {"album": ["album/track01.mp3", "album/track02.mp3"]}

    def test_multiple_subdirectories(self) -> None:
        """Test grouping files in multiple subdirectories."""
        paths = [
            "album1/track01.mp3",
            "album1/track02.mp3",
            "album2/song01.flac",
        ]
        result = _group_by_album(paths, "/nonexistent")
        assert result == {
            "album1": ["album1/track01.mp3", "album1/track02.mp3"],
            "album2": ["album2/song01.flac"],
        }

    def test_nested_subdirectories(self) -> None:
        """Test that only top-level directory is used as fallback key."""
        paths = ["album/disc1/track01.mp3", "album/disc2/track01.mp3"]
        result = _group_by_album(paths, "/nonexistent")
        assert result == {
            "album": ["album/disc1/track01.mp3", "album/disc2/track01.mp3"]
        }

    def test_unicode_directory_names(self) -> None:
        """Test grouping with unicode directory names."""
        paths = [
            "日本語/曲01.mp3",
            "日本語/曲02.mp3",
            "Русский/песня01.flac",
        ]
        result = _group_by_album(paths, "/nonexistent")
        assert result == {
            "日本語": ["日本語/曲01.mp3", "日本語/曲02.mp3"],
            "Русский": ["Русский/песня01.flac"],
        }

    def test_album_tag_overrides_directory(self) -> None:
        """Test that a readable album tag takes priority over directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir_path = Path(tmpdir)
            disc1 = tmpdir_path / "disc1"
            disc2 = tmpdir_path / "disc2"
            disc1.mkdir()
            disc2.mkdir()
            make_mp3(disc1 / "track01.mp3", album="Greatest Hits")
            make_mp3(disc2 / "track01.mp3", album="Greatest Hits")

            paths = ["disc1/track01.mp3", "disc2/track01.mp3"]
            result = _group_by_album(paths, str(tmpdir_path))

            assert result == {"Greatest Hits": paths}

    def test_album_tag_sanitized_for_filename(self) -> None:
        """Test that unsafe characters in an album tag are replaced."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir_path = Path(tmpdir)
            make_mp3(tmpdir_path / "track01.mp3", album="AC/DC: Live")

            result = _group_by_album(["track01.mp3"], str(tmpdir_path))

            assert result == {"AC_DC_ Live": ["track01.mp3"]}

    def test_same_directory_stays_together_despite_differing_tags(self) -> None:
        """Test that a multi-disc album isn't split by per-disc album tags.

        Files under one top-level directory always land in the same
        playlist, even if their album tags disagree (e.g. a disc tagged
        by composer name instead of the shared album title).
        """
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir_path = Path(tmpdir)
            album_dir = tmpdir_path / "Original Soundtrack"
            disc1 = album_dir / "Disc 1"
            disc2 = album_dir / "Disc 2"
            disc1.mkdir(parents=True)
            disc2.mkdir(parents=True)
            make_mp3(disc1 / "01.mp3", album="Composer A")
            make_mp3(disc2 / "01.mp3", album="Composer B")

            paths = [
                "Original Soundtrack/Disc 1/01.mp3",
                "Original Soundtrack/Disc 2/01.mp3",
            ]
            result = _group_by_album(paths, str(tmpdir_path))

            # Named after the first file's tag (natural sort order), not split.
            assert result == {"Composer A": paths}

    def test_directory_name_used_when_first_file_untagged(self) -> None:
        """Test that only the first file's tag decides the directory's album.

        A later file's tag is ignored if the first file has none, so the
        directory falls back to its own name rather than mixing sources.
        """
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir_path = Path(tmpdir)
            album_dir = tmpdir_path / "MyAlbum"
            album_dir.mkdir()
            make_mp3(album_dir / "01.mp3")  # no album tag
            make_mp3(album_dir / "02.mp3", album="Real Album Name")

            paths = ["MyAlbum/01.mp3", "MyAlbum/02.mp3"]
            result = _group_by_album(paths, str(tmpdir_path))

            assert result == {"MyAlbum": paths}


class TestMakeRelativeToOutput:
    """Tests for make_relative_to_output function."""

    def test_common_case_subdir_under_output(self) -> None:
        """Test when scan_root is subdirectory of output_dir."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir_path = Path(tmpdir)
            scan_root = tmpdir_path / "MUSIC"
            output_dir = tmpdir_path

            result = make_relative_to_output(
                "album/track01.mp3", str(scan_root), str(output_dir)
            )
            assert result == "MUSIC/album/track01.mp3"

    def test_scan_root_equals_output_dir(self) -> None:
        """Test when scan_root equals output_dir."""
        with tempfile.TemporaryDirectory() as tmpdir:
            result = make_relative_to_output(
                "album/track01.mp3", tmpdir, tmpdir
            )
            assert result == "album/track01.mp3"

    def test_scan_root_parent_of_output_dir(self) -> None:
        """Test when scan_root is parent of output_dir."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir_path = Path(tmpdir)
            scan_root = tmpdir_path
            output_dir = tmpdir_path / "subdir"
            output_dir.mkdir()

            result = make_relative_to_output(
                "album/track01.mp3", str(scan_root), str(output_dir)
            )
            # Should use absolute path when output_dir is under scan_root
            assert "album/track01.mp3" in result

    def test_unicode_paths(self) -> None:
        """Test with unicode filenames."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir_path = Path(tmpdir)
            scan_root = tmpdir_path / "MUSIC"
            output_dir = tmpdir_path

            result = make_relative_to_output(
                "日本語/曲01.mp3", str(scan_root), str(output_dir)
            )
            assert result == "MUSIC/日本語/曲01.mp3"


class TestGenerateMultiPlaylists:
    """Tests for generate_multi_playlists function."""

    def test_generate_multiple_playlists(self) -> None:
        """Test generating multiple playlists for multiple subdirectories."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir_path = Path(tmpdir)

            # Create scan root with subdirectories
            scan_root = tmpdir_path / "MUSIC"
            scan_root.mkdir()

            album1 = scan_root / "Album1"
            album1.mkdir()
            (album1 / "track01.mp3").touch()
            (album1 / "track02.mp3").touch()

            album2 = scan_root / "Album2"
            album2.mkdir()
            (album2 / "song01.flac").touch()

            # Create output directory
            output_dir = tmpdir_path / "playlists"
            output_dir.mkdir()

            # Paths from scanner
            paths = [
                "Album1/track01.mp3",
                "Album1/track02.mp3",
                "Album2/song01.flac",
            ]

            # Generate playlists
            generate_multi_playlists(str(output_dir), str(scan_root), paths)

            # Verify playlist files exist
            assert (output_dir / "Album1.m3u").exists()
            assert (output_dir / "Album2.m3u").exists()

    def test_playlist_content_has_correct_paths(self) -> None:
        """Test that playlist content has paths relative to output dir."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir_path = Path(tmpdir)

            scan_root = tmpdir_path / "MUSIC"
            scan_root.mkdir()

            album = scan_root / "TestAlbum"
            album.mkdir()
            (album / "track01.mp3").touch()

            output_dir = tmpdir_path / "out"
            output_dir.mkdir()

            paths = ["TestAlbum/track01.mp3"]
            generate_multi_playlists(str(output_dir), str(scan_root), paths)

            # Read playlist and verify path format
            playlist_file = output_dir / "TestAlbum.m3u"
            content = playlist_file.read_text(encoding="utf-8")
            assert "MUSIC/TestAlbum/track01.mp3" in content

    def test_output_dir_not_exist(self) -> None:
        """Test error when output directory doesn't exist."""
        with tempfile.TemporaryDirectory() as tmpdir:
            nonexistent = str(Path(tmpdir) / "nonexistent")
            paths = ["album/track01.mp3"]

            with pytest.raises(FileNotFoundError):
                generate_multi_playlists(nonexistent, tmpdir, paths)

    def test_no_subdirectories_warning(self, capsys) -> None:
        """Test warning when no subdirectories found."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir_path = Path(tmpdir)

            scan_root = tmpdir_path / "MUSIC"
            scan_root.mkdir()

            output_dir = tmpdir_path / "out"
            output_dir.mkdir()

            # No paths - empty list
            generate_multi_playlists(str(output_dir), str(scan_root), [])

            captured = capsys.readouterr()
            assert "Warning: No subdirectories found" in captured.err

    def test_unicode_directory_names(self) -> None:
        """Test with unicode directory names."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir_path = Path(tmpdir)

            scan_root = tmpdir_path / "MUSIC"
            scan_root.mkdir()

            album = scan_root / "日本語"
            album.mkdir()
            (album / "曲01.mp3").touch()

            output_dir = tmpdir_path / "out"
            output_dir.mkdir()

            paths = ["日本語/曲01.mp3"]
            generate_multi_playlists(str(output_dir), str(scan_root), paths)

            # Verify playlist file with unicode name created
            assert (output_dir / "日本語.m3u").exists()

    def test_album_tag_groups_across_directories(self) -> None:
        """Test that tracks with the same album tag share one playlist,
        even when scattered across different top-level directories."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir_path = Path(tmpdir)

            scan_root = tmpdir_path / "MUSIC"
            disc1 = scan_root / "Disc1"
            disc2 = scan_root / "Disc2"
            disc1.mkdir(parents=True)
            disc2.mkdir(parents=True)
            make_mp3(disc1 / "track01.mp3", album="Greatest Hits")
            make_mp3(disc2 / "track01.mp3", album="Greatest Hits")

            output_dir = tmpdir_path / "out"
            output_dir.mkdir()

            paths = ["Disc1/track01.mp3", "Disc2/track01.mp3"]
            generate_multi_playlists(str(output_dir), str(scan_root), paths)

            assert (output_dir / "Greatest Hits.m3u").exists()
            assert not (output_dir / "Disc1.m3u").exists()
            assert not (output_dir / "Disc2.m3u").exists()

            content = (output_dir / "Greatest Hits.m3u").read_text(encoding="utf-8")
            assert "MUSIC/Disc1/track01.mp3" in content
            assert "MUSIC/Disc2/track01.mp3" in content

    def test_removes_stale_mpd_db(self, capsys) -> None:
        """Test that a stale mpd.db in output_dir is deleted to force a
        full re-index on MPD-based players."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir_path = Path(tmpdir)

            scan_root = tmpdir_path / "MUSIC"
            album = scan_root / "Album1"
            album.mkdir(parents=True)
            (album / "track01.mp3").touch()

            output_dir = tmpdir_path / "out"
            output_dir.mkdir()
            (output_dir / "mpd.db").write_bytes(b"stale")

            paths = ["Album1/track01.mp3"]
            generate_multi_playlists(str(output_dir), str(scan_root), paths)

            assert not (output_dir / "mpd.db").exists()
            captured = capsys.readouterr()
            assert "Removed stale" in captured.err

    def test_no_mpd_db_is_a_noop(self) -> None:
        """Test that generation succeeds normally when there's no mpd.db to remove."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir_path = Path(tmpdir)

            scan_root = tmpdir_path / "MUSIC"
            album = scan_root / "Album1"
            album.mkdir(parents=True)
            (album / "track01.mp3").touch()

            output_dir = tmpdir_path / "out"
            output_dir.mkdir()

            paths = ["Album1/track01.mp3"]
            generate_multi_playlists(str(output_dir), str(scan_root), paths)

    def test_removes_orphaned_playlists(self) -> None:
        """Test that stale .m3u files from a previous run (e.g. for a
        renamed or removed album) are deleted before writing the current set."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir_path = Path(tmpdir)

            scan_root = tmpdir_path / "MUSIC"
            album = scan_root / "Album1"
            album.mkdir(parents=True)
            (album / "track01.mp3").touch()

            output_dir = tmpdir_path / "out"
            output_dir.mkdir()
            (output_dir / "OldAlbum.m3u").write_text("stale", encoding="utf-8")

            paths = ["Album1/track01.mp3"]
            generate_multi_playlists(str(output_dir), str(scan_root), paths)

            assert not (output_dir / "OldAlbum.m3u").exists()
            assert (output_dir / "Album1.m3u").exists()

    def test_empty_scan_does_not_delete_existing_playlists(self) -> None:
        """Test that existing .m3u files are left alone when the scan finds
        nothing (avoids wiping out a valid library on a bad scan_root)."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir_path = Path(tmpdir)

            scan_root = tmpdir_path / "MUSIC"
            scan_root.mkdir()

            output_dir = tmpdir_path / "out"
            output_dir.mkdir()
            (output_dir / "Existing.m3u").write_text("keep me", encoding="utf-8")

            generate_multi_playlists(str(output_dir), str(scan_root), [])

            assert (output_dir / "Existing.m3u").exists()
