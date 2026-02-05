\
from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill, Border, Side
from openpyxl.utils import get_column_letter

from .db import connect_db


def _style_header(cell, bold=True, fill="D9D9D9"):
    cell.font = Font(bold=bold)
    cell.fill = PatternFill("solid", fgColor=fill)
    cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)


def _thin_border():
    s = Side(style="thin", color="808080")
    return Border(left=s, right=s, top=s, bottom=s)


def build_recon_workbook(recon_df: pd.DataFrame, out_path: str) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "RECON"

    cols = [
        "report_type","asset_tag","metric_name","unit","column_name",
        "value_num","sum_hourly","diff","hours_present","status"
    ]
    ws.append(cols)
    for c in range(1, len(cols)+1):
        _style_header(ws.cell(row=1, column=c))
        ws.cell(row=1, column=c).border = _thin_border()

    for _, r in recon_df.iterrows():
        ws.append([r.get(c) for c in cols])

    # format widths
    widths = {
        "A": 18, "B": 12, "C": 28, "D": 6, "E": 10,
        "F": 14, "G": 14, "H": 14, "I": 12, "J": 12
    }
    for col, w in widths.items():
        ws.column_dimensions[col].width = w

    # borders
    for row in ws.iter_rows(min_row=2, max_row=ws.max_row, min_col=1, max_col=len(cols)):
        for cell in row:
            cell.border = _thin_border()

    wb.save(out_path)


def _load_allowlist(config_path: str) -> Dict[str, List[str]]:
    with open(config_path, "r", encoding="utf-8") as f:
        cfg = json.load(f)
    return cfg.get("allowlist", {})


def build_report_like_pdf(db_path: str, production_date: str, out_path: str, config_path: str) -> None:
    """
    Gera um Excel com layout "similar ao PDF" (blocos por asset e tabelas).
    Regras:
    - Mostra apenas assets que EXISTEM no DB para o dia.
    - Pode filtrar por allowlist (config).
    """
    allow = _load_allowlist(config_path)
    topside_allowed = set(allow.get("topside_tags", []))
    subsea_allowed = set(allow.get("subsea_tags", []))

    con = connect_db(db_path)

    df = pd.read_sql_query(
        """
        SELECT report_type, section_type, asset_name, asset_tag,
               section_header, section_group,
               metric_name, unit, column_name,
               value_raw, value_kind, value_num
        FROM mpfm_values
        WHERE production_date = ?
          AND granularity = 'daily'
        ORDER BY report_type, section_type, asset_name, section_group, metric_name, column_name
        """,
        con,
        params=(production_date,),
    )
    con.close()

    wb = Workbook()
    # remove default
    wb.remove(wb.active)

    for rpt in ["Topside MPFM","Subsea MPFM"]:
        sdf = df[df["report_type"] == rpt].copy()
        if sdf.empty:
            continue

        ws = wb.create_sheet(title="Topside" if "Topside" in rpt else "Subsea")
        ws.sheet_view.showGridLines = False

        row = 1
        # title
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=7)
        tcell = ws.cell(row=row, column=1, value=f"{rpt} — Daily ({production_date})")
        tcell.font = Font(bold=True, size=14)
        tcell.alignment = Alignment(horizontal="center")
        row += 2

        # group by asset
        for (section_type, asset_name, asset_tag), g in sdf.groupby(["section_type","asset_name","asset_tag"], dropna=False):
            tag = asset_tag if isinstance(asset_tag, str) else None

            # allowlist filter only for INDIVIDUAL assets (sumários sempre mostram)
            if section_type == "INDIVIDUAL" and tag:
                if "Topside" in rpt and topside_allowed and tag not in topside_allowed:
                    continue
                if "Subsea" in rpt and subsea_allowed and tag not in subsea_allowed:
                    continue

            # asset header
            ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=7)
            h = ws.cell(row=row, column=1, value=f"{asset_name}" + (f" - {tag}" if tag else ""))
            h.font = Font(bold=True)
            h.fill = PatternFill("solid", fgColor="404040")
            h.font = Font(bold=True, color="FFFFFF")
            h.alignment = Alignment(horizontal="center")
            row += 1

            # per section_group: production / flow_averages
            for (section_group, section_header), sg in g.groupby(["section_group","section_header"], dropna=False):
                ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=7)
                sh = ws.cell(row=row, column=1, value=section_header)
                sh.font = Font(bold=True)
                sh.fill = PatternFill("solid", fgColor="D9D9D9")
                sh.alignment = Alignment(horizontal="center")
                row += 1

                # determine columns for this section
                cols = list(sg["column_name"].dropna().unique())
                # keep canonical order if present
                canonical1 = ["Gas","Oil","HC","Water","Total"]
                canonical2 = ["Gas","Oil","Meter","Water"]
                if set(cols).issubset(set(canonical1)):
                    cols = [c for c in canonical1 if c in cols]
                elif set(cols).issubset(set(canonical2)):
                    cols = [c for c in canonical2 if c in cols]

                header_row = ["Metric","Unit"] + cols
                ws.append(header_row)
                for c in range(1, len(header_row)+1):
                    _style_header(ws.cell(row=row, column=c))
                    ws.cell(row=row, column=c).border = _thin_border()
                row += 1

                for (metric_name, unit), mg in sg.groupby(["metric_name","unit"], dropna=False):
                    line = [metric_name, unit]
                    for c in cols:
                        cg = mg[mg["column_name"] == c]
                        if cg.empty:
                            line.append("")
                        else:
                            # prefer raw to preserve '-' and formatting
                            val_raw = cg.iloc[0]["value_raw"]
                            line.append(val_raw)
                    ws.append(line)
                    # borders
                    for c in range(1, len(header_row)+1):
                        ws.cell(row=row, column=c).border = _thin_border()
                    row += 1

                row += 1  # space

        # widths
        widths = [32, 8, 12, 12, 12, 12, 12]
        for idx, w in enumerate(widths, start=1):
            ws.column_dimensions[get_column_letter(idx)].width = w

    wb.save(out_path)
