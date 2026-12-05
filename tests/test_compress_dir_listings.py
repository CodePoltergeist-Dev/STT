"""Tests for directory listing compression."""

from stt.compress.dir_listings import compress_dir_listing


class TestCompressDirListing:
    """Tests for compress_dir_listing function."""

    def test_empty_input(self):
        """Empty input returns empty output."""
        assert compress_dir_listing("") == ""

    def test_single_file(self):
        """Single file is kept as-is."""
        input_text = "file.txt"
        assert compress_dir_listing(input_text) == "file.txt"

    def test_multiple_files_small(self):
        """Small number of files (under threshold) kept as-is."""
        input_text = "file1.txt\nfile2.txt\nfile3.txt"
        assert compress_dir_listing(input_text) == input_text

    def test_many_files_compressed(self):
        """Many files compressed to summary + first/last N."""
        files = [f"file{i}.txt" for i in range(1, 51)]
        input_text = "\n".join(files)
        output = compress_dir_listing(input_text)
        # Should keep first 10 and last 10, with summary in middle
        assert "file1.txt" in output
        assert "file10.txt" in output
        assert "file41.txt" in output
        assert "file50.txt" in output
        assert "30 lines omitted" in output and "txt: 30" in output

    def test_keeps_error_lines(self):
        """Lines containing 'error' (case-insensitive) are always kept."""
        files = [f"file{i}.txt" for i in range(1, 51)]
        files[5] = "ERROR: Permission denied"
        files[25] = "error: connection timeout"
        input_text = "\n".join(files)
        output = compress_dir_listing(input_text)
        assert "ERROR: Permission denied" in output
        assert "error: connection timeout" in output

    def test_keeps_failure_lines(self):
        """Lines containing 'fail' (case-insensitive) are always kept."""
        files = [f"file{i}.txt" for i in range(1, 51)]
        files[10] = "FAILED: build failed"
        files[30] = "failure: test failed"
        input_text = "\n".join(files)
        output = compress_dir_listing(input_text)
        assert "FAILED: build failed" in output
        assert "failure: test failed" in output
        # Note: "FAILED" contains "fail" so it's caught; "failure" is also caught

    def test_keeps_exception_lines(self):
        """Lines containing 'exception' or 'traceback' are always kept."""
        files = [f"file{i}.txt" for i in range(1, 51)]
        files[7] = "Exception: ValueError"
        files[20] = "Traceback (most recent call last):"
        input_text = "\n".join(files)
        output = compress_dir_listing(input_text)
        assert "Exception: ValueError" in output
        assert "Traceback (most recent call last):" in output

    def test_keeps_nonzero_exit_lines(self):
        """Lines indicating non-zero exit are always kept."""
        files = [f"file{i}.txt" for i in range(1, 51)]
        files[15] = "exit code: 1"
        files[35] = "Exited with status 2"
        input_text = "\n".join(files)
        output = compress_dir_listing(input_text)
        assert "exit code: 1" in output
        assert "Exited with status 2" in output

    def test_preserves_order_of_kept_lines(self):
        """Kept lines (errors, etc.) stay in their original positions."""
        files = [f"file{i}.txt" for i in range(1, 51)]
        files[5] = "ERROR: first error"
        files[25] = "ERROR: second error"
        input_text = "\n".join(files)
        output = compress_dir_listing(input_text)
        # Errors should appear in their original relative positions
        error1_idx = output.index("ERROR: first error")
        error2_idx = output.index("ERROR: second error")
        assert error1_idx < error2_idx

    def test_threshold_configurable(self):
        """Threshold for compression is configurable."""
        files = [f"file{i}.txt" for i in range(1, 15)]
        input_text = "\n".join(files)
        # Default threshold (20) - should not compress
        assert compress_dir_listing(input_text, threshold=20) == input_text
        # Lower threshold with smaller keep - should compress (14 lines, keep 5+5, omit 4)
        output = compress_dir_listing(input_text, threshold=10, keep=5)
        assert "4 lines omitted" in output

    def test_keep_count_configurable(self):
        """Number of lines to keep at start/end is configurable."""
        files = [f"file{i}.txt" for i in range(1, 51)]
        input_text = "\n".join(files)
        output = compress_dir_listing(input_text, keep=5)
        # Should keep first 5 and last 5
        for i in range(1, 6):
            assert f"file{i}.txt" in output
        for i in range(46, 51):
            assert f"file{i}.txt" in output
        # Middle should be omitted
        assert "file6.txt" not in output
        assert "file45.txt" not in output

    def test_windows_style_paths(self):
        """Windows-style paths with backslashes are handled."""
        files = [f"dir\\file{i}.txt" for i in range(1, 51)]
        input_text = "\n".join(files)
        output = compress_dir_listing(input_text)
        assert "dir\\file1.txt" in output
        assert "dir\\file50.txt" in output
        assert "30 lines omitted" in output and "txt: 30" in output

    def test_mixed_content_with_errors(self):
        """Mixed normal files and error lines - errors preserved, rest compressed."""
        lines = [
            "src/main.py",
            "src/utils.py",
            "ERROR: compilation failed",
            "src/config.py",
            "tests/test_main.py",
            "FAILED: test_something",
        ] + [f"file{i}.txt" for i in range(50)]
        input_text = "\n".join(lines)
        output = compress_dir_listing(input_text)
        assert "ERROR: compilation failed" in output
        assert "FAILED: test_something" in output
        assert "src/main.py" in output
        assert "36 lines omitted" in output and "txt: 36" in output

    def test_summary_shows_extension_breakdown(self):
        """Summary shows count by file extension."""
        files = (
            [f"file{i}.py" for i in range(1, 11)]
            + [f"file{i}.txt" for i in range(1, 16)]
            + [f"file{i}.md" for i in range(1, 6)]
        )
        input_text = "\n".join(files)
        output = compress_dir_listing(input_text, threshold=20, keep=5)
        # First 5 (py 1-5) and last 5 (md 1-5) kept. Omitted: py 6-10 (5) + txt 1-15 (15) = 20
        assert "py: 5" in output
        assert "txt: 15" in output
        assert "20 lines omitted" in output

    def test_summary_handles_files_without_extension(self):
        """Files without extension show as 'no-ext' in summary."""
        files = ["README" for _ in range(5)] + [f"file{i}.txt" for i in range(1, 11)]
        input_text = "\n".join(files)
        output = compress_dir_listing(input_text, threshold=10, keep=3)
        # First 3 (README x3) and last 3 (txt 8,9,10) kept. Omitted: README x2 + txt 1-7 (7) = 9
        assert "no-ext: 2" in output
        assert "txt: 7" in output
        assert "9 lines omitted" in output

    def test_summary_with_multiple_omitted_blocks(self):
        """Multiple omitted blocks each get their own summary."""
        lines = (
            [f"file{i}.txt" for i in range(1, 11)]
            + ["ERROR: something failed"]
            + [f"file{i}.py" for i in range(1, 11)]
            + ["FAILED: test failed"]
            + [f"file{i}.md" for i in range(1, 11)]
        )
        input_text = "\n".join(lines)
        output = compress_dir_listing(input_text, threshold=20, keep=3)
        # 32 lines total. keep=3 -> first 3, last 3. Important: ERROR, FAILED.
        # Omitted: txt 4-10 (7), py 1-10 (10), md 1-7 (7)
        assert "txt: 7" in output
        assert "py: 10" in output
        assert "md: 7" in output
