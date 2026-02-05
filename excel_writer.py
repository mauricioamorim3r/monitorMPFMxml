from __future__ import annotations
from typing import Dict, List
import pandas as pd
from datetime import datetime
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill
from openpyxl.worksheet.table import Table, TableStyleInfo
from openpyxl.utils import get_column_letter

HEADER_FILL = PatternFill("solid", fgColor="1F4E79")
HEADER_FONT = Font(color="FFFFFF", bold=True)

def _autosize(ws, max_width=60):
    for col in ws.columns:
        mx=0
        for c in col:
            if c.value is None: continue
            mx=max(mx, len(str(c.value)))
        ws.column_dimensions[get_column_letter(col[0].column)].width=min(max_width, max(10, mx+2))

def _write_df(ws, df, tname):
    ws.append(list(df.columns))
    for j in range(1, df.shape[1]+1):
        cell=ws.cell(row=1, column=j)
        cell.fill=HEADER_FILL
        cell.font=HEADER_FONT
        cell.alignment=Alignment(horizontal="center", vertical="center", wrap_text=True)
    for row in df.itertuples(index=False):
        ws.append(list(row))
    ws.freeze_panes="A2"
    ref=f"A1:{get_column_letter(df.shape[1])}{df.shape[0]+1}"
    tab=Table(displayName=tname, ref=ref)
    tab.tableStyleInfo=TableStyleInfo(name="TableStyleMedium9", showRowStripes=True)
    ws.add_table(tab)
    _autosize(ws)

def write_excel(payload: Dict[str, List[dict]], out_path: str) -> None:
    wb=Workbook()
    wb.remove(wb.active)
    mapping=[("Reports","report","tblReports"),
             ("Samples","samples","tblSamples"),
             ("Results","results","tblResults"),
             ("Equipment","equipment","tblEquipment"),
             ("Procedures","procedures","tblProcedures"),
             ("Notes","notes","tblNotes")]
    for sheet,key,tname in mapping:
        df=pd.DataFrame(payload.get(key,[]))
        ws=wb.create_sheet(sheet)
        if df.empty:
            ws.append(["(sem dados)"])
            continue
        _write_df(ws, df, tname)
        for row in ws.iter_rows(min_row=2):
            for cell in row:
                if isinstance(cell.value, datetime):
                    cell.number_format="yyyy-mm-dd hh:mm"
    wb.save(out_path)
