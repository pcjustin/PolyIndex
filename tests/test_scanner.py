"""Tests for scanner module."""

import os
import sys
import tempfile
import unicodedata
from pathlib import Path
from typing import List

import pytest

from polyindex.scanner import discover_files, is_audio_file, AUDIO_EXTENSIONS


class TestIsAudioFile:
    """Tests for is_audio_file function."""

    def test_mp3_recognized(self) -> None:
        """Test that .mp3 files are recognized."""
        assert is_audio_file(Path("song.mp3"))

    def test_flac_recognized(self) -> None:
        """Test that .flac files are recognized."""
        assert is_audio_file(Path("song.flac"))

    def test_wav_recognized(self) -> None:
        """Test that .wav files are recognized."""
        assert is_audio_file(Path("song.wav"))

    def test_dsf_recognized(self) -> None:
        """Test that .dsf files are recognized."""
        assert is_audio_file(Path("song.dsf"))

    def test_case_insensitive(self) -> None:
        """Test that extension matching is case-insensitive."""
        assert is_audio_file(Path("song.MP3"))
        assert is_audio_file(Path("song.FlAc"))
        assert is_audio_file(Path("song.WAV"))

    def test_text_file_not_recognized(self) -> None:
        """Test that .txt files are not recognized."""
        assert not is_audio_file(Path("README.txt"))

    def test_jpg_not_recognized(self) -> None:
        """Test that .jpg files are not recognized."""
        assert not is_audio_file(Path("cover.jpg"))

    def test_all_supported_extensions(self) -> None:
        """Test all supported audio extensions."""
        for ext in AUDIO_EXTENSIONS:
            assert is_audio_file(Path(f"song{ext}"))


class TestDiscoverFiles:
    """Tests for discover_files function."""

    def test_empty_directory(self) -> None:
        """Test scanning an empty directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            result = discover_files(tmpdir)
            assert result == []

    def test_single_audio_file(self) -> None:
        """Test discovering a single audio file."""
        with tempfile.TemporaryDirectory() as tmpdir:
            audio_file = Path(tmpdir) / "song.mp3"
            audio_file.touch()

            result = discover_files(tmpdir)
            assert result == ["song.mp3"]

    def test_multiple_files_sorted(self) -> None:
        """Test that files are returned in sorted order."""
        with tempfile.TemporaryDirectory() as tmpdir:
            files = ["zebra.mp3", "apple.mp3", "banana.mp3"]
            for fname in files:
                (Path(tmpdir) / fname).touch()

            result = discover_files(tmpdir)
            assert result == ["apple.mp3", "banana.mp3", "zebra.mp3"]

    def test_nested_directories(self) -> None:
        """Test discovering files in nested directories."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir_path = Path(tmpdir)
            album_dir = tmpdir_path / "artist" / "album"
            album_dir.mkdir(parents=True)
            (album_dir / "01.mp3").touch()
            (album_dir / "02.flac").touch()

            result = discover_files(tmpdir)
            assert "artist/album/01.mp3" in result
            assert "artist/album/02.flac" in result

    def test_mixed_audio_and_non_audio(self) -> None:
        """Test that only audio files are returned."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir_path = Path(tmpdir)
            (tmpdir_path / "song.mp3").touch()
            (tmpdir_path / "cover.jpg").touch()
            (tmpdir_path / "README.txt").touch()

            result = discover_files(tmpdir)
            assert result == ["song.mp3"]

    def test_case_insensitive_extensions(self) -> None:
        """Test that uppercase extensions are recognized."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir_path = Path(tmpdir)
            (tmpdir_path / "SONG.MP3").touch()
            (tmpdir_path / "track.FlAc").touch()

            result = discover_files(tmpdir)
            assert "SONG.MP3" in result
            assert "track.FlAc" in result

    def test_deterministic_output(self) -> None:
        """Test that multiple scans produce identical output."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir_path = Path(tmpdir)
            for i in range(5):
                (tmpdir_path / f"track{i:02d}.mp3").touch()

            result1 = discover_files(tmpdir)
            result2 = discover_files(tmpdir)
            assert result1 == result2

    def test_nonexistent_directory(self) -> None:
        """Test that nonexistent directory raises FileNotFoundError."""
        with pytest.raises(FileNotFoundError):
            discover_files("/nonexistent/path/that/does/not/exist")

    def test_file_not_directory(self) -> None:
        """Test that passing a file raises NotADirectoryError."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir_path = Path(tmpdir)
            test_file = tmpdir_path / "test.txt"
            test_file.touch()

            with pytest.raises(NotADirectoryError):
                discover_files(str(test_file))

    def test_unicode_filenames(self) -> None:
        """Test that unicode filenames are handled correctly."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir_path = Path(tmpdir)
            (tmpdir_path / "日本語.mp3").touch()
            (tmpdir_path / "Русский.flac").touch()

            result = discover_files(tmpdir)
            assert "日本語.mp3" in result
            assert "Русский.flac" in result

    def test_complex_directory_structure(self) -> None:
        """Test with complex multi-level directory structure."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir_path = Path(tmpdir)

            # Create artist/album structure
            for album_num in range(1, 3):
                album_dir = tmpdir_path / f"artist" / f"album_{album_num}"
                album_dir.mkdir(parents=True)
                for track_num in range(1, 4):
                    (album_dir / f"track{track_num:02d}.mp3").touch()

            result = discover_files(tmpdir)
            assert len(result) == 6
            assert "artist/album_1/track01.mp3" in result
            assert "artist/album_2/track03.mp3" in result

    def test_forward_slashes_in_paths(self) -> None:
        """Test that paths always use forward slashes even on Windows."""
        # This test primarily ensures consistency across platforms
        # The implementation specifically converts to POSIX paths
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir_path = Path(tmpdir)
            
            subdir = tmpdir_path / "subdir"
            subdir.mkdir()
            (subdir / "song.mp3").touch()
            
            files = discover_files(str(tmpdir_path))
            
            assert "subdir/song.mp3" in files
            assert "\\" not in files[0]

    def test_natural_sorting(self) -> None:
        """Test that files are sorted using natural sorting (1, 2, 10)."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir_path = Path(tmpdir)
            
            # Create files: 1.mp3, 2.mp3, 10.mp3
            # Lexicographical order: 1.mp3, 10.mp3, 2.mp3
            # Natural order: 1.mp3, 2.mp3, 10.mp3
            (tmpdir_path / "1.mp3").touch()
            (tmpdir_path / "2.mp3").touch()
            (tmpdir_path / "10.mp3").touch()
            
            files = discover_files(str(tmpdir_path))
            
            assert files == ["1.mp3", "2.mp3", "10.mp3"]

    def test_nfc_normalization(self) -> None:
        """Test that paths are normalized to NFC."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir_path = Path(tmpdir)
            
            # Create a filename with NFD characters (e.g., 'Cafe' with combining acute)
            # 'Café': NFC=\u00e9 (é), NFD=e\u0301 (e + combining acute)
            nfd_name = "Cafe\u0301.mp3"
            nfc_name = "Caf\u00e9.mp3"
            
            # Create file using NFD name
            (tmpdir_path / nfd_name).touch()
            
            # Discover files
            files = discover_files(str(tmpdir_path))
            
            # Should be normalized to NFC
            assert len(files) == 1
            assert files[0] == nfc_name
            # Verify it's strictly NFC
            assert files[0] == unicodedata.normalize("NFC", files[0])

    def test_renames_illegal_windows_characters(self) -> None:
        """Test that filenames with Windows-illegal characters get sanitized."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir_path = Path(tmpdir)
            bad_name = 'track "quoted".mp3'
            (tmpdir_path / bad_name).touch()

            files = discover_files(str(tmpdir_path))

            assert files == ["track _quoted_.mp3"]
            assert not (tmpdir_path / bad_name).exists()
            assert (tmpdir_path / "track _quoted_.mp3").exists()

    def test_rename_skipped_on_collision(self) -> None:
        """Test that a rename is skipped (not overwritten) if the target already exists."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir_path = Path(tmpdir)
            (tmpdir_path / 'track "a".mp3').touch()
            (tmpdir_path / "track _a_.mp3").touch()

            files = discover_files(str(tmpdir_path))

            assert set(files) == {'track "a".mp3', "track _a_.mp3"}

    def test_ignore_dot_underscore_files(self) -> None:
        """Test that macOS resource fork files (._*) are ignored."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir_path = Path(tmpdir)
            
            # Create valid audio file
            (tmpdir_path / "song.mp3").touch()
            # Create resource fork file
            (tmpdir_path / "._song.mp3").touch()
            
            files = discover_files(str(tmpdir_path))
            
            assert "song.mp3" in files
            assert "._song.mp3" not in files
            assert len(files) == 1
