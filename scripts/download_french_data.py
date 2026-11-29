"""Run from any directory with the project's Python environment."""
from pathlib import Path
import sys

project_root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(project_root))
from src.downloads import download_latest

if __name__ == "__main__":
    path, report = download_latest(project_root)
    print("Downloaded and validated:", path)
    print("CRSP vintage:", report["datasets"]["factor"]["vintage"])
    print("Latest common monthly observation:", report["latest_common_month"])
    print("Factor maximum absolute differences:", report["factor_max_absolute_difference"])
    print('To continue cleaning, set RAW_SNAPSHOT = "latest" (or this snapshot ID) in notebook 01, then run it.')
