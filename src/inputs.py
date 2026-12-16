"""Resolve local French data without bundling return series in the repository."""
import hashlib
import json
from pathlib import Path

from .downloads import DATASETS, download_latest, resolve_snapshot, validate_snapshot


def matches_input_hash(path, expected):
    """Allow only a uniform LF/CRLF checkout conversion of a pinned CSV or JSON."""
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() == expected:
        return True
    if path.suffix.lower() not in {'.csv', '.json'}:
        return False

    if b'\r' not in data:
        alternate = data.replace(b'\n', b'\r\n')
    else:
        remaining = data.replace(b'\r\n', b'')
        if b'\r' in remaining or b'\n' in remaining:
            return False
        alternate = data.replace(b'\r\n', b'\n')
    return hashlib.sha256(alternate).hexdigest() == expected


def check_file(path, digest):
    if not path.is_file() or not matches_input_hash(path, digest):
        raise ValueError(f"Input missing or changed: {path.name}")


def verify_snapshot(directory):
    """Validate a local download against its own manifest, then check the data."""
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    if manifest["snapshot_id"] != directory.name:
        raise ValueError("Snapshot ID differs from the local directory name.")
    for key, (folder, stem, _) in DATASETS.items():
        check_file(directory / (stem + "_CSV.zip"), manifest["sources"][key]["zip_sha256"])
        check_file(directory / folder / (stem + ".csv"), manifest["datasets"][key]["csv_sha256"])
    checked = validate_snapshot(directory)
    for key in DATASETS:
        for field in ("vintage", "months", "start", "end"):
            if checked["datasets"][key][field] != manifest["datasets"][key][field]:
                raise ValueError(f"{key}: {field} differs from the local manifest.")
    return checked


def prepare_inputs(root, selection="auto", *, allow_download=True):
    """Prefer the reference release, then a cached download. Never replace bad inputs."""
    root = Path(root)
    config = json.loads((root / "reproduction.json").read_text(encoding="utf-8"))
    reference = config["snapshot_id"]
    hashes = config["input_sha256"]
    check_file(root / "FF3_paper_figures.csv", hashes["FF3_paper_figures.csv"])
    raw = root / "data/raw"
    snapshots = raw / "snapshots"
    if selection == "auto":
        selection = reference if (snapshots / reference).exists() else "latest"
    if selection == "pinned":
        selection = reference

    if selection == "latest" and not (snapshots / "latest.json").exists():
        if not allow_download:
            raise FileNotFoundError("No local download. Run scripts/reproduce.py first.")
        print("Downloading three archives directly from the Kenneth French Data Library.", flush=True)
        directory, _ = download_latest(root)
    else:
        if selection == reference and not (snapshots / reference).exists():
            raise FileNotFoundError(
                f"The published snapshot {reference} is unavailable locally. "
                "Run without --snapshot pinned to use a validated current vintage."
            )
        directory = resolve_snapshot(raw, selection)

    pinned = directory.name == reference
    if pinned:
        for relative, expected in hashes.items():
            check_file(root / relative, expected)
    checked = verify_snapshot(directory)
    if checked["latest_common_month"] < config["analysis_end"]:
        raise ValueError(f"Snapshot does not cover the analysis endpoint {config['analysis_end']}.")
    return {
        "snapshot_id": directory.name,
        "vintage": checked["datasets"]["factor"]["vintage"],
        "latest_common_month": checked["latest_common_month"],
        "analysis_end": config["analysis_end"],
        "pinned": pinned,
        "manifest_sha256": hashlib.sha256((directory / "manifest.json").read_bytes()).hexdigest(),
    }
