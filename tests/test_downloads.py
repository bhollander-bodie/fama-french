from io import BytesIO
import json
from pathlib import Path
import zipfile
import pytest
from src.downloads import csv_from_zip, download_latest, resolve_snapshot, validate_snapshot, DATASETS

ROOT = Path(__file__).resolve().parents[1]


def archive(name, payload):
    buffer = BytesIO()
    with zipfile.ZipFile(buffer, "w") as z:
        z.writestr(name, payload)
    return buffer.getvalue()


class LocalSession:
    """Replay immutable original inputs without internet access."""
    def get(self, url, timeout):
        stem = url.rsplit("/", 1)[-1].removesuffix("_CSV.zip")
        payload = (ROOT / "data/raw" / stem / (stem + ".csv")).read_bytes()
        class Response:
            content = archive(stem + ".csv", payload)
            def raise_for_status(self):
                pass
        result = Response()
        result.url = url
        return result


def test_success_preserves_originals_and_validates_snapshot(tmp_path):
    first, report = download_latest(tmp_path, session=LocalSession())
    original_manifest = (first / "manifest.json").read_bytes()
    second, _ = download_latest(tmp_path, session=LocalSession())
    assert first != second
    assert (first / "manifest.json").read_bytes() == original_manifest
    assert resolve_snapshot(tmp_path / "data/raw", "latest") == second
    assert resolve_snapshot(tmp_path / "data/raw", first.name) == first
    assert report["latest_common_month"] == "2026-08-31"
    assert report["datasets"]["factor"]["vintage"] == "202608"
    assert resolve_snapshot(tmp_path / "data/raw") == tmp_path / "data/raw"


def test_failed_download_keeps_latest_pointer(tmp_path):
    first, _ = download_latest(tmp_path, session=LocalSession())
    pointer = first.parent / "latest.json"
    before = pointer.read_bytes()
    class FailingSession(LocalSession):
        calls = 0
        def get(self, url, timeout):
            self.calls += 1
            if self.calls == 2:
                raise RuntimeError("interrupted request")
            return super().get(url, timeout)
    with pytest.raises(RuntimeError):
        download_latest(tmp_path, session=FailingSession())
    assert pointer.read_bytes() == before
    assert not list(first.parent.glob(".download-*"))


def test_bad_and_ambiguous_zip():
    with pytest.raises(zipfile.BadZipFile):
        csv_from_zip(b"<html>error</html>", "expected.csv")
    with pytest.raises(ValueError):
        csv_from_zip(archive("other.csv", b"x"), "expected.csv")
    buffer = BytesIO()
    with zipfile.ZipFile(buffer, "w") as z:
        z.writestr("a/expected.csv", b"a")
        z.writestr("b/expected.csv", b"b")
    with pytest.raises(ValueError):
        csv_from_zip(buffer.getvalue(), "expected.csv")


def test_mixed_vintage_rejected(tmp_path):
    for _, (folder, stem, _) in DATASETS.items():
        directory = tmp_path / folder
        directory.mkdir()
        text = (ROOT / "data/raw" / folder / (stem + ".csv")).read_text(encoding="utf-8-sig")
        if stem == "F-F_Research_Data_Factors":
            text = text.replace("202608 CRSP database", "202609 CRSP database", 1)
        (directory / (stem + ".csv")).write_text(text, encoding="utf-8")
    with pytest.raises(ValueError, match="different CRSP vintages"):
        validate_snapshot(tmp_path)


def test_snapshot_path_escape_rejected(tmp_path):
    with pytest.raises(ValueError):
        resolve_snapshot(tmp_path, "../../outside")
