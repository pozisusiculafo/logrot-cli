# logrot-cli

A small Python utility for nginx access logs. It checks `*.log` files in a directory, compresses files that reach the size limit, and keeps a bounded number of gzip archives. It uses only the standard library, so you can run it on a server without installing extra packages.

## Quick start

Run a dry run first to see which files would rotate:

```sh
python logrot.py --dir /var/log/nginx --max-bytes 10485760 --keep 7 --dry-run
```

Sample output:

```text
would rotate access.log (12582912 bytes) -> access.log.20240514T091500Z.gz
checked 3 log files; would rotate 1
```

Then run the same command without `--dry-run`:

```sh
python logrot.py --dir /var/log/nginx --max-bytes 10485760 --keep 7
```

Typical output:

```text
rotated access.log (12582912 bytes) -> access.log.20240514T091500Z.gz
checked 3 log files; rotated 1
```

## How it works

The script looks for regular files ending in `.log` inside `--dir`.

For each file, it compares the current size with `--max-bytes`.

If the file is large enough, it writes a timestamped gzip archive next to the original and truncates the original file. Truncating the same path keeps nginx writing to the same file name.

After rotation, it sorts archives named `*.log.*.gz` by modification time and removes the oldest ones beyond `--keep`.

A fixed timestamp can be supplied from tests, which makes archive names predictable.

## Options and output

| Flag | Default | Purpose |
| --- | --- | --- |
| `--dir` | required | Directory containing nginx `.log` files |
| `--max-bytes` | `10485760` | Rotate files at or above this size |
| `--keep` | `7` | Number of gzip archives to retain |
| `--dry-run` | off | Print intended work without changing files |

Exit codes:

- `0`: the scan completed, even when nothing rotated.
- `2`: the directory is missing or the arguments are invalid.

The summary line reports how many `.log` files were checked and how many were rotated.

## Project layout

```text
logrot.py              command line entry point and rotation helpers
tests/test_logrot.py   rotation, gzip, and retention tests
tests/test_cli.py      argument and exit-code tests
pyproject.toml         package metadata
```

## Development and tests

Run the test suite from the repository root:

```sh
python -m unittest discover -s tests -t . -v
```

Compile-check the module:

```sh
python -m py_compile logrot.py
```

The tests create temporary directories and do not touch real nginx logs.

## Limitations and license

The tool does not send a signal to nginx. It uses truncation, so the running process should keep the same file open.

It does not parse log lines or calculate request statistics.

Released under the MIT license. Source: https://github.com/pozisusiculafo/logrot-cli
