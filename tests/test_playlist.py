"""Tests for playlist module."""

from polyindex.playlist import Playlist, create_playlist


class TestPlaylist:
    """Tests for Playlist class."""

    def test_empty_playlist(self) -> None:
        """Test creating an empty playlist."""
        playlist = Playlist([])
        assert playlist.to_m3u_string() == ""

    def test_single_file_playlist(self) -> None:
        """Test playlist with a single file."""
        playlist = Playlist(["song.mp3"])
        assert playlist.to_m3u_string() == "song.mp3"

    def test_multiple_files_playlist(self) -> None:
        """Test playlist with multiple files."""
        paths = ["track01.mp3", "track02.mp3", "track03.mp3"]
        playlist = Playlist(paths)
        expected = "track01.mp3\ntrack02.mp3\ntrack03.mp3"
        assert playlist.to_m3u_string() == expected

    def test_nested_paths_playlist(self) -> None:
        """Test playlist with nested directory paths."""
        paths = ["artist/album/track01.mp3", "artist/album/track02.flac"]
        playlist = Playlist(paths)
        expected = "artist/album/track01.mp3\nartist/album/track02.flac"
        assert playlist.to_m3u_string() == expected

    def test_unicode_filenames(self) -> None:
        """Test playlist with unicode filenames."""
        paths = ["日本語/曲01.mp3", "日本語/曲02.flac"]
        playlist = Playlist(paths)
        expected = "日本語/曲01.mp3\n日本語/曲02.flac"
        assert playlist.to_m3u_string() == expected

    def test_paths_stored_correctly(self) -> None:
        """Test that paths are stored as provided."""
        paths = ["song1.mp3", "song2.mp3"]
        playlist = Playlist(paths)
        assert playlist.paths == paths


class TestCreatePlaylist:
    """Tests for create_playlist function."""

    def test_create_empty_playlist(self) -> None:
        """Test creating a playlist from empty list."""
        playlist = create_playlist([])
        assert isinstance(playlist, Playlist)
        assert playlist.to_m3u_string() == ""

    def test_create_playlist_from_paths(self) -> None:
        """Test creating a playlist from list of paths."""
        paths = ["track01.mp3", "track02.mp3"]
        playlist = create_playlist(paths)
        assert isinstance(playlist, Playlist)
        assert playlist.paths == paths

    def test_create_preserves_order(self) -> None:
        """Test that create_playlist preserves path order."""
        paths = ["zebra.mp3", "apple.mp3", "banana.mp3"]
        playlist = create_playlist(paths)
        # Order should be preserved as provided
        assert playlist.paths == paths

    def test_create_with_nested_paths(self) -> None:
        """Test creating playlist with nested paths."""
        paths = ["artist/album/01.mp3", "artist/album/02.mp3"]
        playlist = create_playlist(paths)
        expected = "artist/album/01.mp3\nartist/album/02.mp3"
        assert playlist.to_m3u_string() == expected
