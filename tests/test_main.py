"""Tests for CLI module."""

import tempfile
from pathlib import Path

import pytest

from polyindex.main import main, create_parser


class TestCreateParser:
    """Tests for create_parser function."""

    def test_parser_created(self) -> None:
        """Test that parser is created successfully."""
        parser = create_parser()
        assert parser is not None
        assert parser.prog == "polyindex"

    def test_parser_requires_root_argument(self) -> None:
        """Test that parser requires root directory argument."""
        parser = create_parser()
        with pytest.raises(SystemExit):
            parser.parse_args([])

    def test_parser_accepts_root_and_output(self) -> None:
        """Test that parser accepts root and output arguments."""
        parser = create_parser()
        args = parser.parse_args(["/tmp", "-o", "output.m3u"])
        assert args.root == "/tmp"
        assert args.output == "output.m3u"

    def test_parser_output_optional(self) -> None:
        """Test that output argument is optional."""
        parser = create_parser()
        args = parser.parse_args(["/tmp"])
        assert args.root == "/tmp"
        assert args.output is None


class TestMain:
    """Tests for main function."""

    def test_main_with_valid_directory(self, capsys) -> None:
        """Test main with valid directory containing audio files."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir_path = Path(tmpdir)
            (tmpdir_path / "song1.mp3").touch()
            (tmpdir_path / "song2.mp3").touch()

            exit_code = main([tmpdir])
            assert exit_code == 0

            captured = capsys.readouterr()
            assert "song1.mp3" in captured.out
            assert "song2.mp3" in captured.out

    def test_main_with_empty_directory(self, capsys) -> None:
        """Test main with empty directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            exit_code = main([tmpdir])
            assert exit_code == 0
            captured = capsys.readouterr()
            assert captured.out == ""

    def test_main_with_nested_structure(self, capsys) -> None:
        """Test main with nested directory structure."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir_path = Path(tmpdir)
            album_dir = tmpdir_path / "artist" / "album"
            album_dir.mkdir(parents=True)
            (album_dir / "track01.mp3").touch()
            (album_dir / "track02.flac").touch()

            exit_code = main([tmpdir])
            assert exit_code == 0

            captured = capsys.readouterr()
            assert "artist/album/track01.mp3" in captured.out
            assert "artist/album/track02.flac" in captured.out

    def test_main_with_output_file(self) -> None:
        """Test main with output file specified."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir_path = Path(tmpdir)
            (tmpdir_path / "song.mp3").touch()

            output_file = tmpdir_path / "playlist.m3u"
            exit_code = main([tmpdir, "-o", str(output_file)])

            assert exit_code == 0
            assert output_file.exists()
            content = output_file.read_text()
            assert "song.mp3" in content

    def test_main_with_nonexistent_directory(self, capsys) -> None:
        """Test main with nonexistent directory."""
        exit_code = main(["/nonexistent/directory/path"])
        assert exit_code == 1
        captured = capsys.readouterr()
        assert "Error" in captured.err

    def test_main_with_file_instead_of_directory(self, capsys) -> None:
        """Test main with file path instead of directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir_path = Path(tmpdir)
            test_file = tmpdir_path / "test.txt"
            test_file.touch()

            exit_code = main([str(test_file)])
            assert exit_code == 1
            captured = capsys.readouterr()
            assert "Error" in captured.err

    def test_main_stdout_output_default(self, capsys) -> None:
        """Test that output goes to stdout by default."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir_path = Path(tmpdir)
            (tmpdir_path / "song.mp3").touch()

            exit_code = main([tmpdir])
            assert exit_code == 0

            captured = capsys.readouterr()
            assert "song.mp3" in captured.out
            assert captured.err == ""

    def test_main_sorted_output(self, capsys) -> None:
        """Test that output is sorted."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir_path = Path(tmpdir)
            for name in ["zebra.mp3", "apple.mp3", "banana.mp3"]:
                (tmpdir_path / name).touch()

            exit_code = main([tmpdir])
            assert exit_code == 0

            captured = capsys.readouterr()
            lines = captured.out.strip().split("\n")
            assert lines == ["apple.mp3", "banana.mp3", "zebra.mp3"]

    def test_main_deterministic_output(self, capsys) -> None:
        """Test that multiple runs produce identical output."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir_path = Path(tmpdir)
            for i in range(5):
                (tmpdir_path / f"track{i:02d}.mp3").touch()

            # First run
            main([tmpdir])
            captured1 = capsys.readouterr()

            # Second run
            main([tmpdir])
            captured2 = capsys.readouterr()

            assert captured1.out == captured2.out

    def test_main_filters_non_audio_files(self, capsys) -> None:
        """Test that non-audio files are filtered out."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir_path = Path(tmpdir)
            (tmpdir_path / "song.mp3").touch()
            (tmpdir_path / "cover.jpg").touch()
            (tmpdir_path / "README.txt").touch()

            exit_code = main([tmpdir])
            assert exit_code == 0

            captured = capsys.readouterr()
            assert "song.mp3" in captured.out
            assert "cover.jpg" not in captured.out
            assert "README.txt" not in captured.out

    def test_main_single_file_relative_paths(self) -> None:
        """Test that single-file mode generates paths relative to output file."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir_path = Path(tmpdir)

            # Structure:
            # tmpdir/
            #   MUSIC/
            #     song.mp3
            #   playlist.m3u (output here)
            
            scan_root = tmpdir_path / "MUSIC"
            scan_root.mkdir()
            (scan_root / "song.mp3").touch()

            output_file = tmpdir_path / "playlist.m3u"

            # Run polyindex MUSIC -o playlist.m3u
            exit_code = main([str(scan_root), "-o", str(output_file)])

            assert exit_code == 0
            
            content = output_file.read_text(encoding="utf-8")
            # Should be "MUSIC/song.mp3", NOT "song.mp3"
            assert "MUSIC/song.mp3" in content
            assert content.strip() == "MUSIC/song.mp3"

    def test_main_multi_playlist_mode(self) -> None:
        """Test multi-playlist generation when -o is directory."""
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

            # Run with -o pointing to directory
            exit_code = main([str(scan_root), "-o", str(output_dir)])

            assert exit_code == 0
            assert (output_dir / "Album1.m3u").exists()
            assert (output_dir / "Album2.m3u").exists()

    def test_main_multi_playlist_paths_relative_to_output(self) -> None:
        """Test that paths in multi-playlist files are relative to output."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir_path = Path(tmpdir)

            scan_root = tmpdir_path / "MUSIC"
            scan_root.mkdir()

            album = scan_root / "TestAlbum"
            album.mkdir()
            (album / "track01.mp3").touch()

            output_dir = tmpdir_path / "out"
            output_dir.mkdir()

            exit_code = main([str(scan_root), "-o", str(output_dir)])

            assert exit_code == 0

            # Verify path format
            playlist_file = output_dir / "TestAlbum.m3u"
            content = playlist_file.read_text(encoding="utf-8")
            # Should contain relative path MUSIC/TestAlbum/track01.mp3
            assert "MUSIC/TestAlbum/track01.mp3" in content

    def test_main_output_file_in_nonexistent_dir(self, capsys) -> None:
        """Test error when output file parent directory doesn't exist."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir_path = Path(tmpdir)
            scan_root = tmpdir_path / "MUSIC"
            scan_root.mkdir()
            (scan_root / "track.mp3").touch()

            # Nonexistent file in nonexistent directory
            nonexistent = str(tmpdir_path / "nonexistent" / "playlist.m3u")
            exit_code = main([str(scan_root), "-o", nonexistent])

            assert exit_code == 1
            captured = capsys.readouterr()
            assert "Error" in captured.err

    def test_main_backward_compatibility_single_file(self) -> None:
        """Test that single-file output mode still works."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir_path = Path(tmpdir)

            scan_root = tmpdir_path / "MUSIC"
            scan_root.mkdir()
            (scan_root / "song.mp3").touch()

            output_file = tmpdir_path / "playlist.m3u"

            exit_code = main([str(scan_root), "-o", str(output_file)])

            assert exit_code == 0
            assert output_file.exists()
            content = output_file.read_text(encoding="utf-8")
            assert "song.mp3" in content

    def test_main_backward_compatibility_stdout(self, capsys) -> None:
        """Test that stdout mode still works."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir_path = Path(tmpdir)
            scan_root = tmpdir_path / "MUSIC"
            scan_root.mkdir()
            (scan_root / "song.mp3").touch()

            # No -o argument, should write to stdout
            exit_code = main([str(scan_root)])

            assert exit_code == 0
            captured = capsys.readouterr()
            assert "song.mp3" in captured.out
