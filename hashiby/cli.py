"""
Command-line interface for hashiby.
"""

import sys
import os
from pathlib import Path
from typing import List, Optional

import click

from .database import FileDatabase


@click.command()
@click.argument('backup_dir', type=click.Path(exists=True, file_okay=False, dir_okay=True))
@click.argument('new_files_dir', type=click.Path(exists=True, file_okay=False, dir_okay=True))
@click.option('--ignore', '-i', multiple=True, help='Additional file patterns to ignore')
@click.option('--verbose', '-v', is_flag=True, help='Show verbose output')
def compare(backup_dir: str, new_files_dir: str, ignore: tuple, verbose: bool):
    """
    Compare two directories and show which files in new_files_dir already exist in backup_dir.

    BACKUP_DIR: Directory containing your backup files
    NEW_FILES_DIR: Directory containing new candidate files for backup
    """
    backup_path = Path(backup_dir).resolve()
    new_files_path = Path(new_files_dir).resolve()

    if backup_path == new_files_path:
        click.echo("Error: Backup directory and new files directory cannot be the same.", err=True)
        sys.exit(1)

    # Convert ignore tuple to list
    ignore_patterns = list(ignore) if ignore else None

    try:
        # Update backup directory database
        if verbose:
            click.echo(f"Updating backup directory database: {backup_path}")
        backup_db = FileDatabase(str(backup_path), ignore_patterns)
        backup_db.update()

        # Update new files directory database
        if verbose:
            click.echo(f"Updating new files directory database: {new_files_path}")
        new_files_db = FileDatabase(str(new_files_path), ignore_patterns)
        new_files_db.update()

        # Find duplicates
        duplicates = new_files_db.find_duplicates(backup_db)

        if duplicates:
            click.echo(f"\nFound {len(duplicates)} files in '{new_files_dir}' that already exist in '{backup_dir}':")
            click.echo()
            for new_file_path, backup_file_path in duplicates:
                click.echo(f"  {new_file_path} -> exists as {backup_file_path}")
        else:
            click.echo(f"\nNo duplicate files found. All files in '{new_files_dir}' are unique.")

    except KeyboardInterrupt:
        click.echo("\nOperation cancelled by user.", err=True)
        sys.exit(1)
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@click.group()
@click.version_option()
def main():
    """
    hashiby - A utility for managing file backups and detecting duplicates.

    This tool helps you manage backups by maintaining a database of file hashes
    and comparing directories to find duplicate files.
    """
    pass


# Add the compare command to the main group
main.add_command(compare)


if __name__ == '__main__':
    main()
