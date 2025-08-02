"""
File hashing utilities for hashiby.
"""

import hashlib
import os
from typing import Optional

from .constants import HASH_ALGORITHM


def calculate_file_hash(file_path: str, algorithm: str = HASH_ALGORITHM) -> Optional[str]:
    """
    Calculate the hash of a file.

    Args:
        file_path: Path to the file to hash
        algorithm: Hash algorithm to use (default: sha1)

    Returns:
        Hex digest of the file hash, or None if file cannot be read
    """
    try:
        hash_obj = hashlib.new(algorithm)

        with open(file_path, 'rb') as f:
            # Read file in chunks to handle large files efficiently
            for chunk in iter(lambda: f.read(8192), b""):
                hash_obj.update(chunk)

        return hash_obj.hexdigest()
    except (OSError, IOError) as e:
        print(f"Warning: Could not read file {file_path}: {e}")
        return None


def get_file_stats(file_path: str) -> Optional[dict]:
    """
    Get file statistics including size and modification time.

    Args:
        file_path: Path to the file

    Returns:
        Dictionary with 'size' and 'mtime' keys, or None if file cannot be accessed
    """
    try:
        stat = os.stat(file_path)
        return {
            'size': stat.st_size,
            'mtime': stat.st_mtime
        }
    except (OSError, IOError) as e:
        print(f"Warning: Could not stat file {file_path}: {e}")
        return None


def should_recalculate_hash(file_path: str, stored_size: int, stored_mtime: float) -> bool:
    """
    Determine if a file's hash needs to be recalculated based on size and modification time.

    Args:
        file_path: Path to the file
        stored_size: Previously stored file size
        stored_mtime: Previously stored modification time

    Returns:
        True if hash should be recalculated, False otherwise
    """
    stats = get_file_stats(file_path)
    if stats is None:
        return True  # File cannot be accessed, needs recalculation

    return stats['size'] != stored_size or stats['mtime'] != stored_mtime
