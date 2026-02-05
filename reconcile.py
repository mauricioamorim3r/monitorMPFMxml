\
from __future__ import annotations

import sqlite3
import pandas as pd
from decimal import Decimal
from typing import Optional

from .db import connect_db


def compute_reconciliation(db_path: str, production_date: str) -> pd.DataFrame:
    con = connect_db(db_path)

    # Daily cells
    daily = pd.read_sql_query(
        """
        SELECT report_type, asset_tag, section_type, section_group, section_header,
               metric_name, unit, column_name, value_num
        FROM mpfm_values
        WHERE production_date = ?
          AND granularity = 'daily'
          AND value_kind = 'number'
        """,
        con,
        params=(production_date,),
    )

    # Hourly sum + hours_present
    hourly = pd.read_sql_query(
        """
        SELECT report_type, asset_tag, metric_name, unit, column_name,
               COUNT(DISTINCT hour_index) AS hours_present,
               SUM(value_num) AS sum_hourly
        FROM mpfm_values
        WHERE production_date = ?
          AND granularity = 'hourly'
          AND value_kind = 'number'
          AND hour_index IS NOT NULL
        GROUP BY report_type, asset_tag, metric_name, unit, column_name
        """,
        con,
        params=(production_date,),
    )

    con.close()

    df = daily.merge(
        hourly,
        on=["report_type","asset_tag","metric_name","unit","column_name"],
        how="left",
    )

    df["hours_present"] = df["hours_present"].fillna(0).astype(int)
    df["sum_hourly"] = df["sum_hourly"].fillna(0.0)

    df["diff"] = df["sum_hourly"] - df["value_num"]

    # status
    def status(row):
        if row["asset_tag"] is None or str(row["asset_tag"]).strip() == "":
            return "NO_TAG"
        if row["hours_present"] < 24:
            return "INCOMPLETE"
        # tolerância simples por unidade
        tol = 0.01 if row["unit"] == "t" else 1.0
        return "OK" if abs(row["diff"]) <= tol else "DIVERGENT"

    df["status"] = df.apply(status, axis=1)
    return df.sort_values(["report_type","asset_tag","metric_name","column_name"]).reset_index(drop=True)
