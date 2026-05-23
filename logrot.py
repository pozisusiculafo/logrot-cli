'''Size-based rotation for nginx access logs.'''

from __future__ import annotations

import argparse
import gzip
import shutil
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Sequence

DEFAULT_MAX_BYTES = 10 * 1024 * 1024
DEFAULT_KEEP = 7
ARCHIVE_GLOB = '*.log.*.gz'


@dataclass(frozen=True)
class Rotation:
    '''Result of checking one log file.'''

    source: Path
    archive: Path | None
    original_size: int

    @property
    def rotated(self) -> bool:
        return self.archive is not None


def utc_timestamp(now: datetime | None = None) -> str:
    '''Return a compact UTC timestamp for archive names.'''
    moment = now or datetime.now(timezone.utc)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment.astimezone(timezone.utc).strftime('%Y%m%dT%H%M%SZ')


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog='logrot',
        description='Gzip nginx access logs that exceed a size limit.',
    )
    parser.add_argument(
        '--dir',
        dest='directory',
        type=Path,
        required=True,
        help='directory containing .log files',
    )
    parser.add_argument(
        '--max-bytes',
        type=int,
        default=DEFAULT_MAX_BYTES,
        help='rotate files at or above this size',
    )
    parser.add_argument(
        '--keep',
        type=int,
        default=DEFAULT_KEEP,
        help='number of gzip archives to keep',
    )
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='show work without changing files',
    )
    args = parser.parse_args(argv)
    if args.max_bytes <= 0:
        parser.error('--max-bytes must be greater than zero')
    if args.keep < 0:
        parser.error('--keep must be zero or greater')
    return args


def log_files(directory: Path) -> list[Path]:
    '''Return regular .log files in sorted order.'''
    return sorted(path for path in directory.glob('*.log') if path.is_file())


def next_archive_path(source: Path, now: datetime | None = None) -> Path:
    '''Choose a timestamped gzip path that does not exist yet.'''
    stamp = utc_timestamp(now)
    candidate = source.with_name(f'{source.name}.{stamp}.gz')
    counter = 1
    while candidate.exists():
        candidate = source.with_name(f'{source.name}.{stamp}-{counter}.gz')
        counter += 1
    return candidate


def compress_and_truncate(source: Path, archive: Path) -> None:
    '''Write a gzip copy of source and clear the original file.'''
    with source.open('rb') as handle, gzip.open(archive, 'wb', compresslevel=6) as output:
        shutil.copyfileobj(handle, output)
    source.write_bytes(b'')


def rotate_file(
    source: Path,
    max_bytes: int,
    now: datetime | None = None,
    dry_run: bool = False,
) -> Rotation:
    '''Rotate one file when it reaches the size limit.'''
    size = source.stat().st_size
    if size < max_bytes:
        return Rotation(source=source, archive=None, original_size=size)
    archive = next_archive_path(source, now)
    if not dry_run:
        compress_and_truncate(source, archive)
    return Rotation(source=source, archive=archive, original_size=size)


def prune_archives(directory: Path, keep: int, dry_run: bool = False) -> list[Path]:
    '''Delete old archives, keeping the newest count.'''
    if keep < 0:
        raise ValueError('keep must be zero or greater')
    archives = [path for path in directory.glob(ARCHIVE_GLOB) if path.is_file()]
    archives.sort(key=lambda path: path.stat().st_mtime, reverse=True)
    removed: list[Path] = []
    for path in archives[keep:]:
        if not dry_run:
            path.unlink()
        removed.append(path)
    return removed


def rotate_directory(
    directory: Path,
    max_bytes: int,
    keep: int,
    now: datetime | None = None,
    dry_run: bool = False,
) -> list[Rotation]:
    '''Rotate all matching logs and prune old archives.'''
    rotations = [
        rotate_file(path, max_bytes, now=now, dry_run=dry_run)
        for path in log_files(directory)
    ]
    prune_archives(directory, keep, dry_run=dry_run)
    return rotations


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    directory: Path = args.directory
    if not directory.is_dir():
        print(f'logrot: directory not found: {directory}', file=sys.stderr)
        return 2
    rotations = rotate_directory(
        directory,
        args.max_bytes,
        args.keep,
        dry_run=args.dry_run,
    )
    rotated = [item for item in rotations if item.rotated]
    for item in rotated:
        action = 'would rotate' if args.dry_run else 'rotated'
        print(
            f'{action} {item.source.name} ({item.original_size} bytes) '
            f'-> {item.archive.name}'
        )
    if args.dry_run:
        print(f'checked {len(rotations)} log files; would rotate {len(rotated)}')
    else:
        print(f'checked {len(rotations)} log files; rotated {len(rotated)}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
