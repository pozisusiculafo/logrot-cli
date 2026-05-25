import gzip
import os
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

import logrot

FIXED = datetime(2024, 5, 14, 9, 15, 0, tzinfo=timezone.utc)


class RotationTests(unittest.TestCase):
    def test_rotates_file_at_threshold(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            source = directory / 'access.log'
            payload = b'x' * 2048
            source.write_bytes(payload)
            result = logrot.rotate_file(source, 1024, now=FIXED)
            self.assertTrue(result.rotated)
            self.assertEqual(source.read_bytes(), b'')
            self.assertIsNotNone(result.archive)
            archive = result.archive
            self.assertEqual(archive.name, 'access.log.20240514T091500Z.gz')
            with gzip.open(archive, 'rb') as handle:
                self.assertEqual(handle.read(), payload)

    def test_leaves_small_file_alone(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            source = directory / 'access.log'
            source.write_bytes(b'small')
            result = logrot.rotate_file(source, 1024, now=FIXED)
            self.assertFalse(result.rotated)
            self.assertEqual(source.read_bytes(), b'small')

    def test_collision_adds_counter(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            source = directory / 'access.log'
            source.write_bytes(b'x' * 2048)
            first = logrot.next_archive_path(source, FIXED)
            first.write_bytes(b'')
            second = logrot.next_archive_path(source, FIXED)
            self.assertEqual(second.name, 'access.log.20240514T091500Z-1.gz')

    def test_prune_keeps_newest_archives(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            archives = []
            for index in range(3):
                path = directory / f'access.log.2024051{index}T000000Z.gz'
                path.write_bytes(b'')
                os.utime(path, (100 + index, 100 + index))
                archives.append(path)
            removed = logrot.prune_archives(directory, keep=2)
            self.assertEqual(removed, [archives[0]])
            self.assertFalse(archives[0].exists())
            self.assertTrue(archives[1].exists())
            self.assertTrue(archives[2].exists())

    def test_rotate_directory_handles_mixed_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            large = directory / 'access.log'
            small = directory / 'error.log'
            large.write_bytes(b'x' * 2048)
            small.write_bytes(b'small')
            results = logrot.rotate_directory(directory, 1024, 7, now=FIXED)
            self.assertEqual(len(results), 2)
            self.assertEqual([item.rotated for item in results], [True, False])
            self.assertEqual(small.read_bytes(), b'small')
