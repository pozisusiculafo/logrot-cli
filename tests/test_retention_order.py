import os
import tempfile
import unittest
from pathlib import Path

import logrot


class RetentionOrderTests(unittest.TestCase):
    def test_keep_zero_removes_archives(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            archive = directory / 'access.log.20240514T091500Z.gz'
            archive.write_bytes(b'')
            removed = logrot.prune_archives(directory, keep=0)
            self.assertEqual(removed, [archive])
            self.assertFalse(archive.exists())

    def test_dry_run_keeps_archives(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            archives = []
            for index in range(3):
                path = directory / f'access.log.2024051{index}T000000Z.gz'
                path.write_bytes(b'')
                os.utime(path, (100 + index, 100 + index))
                archives.append(path)
            removed = logrot.prune_archives(directory, keep=1, dry_run=True)
            self.assertEqual(set(removed), set(archives[:2]))
            for path in archives:
                self.assertTrue(path.exists())
