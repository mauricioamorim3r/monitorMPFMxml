\
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from datetime import datetime, date
from typing import Optional, Tuple


HEADER_RE = re.compile(
    r"(?P<ts>\d{4}\.\d{2}\.\d{2}\s+\d{2}:\d{2})\s+(?P<kind>Daily|Hourly)\s+Report\s+from\s+"
    r"(?P<start>\d{4}\.\d{2}\.\d{2}\s+\d{2}:\d{2})\s+to\s+(?P<end>\d{4}\.\d{2}\.\d{2}\s+\d{2}:\d{2})"
)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def parse_header_line(line: str) -> Optional[dict]:
    m = HEADER_RE.search(line)
    if not m:
        return None
    ts = datetime.strptime(m.group("ts"), "%Y.%m.%d %H:%M")
    start = datetime.strptime(m.group("start"), "%Y.%m.%d %H:%M")
    end = datetime.strptime(m.group("end"), "%Y.%m.%d %H:%M")
    gran = "daily" if m.group("kind").lower() == "daily" else "hourly"
    production_date = start.date().isoformat()
    hour_index = start.hour if gran == "hourly" else None
    return {
        "report_datetime": ts.isoformat(sep=" "),
        "period_start": start.isoformat(sep=" "),
        "period_end": end.isoformat(sep=" "),
        "production_date": production_date,
        "granularity": gran,
        "hour_index": hour_index,
    }


def parse_prefix_from_filename(filename: str) -> Optional[str]:
    m = re.match(r"^(?P<prefix>B\d{2})_MPFM_", filename)
    return m.group("prefix") if m else None


def normalize_unit(unit: str) -> str:
    # mantém como aparece, mas remove espaços
    return unit.strip()


def try_parse_number(token: str) -> Optional[float]:
    token = token.strip()
    if token == "" or token == "-":
        return None
    # tokens Sm³ podem ser inteiros sem separador
    try:
        return float(token)
    except ValueError:
        return None
