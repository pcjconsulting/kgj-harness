import csv

from oilgas_bookkeeper.export import JIB_COLUMNS, write_csv
from test_models_and_reconciliation import payload


def test_jib_csv_has_summary_then_detail(tmp_path):
    destination = tmp_path / "result.csv"
    write_csv(payload(), destination)
    with destination.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert list(rows[0]) == JIB_COLUMNS
    assert len(rows) == 2
    assert rows[0]["CheckNumber"] == "1001"
    assert rows[0]["AccountName"] == ""
    assert rows[1]["CheckNumber"] == ""
    assert rows[1]["Class"] == "Alpha Lease"

