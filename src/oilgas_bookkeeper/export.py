from __future__ import annotations

import csv
from datetime import date
from decimal import Decimal
from enum import Enum
from pathlib import Path
from typing import Any

from .models import JIBPayload, RunPayload

JIB_COLUMNS = [
    "CheckNumber", "DatePaid", "Vendor", "VendorInfo", "JibDate",
    "AccountName", "AmountDue", "Memo", "Class",
]
RUN_COLUMNS = [
    "CheckNumber", "CheckDate", "CheckAmount", "NetAmount", "GrossAmount",
    "TotalTaxes", "Owner", "OwnerInfo", "StatementDate", "AccountName",
    "TotalAmount", "Memo", "Class",
]


def _cell(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, Enum):
        return str(value.value)
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, Decimal):
        return format(value, "f")
    value = str(value)
    # Prevent spreadsheet formula injection while retaining a macro-free CSV format.
    if value.startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + value
    return value


def write_csv(payload: JIBPayload | RunPayload, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(payload, JIBPayload):
        columns = JIB_COLUMNS
    else:
        columns = RUN_COLUMNS
    master = payload.master.model_dump()
    rows = [master]
    rows.extend(detail.model_dump() for detail in payload.details)
    with output_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, extrasaction="raise")
        writer.writeheader()
        for row in rows:
            writer.writerow({column: _cell(row.get(column)) for column in columns})

