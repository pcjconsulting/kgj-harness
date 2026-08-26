from datetime import date
from decimal import Decimal

import pytest
from pydantic import ValidationError

from oilgas_bookkeeper.models import JIBPayload
from oilgas_bookkeeper.reconcile import compare_payloads


def payload(amount="50.10", paid="07/07/2026") -> JIBPayload:
    return JIBPayload.model_validate({
        "master": {
            "CheckNumber": "1001", "DatePaid": paid, "Vendor": "Operator",
            "VendorInfo": "PO Box 1", "JibDate": "2026-07-01",
        },
        "details": [{
            "AccountName": "Lease Operating Expense", "AmountDue": amount,
            "Memo": "July 2026", "Class": "Alpha Lease",
        }],
    })


def test_equivalent_numeric_and_date_text_match():
    left = payload("50.1", "7/7/2026")
    right = payload("50.10", "07/07/2026")
    assert left.master.DatePaid == date(2026, 7, 7)
    assert left.details[0].AmountDue == Decimal("50.1")
    assert compare_payloads(left, right) == []


def test_exact_string_mismatch_is_flagged():
    left = payload()
    right = payload()
    right.details[0].Class = "Alpha Unit"
    differences = compare_payloads(left, right)
    assert [d.path for d in differences] == ["$.details[0].Class"]


@pytest.mark.parametrize("bad", ["unknown", "", None, "NaN"])
def test_invalid_amounts_raise(bad):
    with pytest.raises(ValidationError):
        payload(bad)


def test_extra_fields_raise():
    data = payload().model_dump()
    data["master"]["unexpected"] = "nope"
    with pytest.raises(ValidationError):
        JIBPayload.model_validate(data)

