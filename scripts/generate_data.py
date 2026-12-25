"""Create 5 years (2022-2026) of SAMPLE family data. Run: python scripts/generate_data.py"""
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src import config as C  # noqa: E402
from src.data_manager import write_workbook  # noqa: E402

START, END = date(2022, 1, 1), date(2026, 12, 24)


def build(seed: int = 42):
    rng = np.random.default_rng(seed)
    rows = []

    def add(y, m, day, member, typ, cat, desc, amount, mode="UPI",
            priority="Lifestyle", important=False, transfer=""):
        d = date(y, m, min(day, 28))
        if d <= END:
            rows.append(dict(Date=pd.Timestamp(d), Member=member, Type=typ, Category=cat,
                             Description=desc, Amount=float(round(amount, -1)), PaymentMode=mode,
                             Priority=priority, Important="Yes" if important else "No",
                             TransferWith=transfer))

    def spend(y, m, member, cat, descs, mean, count, priority="Lifestyle", modes=("UPI", "Cash", "Debit Card")):
        for _ in range(count):
            add(y, m, int(rng.integers(1, 29)), member, "Expense", cat, str(rng.choice(descs)),
                max(50, rng.normal(mean, mean * 0.22)), str(rng.choice(modes)), priority)

    for y in range(2022, 2027):
        g = 1.09 ** (y - 2022)      # yearly income growth
        p = 1.06 ** (y - 2022)      # yearly price inflation
        for m in range(1, 13):
            festive = 1.45 if m in (10, 11) else 1.0
            # ---------------- income ----------------
            add(y, m, 1, "Father", "Income", "Salary", "Monthly salary", 110000 * g, "Net Banking", "Essential")
            add(y, m, 5, "Father", "Income", "Rental Income", "Flat rent received", 14000 * p, "Net Banking", "Important")
            if m == 3:
                add(y, m, 25, "Father", "Income", "Bonus", "Annual performance bonus", 130000 * g, "Net Banking", "Important", True)
            if m in (3, 9):
                add(y, m, 28, "Father", "Income", "Interest", "Fixed deposit interest", 9000 * g, "Net Banking")
            add(y, m, 2, "Mother", "Income", "Salary", "School teacher salary", 48000 * g, "Net Banking", "Essential")
            if m not in (5, 6):
                add(y, m, 10, "Mother", "Income", "Tuition Classes", "Evening tuition fees", rng.normal(11000, 1500) * g, "UPI")
            if rng.random() < 0.45:
                add(y, m, int(rng.integers(8, 27)), "Son", "Income", "Freelance", "Web design project", rng.normal(9000, 2500) * g, "UPI")
            if y >= 2025 and m in (5, 6, 7):
                add(y, m, 28, "Son", "Income", "Internship", "Software internship stipend", 18000 * p, "Net Banking", "Important")
            if m == 8:
                add(y, m, 12, "Son", "Income", "Scholarship", "College merit scholarship", 25000, "Net Banking", "Important", True)
                add(y, m, 14, "Daughter", "Income", "Scholarship", "School merit scholarship", 12000, "Net Banking", "Important", True)
            if m in (1, 10):
                add(y, m, 15, "Daughter", "Income", "Gifts", "Festival gifts from relatives", rng.normal(5000, 800), "Cash")
                add(y, m, 16, "Son", "Income", "Gifts", "Festival gifts from relatives", rng.normal(4000, 700), "Cash")
            if rng.random() < 0.12:
                add(y, m, 20, "Daughter", "Income", "Prize Money", "Art competition prize", rng.normal(2500, 600), "UPI")
            # ------- pocket money (moves inside the family) -------
            for kid, base in (("Son", 7000), ("Daughter", 4000)):
                add(y, m, 3, "Father", "Expense", "Pocket Money Given", f"Pocket money to {kid}", base * p, "UPI", "Important", False, kid)
                add(y, m, 3, kid, "Income", "Pocket Money", "Pocket money from Father", base * p, "UPI", "Important", False, "Father")
            # ---------------- expenses ----------------
            add(y, m, 7, "Father", "Expense", "Home Loan EMI", "Home loan EMI", 32000, "Auto Debit", "Essential", True)
            add(y, m, 9, "Father", "Expense", "Utilities", "Electricity bill", rng.normal(2800, 300) * p * (1.5 if m in (4, 5, 6) else 1), "Net Banking", "Essential")
            add(y, m, 11, "Father", "Expense", "Utilities", "Water and gas bill", rng.normal(1500, 150) * p, "UPI", "Essential")
            add(y, m, 12, "Father", "Expense", "Mobile & Internet", "Broadband plan", 1100 * p, "Auto Debit", "Essential")
            if m in (1, 7):
                add(y, m, 15, "Father", "Expense", "Insurance", "Family health and life insurance", 24000 * p, "Net Banking", "Essential", True)
            spend(y, m, "Father", "Transport", ["Petrol refill", "Car service", "Parking and toll"], 1900 * p, 3, "Essential")
            spend(y, m, "Father", "Food & Dining", ["Family dinner outing", "Office lunch"], 1400 * p * festive, 2)
            spend(y, m, "Mother", "Groceries", ["Supermarket grocery", "Vegetables and fruits", "Milk and dairy"], 4200 * p, 4, "Essential")
            spend(y, m, "Mother", "Shopping", ["Clothes shopping", "Home decor", "Kitchen items"], 3200 * p * festive, 2)
            spend(y, m, "Mother", "Healthcare", ["Pharmacy medicines", "Doctor consultation"], 1300 * p, 1, "Essential")
            spend(y, m, "Mother", "Personal Care", ["Salon visit", "Cosmetics"], 1500 * p, 1)
            spend(y, m, "Son", "Food & Dining", ["College canteen", "Pizza with friends", "Cafe coffee"], 650 * p, 3)
            spend(y, m, "Son", "Transport", ["Metro card recharge", "Cab ride"], 700 * p, 2, "Essential")
            spend(y, m, "Son", "Entertainment", ["Movie tickets", "Game purchase", "Music subscription"], 900 * p, 1)
            spend(y, m, "Son", "Fitness", ["Gym membership"], 1200 * p, 1, "Important")
            spend(y, m, "Daughter", "Education", ["Books and stationery", "Art supplies"], 900 * p, 1, "Important")
            spend(y, m, "Daughter", "Food & Dining", ["School snacks", "Ice cream parlour"], 450 * p, 2)
            spend(y, m, "Daughter", "Entertainment", ["Movie with friends", "Craft workshop"], 800 * p, 1)
            if m in (4, 10):
                add(y, m, 6, "Father", "Expense", "Education", "College semester fees (Son)", 48000 * p, "Net Banking", "Essential", True)
                add(y, m, 6, "Mother", "Expense", "Education", "School term fees (Daughter)", 26000 * p, "Net Banking", "Essential", True)
            if m == 5:
                add(y, m, 18, "Father", "Expense", "Travel", "Family summer vacation", rng.normal(62000, 8000) * p, "Credit Card", "Lifestyle", True)
            if m in (10, 11):
                spend(y, m, "Father", "Gifts & Donations", ["Festival gifts", "Temple donation"], 4500 * p, 1, "Important")
            if m == 11:
                spend(y, m, "Mother", "Shopping", ["Diwali shopping"], 14000 * p, 1)
    # a few one-off spikes so anomaly detection has something real to find
    add(2023, 8, 19, "Mother", "Expense", "Healthcare", "Emergency hospital bill", 68000, "Credit Card", "Essential", True)
    add(2024, 2, 11, "Son", "Expense", "Gadgets", "New laptop", 72000, "Credit Card", "Important", True)
    add(2025, 12, 14, "Father", "Expense", "Gadgets", "New smart TV", 58000, "Credit Card")
    add(2026, 9, 21, "Mother", "Expense", "Groceries", "Bulk function grocery order", 31000, "Debit Card", "Important")

    tx = pd.DataFrame(rows).sort_values(["Date", "Member"]).reset_index(drop=True)
    tx.insert(0, "ID", range(1, len(tx) + 1))

    members = pd.DataFrame([
        ["Father", "Father", "Software Manager"], ["Mother", "Mother", "Teacher"],
        ["Son", "Son", "College Student"], ["Daughter", "Daughter", "School Student"]],
        columns=["Member", "DisplayName", "Occupation"])
    budgets = pd.DataFrame(
        [["Groceries", 22000], ["Utilities", 7000], ["Food & Dining", 9000], ["Transport", 10000],
         ["Shopping", 10000], ["Entertainment", 3500], ["Healthcare", 3000], ["Personal Care", 2500],
         ["Home Loan EMI", 32000], ["Education", 16000]], columns=["Category", "MonthlyBudget"])
    goals = pd.DataFrame(
        [["Emergency Fund", 600000, 420000, pd.Timestamp("2027-06-30")],
         ["New Car", 900000, 310000, pd.Timestamp("2028-03-31")],
         ["Daughter's College", 1500000, 540000, pd.Timestamp("2029-06-30")],
         ["Europe Trip", 500000, 90000, pd.Timestamp("2028-05-31")]],
        columns=["Goal", "Target", "Saved", "Deadline"])
    return {"Transactions": tx[C.COLUMNS], "Members": members, "Budgets": budgets, "Goals": goals}


if __name__ == "__main__":
    sheets = build()
    write_workbook(sheets, C.DATA_FILE)
    print(f"Wrote {len(sheets['Transactions'])} transactions to {C.DATA_FILE}")
