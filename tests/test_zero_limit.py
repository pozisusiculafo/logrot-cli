import tempfile
import unittest
from pathlib import Path

import logrot


class SizeLimitTests(unittest.TestCase):
    def test_zero_max_bytes_exits(self):
        with self.assertRaises(SystemExit):
            logrot.parse_args(['--dir', '/tmp', '--max-bytes', '0'])

    def test_negative_keep_exits(self):
        with self.assertRaises(SystemExit):
            logrot.parse_args(['--dir', '/tmp', '--keep', '-1'])

    def test_empty_log_is_not_rotated(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / 'empty.log'
            source.write_bytes(b'')
            result = logrot.rotate_file(source, 1)
            self.assertFalse(result.rotated)
