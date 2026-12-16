from io import BytesIO
import json
import hashlib
import zipfile
import pytest
from src.downloads import csv_from_zip, download_latest, resolve_snapshot, validate_snapshot, DATASETS

from src.inputs import prepare_inputs


def example_csv(stem, vintage="202608"):
    """Invented observations with SMB = 1% and HML = 2% in both months."""
    if stem == "F-F_Research_Data_Factors":
        title = ""
        columns = ["Mkt-RF", "SMB", "HML", "RF"]
        values = [3, 1, 2, 0.1]
    else:
        title = "Average Value Weighted Returns -- Monthly\n"
        if stem == "6_Portfolios_2x3":
            columns = ["SMALL LoBM", "ME1 BM2", "SMALL HiBM", "BIG LoBM", "ME2 BM2", "BIG HiBM"]
            values = [1, 2, 3, 0, 1, 2]
        else:
            sizes = ["SMALL", "ME2", "ME3", "ME4", "BIG"]
            values_bm = ["LoBM", "BM2", "BM3", "BM4", "HiBM"]
            columns = [f"{sizes[i-1]} {values_bm[j-1]}" if i in (1, 5) and j in (1, 5)
                       else f"ME{i} BM{j}" for i in range(1, 6) for j in range(1, 6)]
            values = list(range(25))
    rows = [f"This file was created using the {vintage} CRSP database.", title + "," + ",".join(columns)]
    rows += [month + "," + ",".join(map(str, values)) for month in ("202607", "202608")]
    return ("\n".join(rows) + "\n\n").encode()


def archive(name, payload):
    buffer = BytesIO()
    with zipfile.ZipFile(buffer, "w") as z:
        z.writestr(name, payload)
    return buffer.getvalue()


class LocalSession:
    """Serve synthetic archives without network access or local data."""
    def get(self, url, timeout):
        stem = url.rsplit("/", 1)[-1].removesuffix("_CSV.zip")
        payload = example_csv(stem)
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
        vintage = "202609" if stem == "F-F_Research_Data_Factors" else "202608"
        (directory / (stem + ".csv")).write_bytes(example_csv(stem, vintage))
    with pytest.raises(ValueError, match="different CRSP vintages"):
        validate_snapshot(tmp_path)


def test_snapshot_path_escape_rejected(tmp_path):
    with pytest.raises(ValueError):
        resolve_snapshot(tmp_path, "../../outside")

def test_clean_checkout_download_cache_and_integrity(tmp_path, monkeypatch):
    paper = tmp_path / "FF3_paper_figures.csv"
    paper.write_bytes(b"synthetic")
    config = {"snapshot_id": "original", "analysis_end": "2026-08-31",
              "input_sha256": {paper.name: hashlib.sha256(paper.read_bytes()).hexdigest()}}
    (tmp_path / "reproduction.json").write_text(json.dumps(config))
    calls = []

    def download(root):
        calls.append(root)
        return download_latest(root, session=LocalSession())

    monkeypatch.setattr("src.inputs.download_latest", download)
    with pytest.raises(FileNotFoundError, match="unavailable"):
        prepare_inputs(tmp_path, "pinned")
    selected = prepare_inputs(tmp_path)
    assert not selected["pinned"] and selected["vintage"] == "202608"
    assert prepare_inputs(tmp_path) == selected
    assert prepare_inputs(tmp_path, selected["snapshot_id"]) == selected
    snapshots = tmp_path / "data/raw/snapshots"
    directory = snapshots / selected["snapshot_id"]
    archive = next(directory.glob("*.zip"))
    archive.write_bytes(b"modified")
    with pytest.raises(ValueError, match="changed"):
        prepare_inputs(tmp_path)
    assert calls == [tmp_path]


def test_broken_reference_never_falls_back_to_latest(tmp_path):
    reference, _ = download_latest(tmp_path, session=LocalSession())
    download_latest(tmp_path, session=LocalSession())
    paper = tmp_path / "FF3_paper_figures.csv"
    paper.write_bytes(b"synthetic")
    manifest = reference / "manifest.json"
    config = {"snapshot_id": reference.name, "analysis_end": "2026-08-31",
              "input_sha256": {p.relative_to(tmp_path).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                               for p in [paper, manifest]}}
    (tmp_path / "reproduction.json").write_text(json.dumps(config))
    assert prepare_inputs(tmp_path)["pinned"]
    manifest.write_bytes(manifest.read_bytes() + b" ")
    with pytest.raises(ValueError, match="changed"):
        prepare_inputs(tmp_path)
