\
from pathlib import Path
import sqlite3
import zipfile

from src.db import ensure_schema
from src.pipeline import ingest_zip_to_sqlite
from src.reconcile import compute_reconciliation


def test_ingest_and_recon_sample(tmp_path: Path):
    db = tmp_path / "mpfm.sqlite"
    ensure_schema(str(db))
    ingest_zip_to_sqlite(
        zip_path="sample_data/24-01_MPFM.zip",
        db_path=str(db),
        config_path="templates/config.json",
        ignore_known_hourlies=False,
    )
    df = compute_reconciliation(str(db), "2026-01-24")
    assert not df.empty
    # deve haver ao menos 24 hourlies somados para alguma tag
    assert (df["hours_present"] == 24).any()
