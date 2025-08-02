"""
Tests for hashiby package.
"""

import os
import tempfile
import json
from pathlib import Path
import pytest

from hashiby.database import FileDatabase
from hashiby.hasher import calculate_file_hash, get_file_stats, should_recalculate_hash
from hashiby.constants import DATABASE_FILENAME


class TestHasher:
    """Test the hasher module."""

    def test_calculate_file_hash(self):
        """Test file hash calculation."""
        with tempfile.NamedTemporaryFile(mode='w', delete=False) as f:
            f.write("Hello, World!")
            temp_path = f.name

        try:
            hash_value = calculate_file_hash(temp_path)
            # SHA1 of "Hello, World!" should be consistent
            assert hash_value is not None
            assert len(hash_value) == 40  # SHA1 hex digest length
            assert hash_value == "0a0a9f2a6772942557ab5355d76af442f8f65e01"
        finally:
            os.unlink(temp_path)

    def test_get_file_stats(self):
        """Test file statistics retrieval."""
        with tempfile.NamedTemporaryFile(mode='w', delete=False) as f:
            f.write("Test content")
            temp_path = f.name

        try:
            stats = get_file_stats(temp_path)
            assert stats is not None
            assert 'size' in stats
            assert 'mtime' in stats
            assert stats['size'] == 12  # Length of "Test content"
            assert isinstance(stats['mtime'], float)
        finally:
            os.unlink(temp_path)

    def test_should_recalculate_hash(self):
        """Test hash recalculation logic."""
        with tempfile.NamedTemporaryFile(mode='w', delete=False) as f:
            f.write("Test content")
            temp_path = f.name

        try:
            stats = get_file_stats(temp_path)
            assert stats is not None

            # Same size and mtime should not require recalculation
            assert not should_recalculate_hash(temp_path, stats['size'], stats['mtime'])

            # Different size should require recalculation
            assert should_recalculate_hash(temp_path, stats['size'] + 1, stats['mtime'])

            # Different mtime should require recalculation
            assert should_recalculate_hash(temp_path, stats['size'], stats['mtime'] + 1)
        finally:
            os.unlink(temp_path)


class TestFileDatabase:
    """Test the FileDatabase class."""

    def test_database_creation(self):
        """Test database initialization."""
        with tempfile.TemporaryDirectory() as temp_dir:
            db = FileDatabase(temp_dir)
            assert db.directory == Path(temp_dir).resolve()
            assert db.db_path == Path(temp_dir) / DATABASE_FILENAME
            assert db.data == {}

    def test_should_ignore(self):
        """Test file ignore logic."""
        with tempfile.TemporaryDirectory() as temp_dir:
            db = FileDatabase(temp_dir)

            # Test default ignore patterns
            assert db.should_ignore(Path(temp_dir) / ".git")
            assert db.should_ignore(Path(temp_dir) / "__pycache__")
            assert db.should_ignore(Path(temp_dir) / "file.pyc")
            assert db.should_ignore(Path(temp_dir) / "node_modules")
            assert db.should_ignore(Path(temp_dir) / ".DS_Store")

            # Test files that should not be ignored
            assert not db.should_ignore(Path(temp_dir) / "document.txt")
            assert not db.should_ignore(Path(temp_dir) / "photo.jpg")

    def test_database_update(self):
        """Test database scanning and updating."""
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create test files
            test_file1 = Path(temp_dir) / "test1.txt"
            test_file2 = Path(temp_dir) / "subdir" / "test2.txt"

            test_file1.write_text("Content 1")
            test_file2.parent.mkdir()
            test_file2.write_text("Content 2")

            # Create and update database
            db = FileDatabase(temp_dir)
            db.update()

            # Check database contents
            assert len(db.data) == 2
            assert "test1.txt" in db.data
            assert "subdir/test2.txt" in db.data

            # Check file entries
            entry1 = db.data["test1.txt"]
            assert entry1['size'] == 9  # Length of "Content 1"
            assert 'mtime' in entry1
            assert 'hash' in entry1

            # Check database file was created
            assert db.db_path.exists()

    def test_find_duplicates(self):
        """Test duplicate file detection."""
        with tempfile.TemporaryDirectory() as temp_dir1, \
             tempfile.TemporaryDirectory() as temp_dir2:

            # Create files with same and different names/content
            file1 = Path(temp_dir1) / "document.txt"
            file2 = Path(temp_dir2) / "document.txt"  # Same name, same content - should be duplicate
            file3 = Path(temp_dir2) / "different.txt"  # Different name, same content - should NOT be duplicate
            file4 = Path(temp_dir2) / "unique.txt"  # Different content

            file1.write_text("Same content")
            file2.write_text("Same content")
            file3.write_text("Same content")
            file4.write_text("Different content")

            # Create databases
            db1 = FileDatabase(temp_dir1)
            db2 = FileDatabase(temp_dir2)

            db1.update()
            db2.update()

            # Find duplicates
            duplicates = db2.find_duplicates(db1)

            # Only document.txt should be identified as duplicate (same name and content)
            duplicate_files = [new_file for new_file, backup_file in duplicates]
            assert "document.txt" in duplicate_files
            assert "different.txt" not in duplicate_files  # Same content but different name
            assert "unique.txt" not in duplicate_files  # Different content

            # Check that the backup path is correctly identified
            for new_file, backup_file in duplicates:
                if new_file == "document.txt":
                    assert backup_file == "document.txt"


if __name__ == '__main__':
    pytest.main([__file__])
