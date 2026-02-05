\
from __future__ import annotations

import io
import json
import os
import sqlite3
import zipfile
from pathlib import Path
from typing import Dict, Optional

from .db import connect_db
from .pdf_parser import parse_pdf
from .utils import parse_prefix_from_filename, sha256_bytes


def load_config(config_path: str) -> dict:
    with open(config_path, "r", encoding="utf-8") as f:
        return json.load(f)


def ingest_zip_to_sqlite(
    zip_path: str,
    db_path: str,
    config_path: str,
    ignore_known_hourlies: bool = False,
) -> None:
    cfg = load_config(config_path)
    prefix_map: Dict[str, str] = cfg.get("prefix_map", {})

    con = connect_db(db_path)
    cur = con.cursor()

    with zipfile.ZipFile(zip_path, "r") as zf:
        for name in zf.namelist():
            if not name.lower().endswith(".pdf"):
                continue

            filename = os.path.basename(name)
            prefix = parse_prefix_from_filename(filename)
            if prefix is None:
                # ignora PDFs fora do padrão MPFM (ex.: PVTCalibration) por default
                continue

            report_type = prefix_map.get(prefix, "UNKNOWN")
            if report_type == "UNKNOWN":
                continue

            data = zf.read(name)
            sha = sha256_bytes(data)

            if ignore_known_hourlies:
                # evita reprocessar o mesmo arquivo
                q = "SELECT 1 FROM mpfm_values WHERE source_sha256 = ? LIMIT 1"
                if cur.execute(q, (sha,)).fetchone() is not None:
                    continue

            # parse pdf in-memory
            with io.BytesIO(data) as bio:
                # pdfplumber aceita path; então precisamos salvar temp
                tmp = Path(db_path).parent / f"__tmp__{filename}"
                tmp.write_bytes(bio.getvalue())
                try:
                    parsed = parse_pdf(str(tmp))
                finally:
                    if tmp.exists():
                        tmp.unlink(missing_ok=True)

            header = parsed.header
            gran = header["granularity"]

            for cell in parsed.cells:
                cur.execute(
                    """
                    INSERT INTO mpfm_values(
                      source_file, source_sha256, report_type, granularity,
                      report_datetime, period_start, period_end, production_date, hour_index,
                      page, section_type, asset_name, asset_tag,
                      section_header, section_group,
                      metric_name, unit, column_name,
                      value_num, value_raw, value_kind
                    ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                    """,
                    (
                        filename, sha, report_type, gran,
                        header.get("report_datetime"),
                        header["period_start"], header["period_end"], header["production_date"], header.get("hour_index"),
                        cell.page, cell.section_type, cell.asset_name, cell.asset_tag,
                        cell.section_header, cell.section_group,
                        cell.metric_name, cell.unit, cell.column_name,
                        cell.value_num, cell.value_raw, cell.value_kind
                    ),
                )

    con.commit()
    con.close()
