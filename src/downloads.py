"""Download immutable French-library snapshots and validate before publishing them."""
from datetime import datetime, timezone
from io import BytesIO
import contextlib
import hashlib
import io
import json
from pathlib import Path
import re
import tempfile
import uuid
import zipfile

import numpy as np
import pandas as pd
import requests
from .data import load_monthly_table, clean_monthly_returns, check_column_order

DATASETS = {
    "six": ("6_Portfolios_2x3", "6_Portfolios_2x3", 6),
    "twenty_five": ("25_Portfolios_5x5", "25_Portfolios_5x5", 25),
    "factor": ("F-F_Research_Data_Factors", "F-F_Research_Data_Factors", 4),
}
BASE_URL = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/"


def csv_from_zip(payload, expected_name):
    """Read only the expected CSV; never extract archive paths to the filesystem."""
    with zipfile.ZipFile(BytesIO(payload)) as archive:
        candidates = [i for i in archive.infolist()
                      if not i.is_dir() and Path(i.filename).name.lower() == expected_name.lower()]
        if len(candidates) != 1:
            raise ValueError(f"Expected exactly one {expected_name} in download.")
        if candidates[0].file_size > 50_000_000:
            raise ValueError("Unexpectedly large CSV download.")
        return archive.read(candidates[0])


def validate_snapshot(directory):
    """Validate schema, units, dates and factor reconstruction without altering raw CSVs."""
    tables, info = {}, {}
    for key, (folder, stem, count) in DATASETS.items():
        path = directory / folder / f"{stem}.csv"
        header = path.read_text(encoding="utf-8-sig").splitlines()[0]
        match = re.search(r"(\d{6}) CRSP database", header)
        if not match:
            raise ValueError(f"{key}: unrecognized data-vintage header: {header}")
        section = None if key == "factor" else "Average Value Weighted Returns -- Monthly"
        with contextlib.redirect_stdout(io.StringIO()):
            raw = load_monthly_table(path, section=section)
            table = clean_monthly_returns(raw)
        if key == "factor":
            expected = ["Mkt-RF", "SMB", "HML", "RF"]
        elif key == "six":
            expected = ["SMALL LoBM", "ME1 BM2", "SMALL HiBM", "BIG LoBM", "ME2 BM2", "BIG HiBM"]
        else:
            corners = {(1,1): "SMALL LoBM", (1,5): "SMALL HiBM", (5,1): "BIG LoBM", (5,5): "BIG HiBM"}
            expected = [corners.get((s,v), f"ME{s} BM{v}") for s in range(1,6) for v in range(1,6)]
        with contextlib.redirect_stdout(io.StringIO()):
            check_column_order(table, expected, key)
        calendar = pd.date_range(table.index.min(), table.index.max(), freq="ME")
        if table.index.has_duplicates or not table.index.equals(calendar):
            raise ValueError(f"{key}: duplicate, skipped, or unordered months.")
        if not np.isfinite(table.to_numpy()).all():
            raise ValueError(f"{key}: missing or infinite returns require review before activation.")
        if len(table.columns) != count:
            raise ValueError(f"{key}: unexpected column count.")
        tables[key] = table
        info[key] = {"vintage": match[1], "header": header, "months": len(table),
                     "start": str(table.index.min().date()), "end": str(table.index.max().date()),
                     "csv_sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
    if len({x["vintage"] for x in info.values()}) != 1:
        raise ValueError("Downloads have different CRSP vintages; retry after the release finishes.")
    if not all(t.index.equals(tables["factor"].index) for t in tables.values()):
        raise ValueError("Downloaded monthly coverage differs across datasets; review before activation.")
    six = tables["six"]
    reconstruction = pd.DataFrame({
        "SMB": six.iloc[:,:3].mean(axis=1) - six.iloc[:,3:].mean(axis=1),
        "HML": (six.iloc[:,2]+six.iloc[:,5]-six.iloc[:,0]-six.iloc[:,3])/2,
    })
    difference = reconstruction - tables["factor"][["SMB", "HML"]]
    if (difference.abs() > 0.000051 + 1e-12).any().any():
        raise ValueError("Reconstructed factors exceed the existing rounding tolerance; investigate this vintage.")
    return {"datasets": info, "latest_common_month": info["factor"]["end"],
            "factor_max_absolute_difference": difference.abs().max().to_dict()}


def download_latest(project_root, session=None):
    """Publish a new snapshot and latest.json only after all three downloads pass checks."""
    root = Path(project_root) / "data/raw/snapshots"
    root.mkdir(parents=True, exist_ok=True)
    client = session or requests.Session()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    snapshot_id = stamp + "_" + uuid.uuid4().hex[:8]
    with tempfile.TemporaryDirectory(prefix=".download-", dir=root) as temporary:
        stage = Path(temporary)
        sources = {}
        for key, (folder, stem, _) in DATASETS.items():
            url = BASE_URL + stem + "_CSV.zip"
            response = client.get(url, timeout=(15, 90))
            response.raise_for_status()
            payload = response.content
            csv = csv_from_zip(payload, stem + ".csv")
            destination = stage / folder
            destination.mkdir()
            (destination / (stem + ".csv")).write_bytes(csv)
            (stage / (stem + "_CSV.zip")).write_bytes(payload)
            sources[key] = {"url": url, "resolved_url": response.url,
                            "downloaded_at_utc": datetime.now(timezone.utc).isoformat(),
                            "zip_sha256": hashlib.sha256(payload).hexdigest()}
        report = validate_snapshot(stage)
        report.update(snapshot_id=snapshot_id, sources=sources)
        (stage / "manifest.json").write_text(json.dumps(report, indent=2)+"\n", encoding="utf-8")
        # Copy into a new immutable directory; failed preflight never touches latest.json.
        import shutil
        final = root / snapshot_id
        shutil.copytree(stage, final)
        pointer = root / (".latest-" + uuid.uuid4().hex + ".json")
        pointer.write_text(json.dumps({"snapshot_id": snapshot_id}, indent=2)+"\n", encoding="utf-8")
        pointer.replace(root / "latest.json")
    return final, report


def resolve_snapshot(raw_dir, selection=None):
    """None retains the original data; 'latest' selects the last successful download."""
    raw_dir = Path(raw_dir)
    if selection is None:
        return raw_dir
    root = (raw_dir / "snapshots").resolve()
    if selection == "latest":
        selection = json.loads((root / "latest.json").read_text(encoding="utf-8"))["snapshot_id"]
    if not isinstance(selection, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", selection):
        raise ValueError("Invalid snapshot ID.")
    target = (root / selection).resolve()
    if target.parent != root or target.name != selection or not (target / "manifest.json").is_file():
        raise ValueError("Select an existing snapshot ID inside data/raw/snapshots.")
    return target
