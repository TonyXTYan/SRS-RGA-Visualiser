"""Cache corruption must not hide an otherwise valid original RGA file."""
import json
import os
import sqlite3
import struct
import time

import pytest

from rga_visualiser.rga_visualiser import BLOCK_MARKER, MAGIC, parse_rgadata
from rga_visualiser.scan_cache import ScanCache


def write_fixture(path):
    config = json.dumps({"cfgs": [{"startMass": 1, "stopMass": 2, "pointsPerAmu": 1}]}).encode()
    body = MAGIC + BLOCK_MARKER + struct.pack("<I", len(config)) + config
    body += BLOCK_MARKER + struct.pack("<I", 0)
    body += struct.pack("<II2f", 0, 2, 1.0, 2.0)
    body += struct.pack("<III2f", 1000, 0, 2, 3.0, 4.0)
    path.write_bytes(body)
    old = time.time() - 60
    os.utime(path, (old, old))


@pytest.mark.parametrize(
    ("column", "damaged"),
    [
        ("masses", b"\x00" * 9),  # misaligned length
        ("config_indices", struct.pack("<q", 0)),  # unequal metadata array lengths
        ("elapsed", struct.pack("<3d", 0, 1, 2)),  # extra entries would be silently ignored
        ("point_counts", struct.pack("<2q", -1, 5)),  # same total, impossible individual scan
        ("masses", struct.pack("<d", 1)),  # mass grid and point-count mismatch
        ("scan_values", "corrupted"),  # SQLite permits text in a BLOB-affinity column
    ],
)
def test_corrupt_row_is_reparsed_and_repaired(tmp_path, column, damaged):
    source = tmp_path / "synthetic.rgadata"
    write_fixture(source)
    expected = parse_rgadata(source)
    database = tmp_path / "scans.sqlite"
    with ScanCache(database) as cache:
        assert cache.load(source) == expected

    with sqlite3.connect(database) as db:
        db.execute(f"UPDATE files SET {column} = ?", (damaged,))

    with ScanCache(database) as cache:
        assert cache.load(source) == expected
        assert cache.hits == 0
        assert cache.problem is not None

    # The original file was never modified; the repaired cache is usable.
    with ScanCache(database) as cache:
        assert cache.load(source) == expected
        assert cache.hits == 1
        assert cache.problem is None
