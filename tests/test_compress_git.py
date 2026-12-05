"""Tests for git diff and git status compression."""

from stt.compress.git_diff import GitDiffRule, compress_git_diff


class TestCompressGitDiff:
    """Tests for compress_git_diff function."""

    def test_empty_input(self):
        """Empty input returns empty output."""
        assert compress_git_diff("") == ""

    def test_no_diff(self):
        """No changes - output kept as-is."""
        assert compress_git_diff("") == ""

    def test_small_diff_kept_as_is(self):
        """Small diffs under threshold kept as-is."""
        diff = """diff --git a/file.txt b/file.txt
--- a/file.txt
+++ b/file.txt
@@ -1 +1 @@
-old content
+new content"""
        assert compress_git_diff(diff) == diff

    def test_large_diff_compressed(self):
        """Large diffs compressed with summary."""
        # Create a diff with many files (15 files, keep=5 -> keep 5 first, 5 last, omit 5 middle)
        files = []
        for i in range(1, 16):
            files.append(f"""diff --git a/file{i}.txt b/file{i}.txt
--- a/file{i}.txt
+++ b/file{i}.txt
@@ -1 +1 @@
-old line {i}
+new line {i}""")
        diff = "\n".join(files)
        output = compress_git_diff(diff, threshold=50, keep=5)
        # Should keep first and last file diffs, summarize middle
        assert "diff --git a/file1.txt b/file1.txt" in output
        assert "diff --git a/file15.txt b/file15.txt" in output
        # First 5 (1-5) and last 5 (11-15) kept, middle (6-10) omitted
        assert "diff --git a/file6.txt b/file6.txt" not in output
        assert "diff --git a/file10.txt b/file10.txt" not in output
        assert "omitted" in output.lower()

    def test_keeps_hunk_headers(self):
        """Hunk headers (@@ -1,3 +1,4 @@) are always kept."""
        diff = """diff --git a/file.txt b/file.txt
--- a/file.txt
+++ b/file.txt
@@ -1,3 +1,4 @@
 line 1
-line 2
+new line 2
+another line
 line 3"""
        output = compress_git_diff(diff)
        assert "@@ -1,3 +1,4 @@" in output

    def test_keeps_changed_lines(self):
        """Changed lines (starting with + or -) are always kept."""
        diff = """diff --git a/file.txt b/file.txt
--- a/file.txt
+++ b/file.txt
@@ -1,10 +1,10 @@
 line 1
-line 2
+new line 2
 line 3
-line 4
+new line 4
 line 5
 line 6
 line 7
 line 8
 line 9
 line 10"""
        output = compress_git_diff(diff, threshold=5, keep=2)
        assert "-line 2" in output
        assert "+new line 2" in output
        assert "-line 4" in output
        assert "+new line 4" in output

    def test_collapses_large_unchanged_context(self):
        """Long unchanged context lines are collapsed."""
        # Many context lines (no + or -)
        lines = [f"line {i}" for i in range(1, 101)]
        diff = """diff --git a/file.txt b/file.txt
--- a/file.txt
+++ b/file.txt
@@ -1,100 +1,100 @@
""" + "\n".join(lines)
        output = compress_git_diff(diff, threshold=20, keep=5)
        # Should keep first 5 and last 5 context lines, collapse middle
        assert "line 1" in output
        assert "line 5" in output
        assert "line 96" in output
        assert "line 100" in output
        assert "omitted" in output.lower()
        # Middle lines should be gone
        assert "line 20" not in output

    def test_keeps_binary_file_notice(self):
        """Binary file diffs are kept as one-line summary."""
        diff = """diff --git a/image.png b/image.png
index 1234567..abcdefg 100644
Binary files a/image.png and b/image.png differ"""
        output = compress_git_diff(diff)
        assert "Binary files" in output
        assert "image.png" in output

    def test_keeps_rename_info(self):
        """Rename information is preserved."""
        diff = """diff --git a/old_name.txt b/new_name.txt
similarity index 85%
rename from old_name.txt
rename to new_name.txt
--- a/old_name.txt
+++ b/new_name.txt
@@ -1 +1 @@
-old content
+new content"""
        output = compress_git_diff(diff)
        assert "rename from old_name.txt" in output
        assert "rename to new_name.txt" in output
        assert "similarity index" in output

    def test_keeps_new_file_and_deleted_file(self):
        """New file and deleted file diffs are kept."""
        # New file
        diff_new = """diff --git a/new_file.txt b/new_file.txt
new file mode 100644
--- /dev/null
+++ b/new_file.txt
@@ -0,0 +1 @@
+new content"""
        output = compress_git_diff(diff_new)
        assert "new file mode" in output
        assert "/dev/null" in output

        # Deleted file
        diff_del = """diff --git a/old_file.txt b/old_file.txt
deleted file mode 100644
--- a/old_file.txt
+++ /dev/null
@@ -1 +0,0 @@
-old content"""
        output = compress_git_diff(diff_del)
        assert "deleted file mode" in output
        assert "/dev/null" in output

    def test_keeps_mode_changes(self):
        """Mode changes are preserved."""
        diff = """diff --git a/script.sh b/script.sh
old mode 100644
new mode 100755"""
        output = compress_git_diff(diff)
        assert "old mode 100644" in output
        assert "new mode 100755" in output

    def test_empty_diff_handled(self):
        """Empty diff (no changes) handled gracefully."""
        diff = ""
        assert compress_git_diff(diff) == ""

    def test_git_status_output_compressed(self):
        """git status output compressed when large."""
        # Many untracked/modified files
        status = "\n".join([
            " M modified.py",
            "?? untracked.py",
            "A  added.py",
            "D  deleted.py",
        ] * 10)
        output = compress_git_diff(status, command="git status", threshold=20, keep=5)
        assert " M modified.py" in output
        assert "?? untracked.py" in output
        assert "omitted" in output.lower()

    def test_keeps_all_changed_filenames(self):
        """Every changed filename is kept in the output."""
        files = []
        for i in range(1, 11):
            files.append(f"""diff --git a/src/module{i}.py b/src/module{i}.py
--- a/src/module{i}.py
+++ b/src/module{i}.py
@@ -1 +1 @@
-old
+new""")
        diff = "\n".join(files)
        output = compress_git_diff(diff, threshold=50)
        # All 10 files should be mentioned
        for i in range(1, 11):
            assert f"src/module{i}.py" in output

    def test_omitted_files_listed_with_plus_minus_counts(self):
        """When omitting middle file diffs, each omitted file is listed with +/- counts."""
        # Create 15 file diffs with varying +/- counts
        files = []
        for i in range(1, 16):
            plus_count = i * 2
            minus_count = i
            lines = []
            for _ in range(plus_count):
                lines.append(f"+added line {_}")
            for _ in range(minus_count):
                lines.append(f"-removed line {_}")
            files.append(f"""diff --git a/src/module{i}.py b/src/module{i}.py
--- a/src/module{i}.py
+++ b/src/module{i}.py
@@ -1,{minus_count} +1,{plus_count} @@
{chr(10).join(lines)}""")
        diff = "\n".join(files)
        output = compress_git_diff(diff, threshold=50, keep=5)
        # First 5 and last 5 kept, middle 5 omitted
        # Check that omitted files are listed with their +/- counts
        assert "src/module6.py" in output
        assert "src/module10.py" in output
        assert "+12/-6" in output  # module 6: plus=12, minus=6
        assert "+20/-10" in output  # module 10: plus=20, minus=10
        # Check first and last files are still present
        assert "src/module1.py" in output
        assert "src/module15.py" in output

    def test_large_lock_file_diff_collapsed(self):
        """Very large generated/lock file diffs collapsed to one-line summary."""
        # Simulate a large package-lock.json diff
        lines = [f'  "line{i}": "value",' for i in range(500)]
        diff = "diff --git a/package-lock.json b/package-lock.json\n"
        diff += "--- a/package-lock.json\n"
        diff += "+++ b/package-lock.json\n"
        diff += "@@ -1,500 +1,500 @@\n"
        diff += "\n".join(lines)
        diff += '\n-  "removed": "value",'
        diff += '\n+  "added": "value",'
        output = compress_git_diff(diff, threshold=50)
        assert "package-lock.json" in output
        # Should be summarized, not show all 500 lines
        assert output.count("line") < 50  # Most lines collapsed
        assert "omitted" in output.lower() or "..." in output

    def test_preserves_error_lines_in_diff(self):
        """Error/failure lines in diff output are preserved."""
        diff = """diff --git a/file.txt b/file.txt
--- a/file.txt
+++ b/file.txt
@@ -1 +1 @@
-old
+new
ERROR: patch failed"""
        output = compress_git_diff(diff)
        assert "ERROR: patch failed" in output


class TestGitDiffFixtures:
    """Tests using real git diff fixtures from this repository."""

    def test_real_git_diff_with_rename(self):
        """Test compression with a real rename diff from this repo."""
        # This simulates a rename diff like we saw in git diff
        diff = """diff --git a/src/old_name.py b/src/new_name.py
similarity index 85%
rename from src/old_name.py
rename to src/new_name.py
--- a/src/old_name.py
+++ b/src/new_name.py
@@ -1,3 +1,4 @@
 def hello():
-    print("old")
+    print("new")
+    print("extra")
 def world():
     pass"""
        output = compress_git_diff(diff)
        assert "rename from src/old_name.py" in output
        assert "rename to src/new_name.py" in output
        assert "similarity index 85%" in output
        assert "-    print(\"old\")" in output
        assert "+    print(\"new\")" in output
        assert "+    print(\"extra\")" in output

    def test_real_git_diff_with_binary_file(self):
        """Test compression with a binary file diff."""
        diff = """diff --git a/image.png b/image.png
index 1234567..abcdefg 100644
Binary files a/image.png and b/image.png differ"""
        output = compress_git_diff(diff)
        assert "Binary files" in output
        assert "image.png" in output

    def test_real_git_diff_with_lock_file(self):
        """Test compression with a large package-lock.json diff."""
        # Simulate a large lock file diff
        lines = [f'  "dep{i}": "1.0.{i}",' for i in range(100)]
        diff = "diff --git a/package-lock.json b/package-lock.json\n"
        diff += "--- a/package-lock.json\n"
        diff += "+++ b/package-lock.json\n"
        diff += "@@ -1,100 +1,100 @@\n"
        diff += "\n".join(lines)
        diff += '\n-  "removed": "value",'
        diff += '\n+  "added": "value",'
        output = compress_git_diff(diff, threshold=50)
        assert "package-lock.json" in output
        # Should be summarized, not show all 100 lines
        assert output.count('"dep') < 10
        assert "omitted" in output.lower() or "..." in output

    def test_real_git_status_output(self):
        """Test compression with real git status output."""
        status = """ M src/stt/compress/git_diff.py
 M src/stt/compress/base.py
 M tests/test_compress_git.py
?? src/stt/compress/registry.py
?? tests/test_compress_framework.py
 A src/stt/compress/dir_listings.py"""
        output = compress_git_diff(status, command="git status", threshold=10, keep=3)
        # Should keep all since it's small, but test compression logic
        assert " M src/stt/compress/git_diff.py" in output
        assert "?? src/stt/compress/registry.py" in output
        assert " A src/stt/compress/dir_listings.py" in output


class TestGitDiffRule:
    """Tests for the GitDiffRule implementation."""

    def test_command_names(self):
        """Rule handles git diff and git status commands."""
        rule = GitDiffRule()
        assert rule.command_names == ("git",)

    def test_matches_git_diff(self):
        """Rule matches 'git diff' subcommand."""
        rule = GitDiffRule()
        assert rule.matches_command("git diff")
        assert rule.matches_command("git diff --name-only")
        assert rule.matches_command("git diff HEAD")

    def test_matches_git_status(self):
        """Rule matches 'git status' subcommand."""
        rule = GitDiffRule()
        assert rule.matches_command("git status")
        assert rule.matches_command("git status --short")

    def test_does_not_match_other_git_subcommands(self):
        """Rule does NOT match other git subcommands."""
        rule = GitDiffRule()
        assert not rule.matches_command("git log")
        assert not rule.matches_command("git push")
        assert not rule.matches_command("git commit")
        assert not rule.matches_command("git branch")
        assert not rule.matches_command("git checkout")
        assert not rule.matches_command("git merge")

    def test_does_not_match_gnu_diff(self):
        """Rule does NOT match bare 'diff' (GNU diff)."""
        rule = GitDiffRule()
        assert not rule.matches_command("diff")
        assert not rule.matches_command("diff -u a.txt b.txt")

    def test_does_not_match_bare_status(self):
        """Rule does NOT match bare 'status' command."""
        rule = GitDiffRule()
        assert not rule.matches_command("status")

    def test_does_not_match_git_without_subcommand(self):
        """Rule does NOT match 'git' without subcommand."""
        rule = GitDiffRule()
        assert not rule.matches_command("git")

    def test_compress_delegates_to_function(self):
        """Rule's compress calls the compress_git_diff function."""
        rule = GitDiffRule()
        diff = "\n".join([
            f"""diff --git a/file{i}.txt b/file{i}.txt
--- a/file{i}.txt
+++ b/file{i}.txt
@@ -1 +1 @@
-old
+new"""
            for i in range(1, 16)
        ])
        result = rule.compress("git diff", diff)
        assert "omitted" in result.lower()
        assert "file1.txt" in result
        assert "file15.txt" in result

    def test_compress_preserves_errors(self):
        """Rule preserves error lines in git output."""
        rule = GitDiffRule()
        diff = """diff --git a/file.txt b/file.txt
--- a/file.txt
+++ b/file.txt
@@ -1 +1 @@
-old
+new
ERROR: something failed"""
        result = rule.compress("git diff", diff)
        assert "ERROR: something failed" in result
