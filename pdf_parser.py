\
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import pdfplumber

from .utils import parse_header_line, normalize_unit, try_parse_number

ASSET_LINE_RE = re.compile(r"^(Riser\s+P\d+|PE[_A-Z0-9\-]+|North\s+-\s+.*|South\s+-\s+.*|West\s+-\s+.*)\b")
ASSET_TAG_RE = re.compile(r"^(?P<name>.+?)\s*-\s*(?P<tag>\d{2}FT\d{4})\s*$")

SECTION_HEADER_SET = {
    "Production Previous Day": "production",
    "Production Total Previous Day": "production",
    "Production Previous Hour": "production",
    "Production Total Previous Hour": "production",
    "Flow Weighted Averages Previous Day": "flow_averages",
    "Flow Weighted Averages Previous Hour": "flow_averages",
}

# linha de métrica: "<metric> [unit] v1 v2 ..."
METRIC_RE = re.compile(r"^(?P<metric>.+?)\s+\[(?P<unit>.+?)\]\s+(?P<rest>.*)$")


@dataclass
class ParsedCell:
    page: int
    section_type: str
    asset_name: str
    asset_tag: Optional[str]
    section_header: str
    section_group: str
    metric_name: str
    unit: str
    column_name: str
    value_num: Optional[float]
    value_raw: str
    value_kind: str


@dataclass
class ParsedPDF:
    header: dict
    report_title: str
    cells: List[ParsedCell]


def classify_section_type(asset_name: str) -> str:
    low = asset_name.lower()
    if "virtual flowlines" in low:
        return "VIRTUAL"
    if "totalizer" in low:
        return "TOTALIZER"
    if low.startswith("north -") or low.startswith("south -") or low.startswith("west -"):
        return "TOTAL"
    return "INDIVIDUAL"


def parse_asset_line(line: str) -> Tuple[str, Optional[str]]:
    # retorna asset_name, asset_tag
    m = ASSET_TAG_RE.match(line.strip())
    if m:
        return m.group("name").strip(), m.group("tag").strip()
    return line.strip(), None


def parse_metric_line(line: str, columns: List[str]) -> Optional[Tuple[str, str, List[str]]]:
    m = METRIC_RE.match(line.strip())
    if not m:
        return None
    metric = m.group("metric").strip()
    unit = normalize_unit(m.group("unit"))
    rest = m.group("rest").strip()
    tokens = rest.split() if rest else []
    # pad tokens para o número de colunas (faltas viram blank)
    if len(tokens) < len(columns):
        tokens = tokens + [""] * (len(columns) - len(tokens))
    return metric, unit, tokens[:len(columns)]


def parse_pdf(path: str) -> ParsedPDF:
    cells: List[ParsedCell] = []
    report_title = ""
    header = None

    with pdfplumber.open(path) as pdf:
        for pidx, page in enumerate(pdf.pages):
            lines = (page.extract_text() or "").splitlines()
            if not lines:
                continue

            # título do relatório (primeira linha)
            if not report_title:
                report_title = lines[0].strip()

            # header linha que contém "Daily/Hourly Report from ..."
            if header is None:
                for ln in lines[:4]:
                    h = parse_header_line(ln)
                    if h:
                        header = h
                        break

            # state machine
            current_asset_name = None
            current_asset_tag = None
            current_section_header = None
            current_section_group = None
            current_columns: List[str] = []

            i = 0
            while i < len(lines):
                line = lines[i].strip()

                if not line:
                    i += 1
                    continue

                # Detect new asset line
                if ASSET_LINE_RE.match(line) and line in SECTION_HEADER_SET.keys() is False and not line.startswith("Gas "):
                    # asset headers often are standalone
                    # but avoid matching section headers
                    if line in SECTION_HEADER_SET:
                        pass
                    else:
                        current_asset_name, current_asset_tag = parse_asset_line(line)
                        current_section_header = None
                        current_section_group = None
                        current_columns = []
                        i += 1
                        continue

                # Section header
                if line in SECTION_HEADER_SET:
                    current_section_header = line
                    current_section_group = SECTION_HEADER_SET[line]
                    # next line should be columns header
                    if i + 1 < len(lines):
                        cols_line = lines[i + 1].strip()
                        # columns are separated by space
                        current_columns = cols_line.split()
                        i += 2
                        continue

                # Metric line (requires section and columns)
                if current_asset_name and current_section_header and current_columns:
                    parsed = parse_metric_line(line, current_columns)
                    if parsed:
                        metric, unit, tokens = parsed
                        section_type = classify_section_type(current_asset_name)
                        for col, tok in zip(current_columns, tokens):
                            tok = tok.strip()
                            if tok == "-":
                                value_kind = "dash_null"
                                value_raw = "-"
                                value_num = None
                            elif tok == "":
                                value_kind = "blank_null"
                                value_raw = ""
                                value_num = None
                            else:
                                value_kind = "number"
                                value_raw = tok
                                value_num = try_parse_number(tok)
                                if value_num is None:
                                    # fallback: treat as raw-only (rare)
                                    value_kind = "blank_null"
                            cells.append(
                                ParsedCell(
                                    page=pidx + 1,
                                    section_type=section_type,
                                    asset_name=current_asset_name,
                                    asset_tag=current_asset_tag,
                                    section_header=current_section_header,
                                    section_group=current_section_group,
                                    metric_name=metric,
                                    unit=unit,
                                    column_name=col,
                                    value_num=value_num,
                                    value_raw=value_raw,
                                    value_kind=value_kind,
                                )
                            )
                        i += 1
                        continue

                i += 1

    if header is None:
        raise ValueError(f"Não foi possível ler header Daily/Hourly em: {path}")

    return ParsedPDF(header=header, report_title=report_title, cells=cells)
