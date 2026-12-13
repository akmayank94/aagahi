"""Hugging Face Hub storage (D-019): `<ns>/aagahi-data` (archive) and `<ns>/aagahi-live` (latest JSON).

Archive layout (one file per hourly run, partitioned by UTC date):
    raw/openaq/date=YYYY-MM-DD/HHMM.parquet
    raw/weather_gfs/date=YYYY-MM-DD/HHMM.parquet
    raw/cams_openmeteo/date=YYYY-MM-DD/HHMM.parquet
    forecast_archive/date=YYYY-MM-DD/HHMM.parquet
    cams_ratios/date=YYYY-MM-DD/HHMM.parquet   (D-032 station correction factors used this hour)
    runs/date=YYYY-MM-DD/HHMM.json
"""

from __future__ import annotations

import logging
import os
from datetime import datetime
from pathlib import Path

import polars as pl

log = logging.getLogger(__name__)

DATA_REPO = "aagahi-data"
LIVE_REPO = "aagahi-live"


def archive_paths(issued: datetime) -> dict[str, str]:
    d, hm = issued.strftime("%Y-%m-%d"), issued.strftime("%H%M")
    return {
        "obs": f"raw/openaq/date={d}/{hm}.parquet",
        "weather": f"raw/weather_gfs/date={d}/{hm}.parquet",
        "cams": f"raw/cams_openmeteo/date={d}/{hm}.parquet",
        "forecast": f"forecast_archive/date={d}/{hm}.parquet",
        "ratios": f"cams_ratios/date={d}/{hm}.parquet",
        "run": f"runs/date={d}/{hm}.json",
    }


def write_archive(frames: dict[str, pl.DataFrame | None], issued: datetime, root: Path) -> list[str]:
    written = []
    for key, rel in archive_paths(issued).items():
        df = frames.get(key)
        if df is None or key == "run":
            continue
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        df.write_parquet(p, compression="zstd")
        written.append(rel)
    return written


def upload(
    local_dir: Path, repo: str, message: str, path_in_repo: str = "", allow_patterns: list[str] | None = None
) -> str:
    """Upload a folder to <namespace>/<repo> (dataset). Creates the repo if missing. Returns the repo id.

    The token comes from HF_TOKEN, or else from a saved `hf auth login` on this machine.
    """
    from huggingface_hub import HfApi

    api = HfApi(token=os.environ.get("HF_TOKEN") or None)
    ns = os.environ.get("AAGAHI_HF_NAMESPACE") or api.whoami()["name"]
    repo_id = f"{ns}/{repo}"
    api.create_repo(repo_id, repo_type="dataset", exist_ok=True)
    api.upload_folder(
        folder_path=str(local_dir),
        repo_id=repo_id,
        repo_type="dataset",
        path_in_repo=path_in_repo,
        allow_patterns=allow_patterns,
        commit_message=message,
    )
    log.info("uploaded %s -> %s", local_dir, repo_id)
    return repo_id


def download(repo: str, local_dir: Path, allow_patterns: list[str]) -> Path:
    """Download part of <namespace>/<repo> (dataset) into local_dir; returns local_dir."""
    from huggingface_hub import HfApi, snapshot_download

    token = os.environ.get("HF_TOKEN") or None
    ns = os.environ.get("AAGAHI_HF_NAMESPACE") or HfApi(token=token).whoami()["name"]
    snapshot_download(
        f"{ns}/{repo}", repo_type="dataset", local_dir=str(local_dir), allow_patterns=allow_patterns, token=token
    )
    return local_dir
