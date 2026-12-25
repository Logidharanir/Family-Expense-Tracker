"""Run: python tests/test_app.py"""
import shutil
import sys
import tempfile
from datetime import date
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from streamlit.testing.v1 import AppTest  # noqa: E402

from src import analytics as A, config as C, data_manager as DM, ml, report  # noqa: E402


def check_data():
    sheets = DM.read_workbook()
    tx = sheets["Transactions"]
    assert set(tx.Date.dt.year) >= {2022, 2023, 2024, 2025, 2026}
    assert set(tx.Member) == set(C.MEMBERS)
    fam = A.external(tx, C.MEMBERS)
    assert "Pocket Money" not in set(fam.Category) and A.totals(fam)["savings"] > 0
    assert "Pocket Money" in set(A.external(tx, ["Son"]).query("Member == 'Son'").Category)
    s, e = A.date_range("Last Month", date(2026, 1, 15), date(2022, 1, 1))
    assert (s, e) == (pd.Timestamp("2025-12-01"), pd.Timestamp("2025-12-31"))
    assert A.inr(12345678) == "₹1,23,45,678"
    assert ml.forecast(A.monthly(fam)["Expense"]) is not None
    assert len(ml.anomalies(fam)) > 0
    assert ml.suggest_category(ml.train_categoriser(tx, "Expense"), "petrol refill")[0] == "Transport"
    assert len(report.build(tx.head(50), tx.head(50), "t")) > 5000
    # write round-trip on a copy, so real data is never touched
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp) / "t.xlsx"
        shutil.copy(C.DATA_FILE, copy)
        row = pd.DataFrame([dict(Date="2026-12-20", Member="Son", Type="Expense", Category="Transport",
                                 Amount=99, Description="=1+1")])
        DM.add_transactions(row, copy)
        after = DM.read_workbook(copy)["Transactions"]
        assert len(after) == len(tx) + 1 and after.iloc[-1].Description == "=1+1"
        DM.delete_transaction(int(after.iloc[-1].ID), copy)
        assert len(DM.read_workbook(copy)["Transactions"]) == len(tx)
    try:
        DM.clean_new_rows(row.assign(Amount=-5))
        raise AssertionError("negative amount accepted")
    except ValueError:
        pass


def check_pages():
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=90).run()
    pages = at.radio(key="page").options
    for page in pages:
        at.radio(key="page").set_value(page).run()
        assert not at.exception, (page, at.exception)
    at.radio(key="page").set_value(pages[0]).run()
    for preset in A.PRESETS:
        at.selectbox(key="preset").set_value(preset).run()
        assert not at.exception, (preset, at.exception)
    at.selectbox(key="preset").set_value("All Time").run()
    at.toggle(key="imp").set_value(True).run()
    at.text_input(key="search").set_value("zzzz-no-match").run()
    assert not at.exception, at.exception
    at.text_input(key="search").set_value("").run()
    at.radio(key="page").set_value(pages[1]).run()
    for member in C.MEMBERS:
        at.radio(key="who").set_value(member).run()
        assert not at.exception, (member, at.exception)
    at.radio(key="page").set_value(pages[5]).run()
    at.text_input(key="q").set_value("how much did son spend on food last year").run()
    assert not at.exception, at.exception


if __name__ == "__main__":
    check_data()
    print("data + ML checks passed")
    check_pages()
    print("all pages and filters passed")
