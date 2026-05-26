import contextlib
import io
import tempfile
import unittest
from pathlib import Path

import logrot


class CliTests(unittest.TestCase):
    def test_parse_args_defaults(self):
        args = logrot.parse_args(['--dir', '/tmp'])
        self.assertEqual(args.max_bytes, logrot.DEFAULT_MAX_BYTES)
        self.assertEqual(args.keep, logrot.DEFAULT_KEEP)
        self.assertFalse(args.dry_run)

    def test_parse_args_rejects_zero_max_bytes(self):
        with self.assertRaises(SystemExit):
            logrot.parse_args(['--dir', '/tmp', '--max-bytes', '0'])

    def test_main_reports_missing_directory(self):
        with contextlib.redirect_stderr(io.StringIO()):
            code = logrot.main(['--dir', '/path/that/does/not/exist'])
        self.assertEqual(code, 2)

    def test_main_rotates_and_prints(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            source = directory / 'access.log'
            source.write_bytes(b'x' * 2048)
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = logrot.main(['--dir', str(directory), '--max-bytes', '1024'])
            self.assertEqual(code, 0)
            self.assertIn('rotated access.log', output.getvalue())
            self.assertEqual(source.read_bytes(), b'')

    def test_main_dry_run_keeps_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            source = directory / 'access.log'
            payload = b'x' * 2048
            source.write_bytes(payload)
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = logrot.main([
                    '--dir', str(directory), '--max-bytes', '1024', '--dry-run'
                ])
            self.assertEqual(code, 0)
            self.assertEqual(source.read_bytes(), payload)
            self.assertIn('would rotate', output.getvalue())
