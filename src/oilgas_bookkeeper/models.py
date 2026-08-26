from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from enum import Enum
from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, Field, field_validator


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


Money = Annotated[Decimal, Field(max_digits=18, decimal_places=4)]


def parse_date(value: Any) -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if not isinstance(value, str) or not value.strip():
        raise ValueError("a non-empty date is required")
    raw = value.strip()
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%m/%d/%y"):
        try:
            return datetime.strptime(raw, fmt).date()
        except ValueError:
            pass
    raise ValueError(f"unsupported date format: {raw!r}")


def parse_money(value: Any) -> Decimal:
    if isinstance(value, bool):
        raise ValueError("boolean is not a valid amount")
    if isinstance(value, (Decimal, int, float)):
        raw = str(value)
    elif isinstance(value, str) and value.strip():
        raw = value.strip().replace(",", "").replace("$", "")
        if raw.startswith("(") and raw.endswith(")"):
            raw = "-" + raw[1:-1]
    else:
        raise ValueError("a numeric amount is required")
    try:
        amount = Decimal(raw)
    except InvalidOperation as exc:
        raise ValueError(f"invalid amount: {value!r}") from exc
    if not amount.is_finite():
        raise ValueError("amount must be finite")
    return amount


class JIBAccount(str, Enum):
    LEASE_OPERATING_EXPENSE = "Lease Operating Expense"
    LEASE_EQUIPMENT = "Lease Equipment"


class RunAccount(str, Enum):
    LEASE_NET_WI = "Lease Net WI"
    LEASE_GROSS_WI = "Lease Gross WI"
    TAXES = "Taxes"
    DEDUCTIONS = "Deductions"


class JIBMaster(StrictModel):
    CheckNumber: str = Field(min_length=1)
    DatePaid: date
    Vendor: str = Field(min_length=1)
    VendorInfo: str = Field(min_length=1)
    JibDate: date

    _dates = field_validator("DatePaid", "JibDate", mode="before")(parse_date)


class JIBDetail(StrictModel):
    AccountName: JIBAccount
    AmountDue: Money
    Memo: str = Field(min_length=1)
    Class: str = Field(min_length=1)

    _amount = field_validator("AmountDue", mode="before")(parse_money)


class JIBPayload(StrictModel):
    master: JIBMaster
    details: list[JIBDetail] = Field(min_length=1)


class RunMaster(StrictModel):
    CheckNumber: str = Field(min_length=1)
    CheckDate: date
    CheckAmount: Money
    NetAmount: Money
    GrossAmount: Money
    TotalTaxes: Money
    Owner: str = Field(min_length=1)
    OwnerInfo: str = Field(min_length=1)
    StatementDate: date

    _dates = field_validator("CheckDate", "StatementDate", mode="before")(parse_date)
    _amounts = field_validator(
        "CheckAmount", "NetAmount", "GrossAmount", "TotalTaxes", mode="before"
    )(parse_money)


class RunDetail(StrictModel):
    AccountName: RunAccount
    TotalAmount: Money
    Memo: str = Field(min_length=1)
    Class: str = Field(min_length=1)

    _amount = field_validator("TotalAmount", mode="before")(parse_money)


class RunPayload(StrictModel):
    master: RunMaster
    details: list[RunDetail] = Field(min_length=1)


DocumentPayload = JIBPayload | RunPayload

