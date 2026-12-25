"""Excel is the database: read, validate and safely write the workbook."""
import os
import tempfile
import threading
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from . import config as C

LOCK = threading.RLock()
MONEY_COLS = {"Amount", "MonthlyBudget", "Target", "Saved"}


def _style_sheet(ws, df):
    for i, col in enumerate(df.columns, 1):
        head = ws.cell(row=1, column=i)
        head.font = Font(bold=True, color="FFFFFF")
        head.fill = PatternFill("solid", fgColor="312E81")
        head.alignment = Alignment(horizontal="center")
        letter = get_column_letter(i)
        ws.column_dimensions[letter].width = 32 if col == "Description" else 17
        fmt = "#,##0" if col in MONEY_COLS else "dd-mmm-yyyy" if col in ("Date", "Deadline") else None
        if fmt:
            for cell in ws[letter][1:]:
                cell.number_format = fmt
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions


def append_frame(ws, df):
    ws.append(list(df.columns))
    for row in df.itertuples(index=False):
        ws.append([None if pd.isna(v) else v.to_pydatetime() if isinstance(v, pd.Timestamp) else v for v in row])
    # user text must never run as an Excel formula
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            if isinstance(cell.value, str) and cell.value.startswith("="):
                cell.data_type = "s"
    _style_sheet(ws, df)


def _add_summary(wb, years):
    """A live Excel sheet: yearly totals calculated with SUMIFS formulas."""
    ws = wb.create_sheet("Summary", 0)
    ws.append(["Year", "Income", "Expense", "Savings", "Savings %"])
    for r, y in enumerate(years, 2):
        rng = f'Transactions!$B:$B,">="&DATE(A{r},1,1),Transactions!$B:$B,"<="&DATE(A{r},12,31)'
        # pocket money moves inside the family, so only rows with a blank TransferWith count
        base = f'SUMIFS(Transactions!$G:$G,Transactions!$K:$K,"",{rng},Transactions!$D:$D,'
        ws.append([y, f'={base}"Income")', f'={base}"Expense")', f"=B{r}-C{r}", f"=IFERROR(D{r}/B{r},0)"])
        for c in "BCD":
            ws[f"{c}{r}"].number_format = "#,##0"
        ws[f"E{r}"].number_format = "0.0%"
    for i in range(1, 6):
        cell = ws.cell(row=1, column=i)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="9D174D")
        ws.column_dimensions[get_column_letter(i)].width = 18


def write_workbook(sheets: dict, path: Path = C.DATA_FILE):
    wb = Workbook()
    wb.remove(wb.active)
    for name, df in sheets.items():
        append_frame(wb.create_sheet(name), df)
    years = sorted(pd.to_datetime(sheets["Transactions"]["Date"]).dt.year.unique().tolist())
    _add_summary(wb, years)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(suffix=".xlsx", dir=path.parent)
    os.close(fd)
    try:
        wb.save(tmp)
        os.replace(tmp, path)          # atomic: a crash can't leave a half-written file
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def read_workbook(path: Path = C.DATA_FILE) -> dict:
    sheets = pd.read_excel(path, sheet_name=["Transactions", "Members", "Budgets", "Goals"],
                           engine="openpyxl")
    tx = sheets["Transactions"]
    missing = [c for c in C.COLUMNS if c not in tx.columns]
    if missing:
        raise ValueError(f"Transactions sheet is missing columns: {missing}")
    tx["Date"] = pd.to_datetime(tx["Date"], errors="coerce")
    tx["Amount"] = pd.to_numeric(tx["Amount"], errors="coerce")
    tx = tx.dropna(subset=["Date", "Amount", "Member", "Type", "Category"]).copy()
    for col in ("Description", "TransferWith", "PaymentMode", "Priority", "Important"):
        tx[col] = tx[col].fillna("").astype(str)
    sheets["Transactions"] = tx[C.COLUMNS]
    return sheets


def clean_new_rows(rows: pd.DataFrame) -> pd.DataFrame:
    """Validate rows from the form or a CSV upload. Raises ValueError with a clear message."""
    df = rows.copy()
    need = ["Date", "Member", "Type", "Category", "Amount"]
    missing = [c for c in need if c not in df.columns]
    if missing:
        raise ValueError(f"Missing columns: {', '.join(missing)}")
    defaults = {"Description": "", "PaymentMode": "UPI", "Priority": "Lifestyle",
                "Important": "No", "TransferWith": ""}
    for col, val in defaults.items():
        df[col] = df[col].fillna(val).astype(str) if col in df.columns else val
    df["Date"] = pd.to_datetime(df["Date"], errors="coerce", format="mixed", dayfirst=False)
    df["Amount"] = pd.to_numeric(df["Amount"], errors="coerce")
    problems = []
    if df["Date"].isna().any():
        problems.append("some dates are invalid (use YYYY-MM-DD)")
    if not (df["Amount"] > 0).all():
        problems.append("every amount must be a number above 0")
    if not df["Member"].isin(C.MEMBERS).all():
        problems.append(f"Member must be one of {C.MEMBERS}")
    if not df["Type"].isin(["Income", "Expense"]).all():
        problems.append("Type must be Income or Expense")
    if df["Category"].isna().any():
        problems.append("Category cannot be empty")
    if problems:
        raise ValueError("; ".join(problems))
    return df


def add_transactions(rows: pd.DataFrame, path: Path = C.DATA_FILE) -> int:
    new = clean_new_rows(rows)
    with LOCK:
        sheets = read_workbook(path)
        tx = sheets["Transactions"]
        start = int(tx["ID"].max()) + 1 if len(tx) else 1
        new["ID"] = range(start, start + len(new))
        sheets["Transactions"] = pd.concat([tx, new[C.COLUMNS]], ignore_index=True)
        write_workbook(sheets, path)
    return len(new)


def delete_transaction(tx_id: int, path: Path = C.DATA_FILE):
    with LOCK:
        sheets = read_workbook(path)
        sheets["Transactions"] = sheets["Transactions"].query("ID != @tx_id")
        write_workbook(sheets, path)


def save_sheet(name: str, df: pd.DataFrame, path: Path = C.DATA_FILE):
    with LOCK:
        sheets = read_workbook(path)
        sheets[name] = df.reset_index(drop=True)
        write_workbook(sheets, path)
