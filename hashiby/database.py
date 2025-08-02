"""
Database operations for hashiby file tracking.
"""

import json
import os
import fnmatch
from typing import Dict, List, Set, Optional, Tuple
from pathlib import Path

from .constants import DATABASE_FILENAME, DEFAULT_IGNORE_PATTERNS
from .hasher import calculate_file_hash, get_file_stats, should_recalculate_hash


class FileDatabase:
    """Manages the .hashiby.json database for a directory."""

    def __init__(self, directory: str, ignore_patterns: Optional[List[str]] = None):
        """
        Initialize the database for a directory.

        Args:
            directory: Path to the directory to manage
            ignore_patterns: Additional patterns to ignore (beyond defaults)
        """
        self.directory = Path(directory).resolve()
        self.db_path = self.directory / DATABASE_FILENAME
        self.ignore_patterns = DEFAULT_IGNORE_PATTERNS.copy()
        if ignore_patterns:
            self.ignore_patterns.extend(ignore_patterns)
        self.data = {}

    def load(self) -> None:
        """Load the database from disk."""
        if self.db_path.exists():
            try:
                with open(self.db_path, 'r') as f:
                    self.data = json.load(f)
            except (json.JSONDecodeError, IOError) as e:
                print(f"Warning: Could not load database {self.db_path}: {e}")
                self.data = {}
        else:
            self.data = {}

    def save(self) -> None:
        """Save the database to disk."""
        try:
            with open(self.db_path, 'w') as f:
                json.dump(self.data, f, indent=2, sort_keys=True)
        except IOError as e:
            print(f"Error: Could not save database {self.db_path}: {e}")

    def should_ignore(self, path: Path) -> bool:
        """
        Check if a file or directory should be ignored.

        Args:
            path: Path to check

        Returns:
            True if the path should be ignored
        """
        # Get relative path from directory root
        try:
            rel_path = path.relative_to(self.directory)
        except ValueError:
            # Path is not under our directory
            return True

        path_str = str(rel_path)
        name = path.name

        for pattern in self.ignore_patterns:
            # Check if pattern matches the filename
            if fnmatch.fnmatch(name, pattern):
                return True
            # Check if pattern matches any part of the path
            if fnmatch.fnmatch(path_str, pattern):
                return True
            # Check if any parent directory matches the pattern
            for parent in rel_path.parents:
                if fnmatch.fnmatch(parent.name, pattern):
                    return True

        return False

    def scan_directory(self) -> None:
        """Scan the directory and update the database."""
        print(f"Scanning directory: {self.directory}")

        # Track which files we've seen in this scan
        seen_files = set()

        # Walk through all files in the directory
        for root, dirs, files in os.walk(self.directory):
            root_path = Path(root)

            # Filter out ignored directories
            dirs[:] = [d for d in dirs if not self.should_ignore(root_path / d)]

            for file in files:
                file_path = root_path / file

                # Skip ignored files
                if self.should_ignore(file_path):
                    continue

                # Get relative path for storage
                try:
                    rel_path = str(file_path.relative_to(self.directory))
                except ValueError:
                    continue

                seen_files.add(rel_path)

                # Get current file stats
                stats = get_file_stats(str(file_path))
                if stats is None:
                    continue

                # Check if we need to update this file's hash
                if rel_path in self.data:
                    stored_entry = self.data[rel_path]
                    if not should_recalculate_hash(
                        str(file_path),
                        stored_entry.get('size', -1),
                        stored_entry.get('mtime', -1)
                    ):
                        # File hasn't changed, keep existing entry
                        continue

                # Calculate hash for new or changed file
                file_hash = calculate_file_hash(str(file_path))
                if file_hash is None:
                    continue

                # Update database entry
                self.data[rel_path] = {
                    'size': stats['size'],
                    'mtime': stats['mtime'],
                    'hash': file_hash
                }

                # print(f"  Updated: {rel_path}")

        # Remove entries for files that no longer exist
        files_to_remove = set(self.data.keys()) - seen_files
        for file_path in files_to_remove:
            del self.data[file_path]
            print(f"  Removed: {file_path}")

        print(f"Database updated with {len(self.data)} files")

    def update(self) -> None:
        """Load, scan, and save the database."""
        self.load()
        self.scan_directory()
        self.save()

    def get_file_hashes(self) -> Dict[str, str]:
        """
        Get a mapping of file hashes to relative paths.

        Returns:
            Dictionary mapping hash -> relative_path
        """
        return {entry['hash']: path for path, entry in self.data.items()}

    def find_duplicates(self, other_db: 'FileDatabase') -> List[Tuple[str, str]]:
        """
        Find files in this database that have the same hash and base filename as files in another database.

        Args:
            other_db: Another FileDatabase to compare against

        Returns:
            List of tuples (new_file_path, backup_file_path) for duplicates
        """
        # Create mapping of (hash, basename) -> path for other database
        other_hash_basename_to_path = {}
        for path, entry in other_db.data.items():
            basename = Path(path).name
            hash_basename_pair = (entry['hash'], basename)
            other_hash_basename_to_path[hash_basename_pair] = path

        duplicates = []
        for path, entry in self.data.items():
            basename = Path(path).name
            hash_basename_pair = (entry['hash'], basename)
            if hash_basename_pair in other_hash_basename_to_path:
                backup_path = other_hash_basename_to_path[hash_basename_pair]
                duplicates.append((path, backup_path))

        return sorted(duplicates)
