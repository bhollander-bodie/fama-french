"""Input integrity across Git archives and working trees."""
import hashlib

import pytest

import json
from pathlib import Path

from src.inputs import matches_input_hash


def test_checkout_matches_paper_reference():
    root = Path(__file__).resolve().parents[1]
    config = json.loads((root / "reproduction.json").read_text(encoding="utf-8"))
    name = "FF3_paper_figures.csv"
    assert matches_input_hash(root / name, config["input_sha256"][name])


@pytest.mark.parametrize("name", ["returns.csv", "manifest.json"])
def test_uniform_checkout_conversion_in_either_direction(tmp_path, name):
    path = tmp_path / name
    lf = b"first\nsecond\n"
    crlf = b"first\r\nsecond\r\n"
    for pinned, checkout in [(lf, crlf), (crlf, lf)]:
        path.write_bytes(checkout)
        assert matches_input_hash(path, hashlib.sha256(pinned).hexdigest())


@pytest.mark.parametrize("name, original, changed", [
    ("archive.zip", b"PK\r\n", b"PK\n"),
    ("notes.txt", b"a\r\n", b"a\n"),
    ("returns.csv", b"1\r\n2\r\n", b"1\n3\n"),
    ("manifest.json", b"{}\r\n", b"{}"),
    ("returns.csv", b"1\n2\n", b"1\r\n2\n"),
    ("returns.csv", b"1\r2\n", b"1\r2\r\n"),
])
def test_other_byte_changes_fail(tmp_path, name, original, changed):
    path = tmp_path / name
    digest = hashlib.sha256(original).hexdigest()
    path.write_bytes(original)
    assert matches_input_hash(path, digest)
    path.write_bytes(changed)
    assert not matches_input_hash(path, digest)
