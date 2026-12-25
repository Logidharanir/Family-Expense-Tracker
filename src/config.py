"""Shared constants: paths, members, categories and colours."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT / "data" / "family_finance.xlsx"
PHOTO_DIR = ROOT / "assets" / "photos"

MEMBERS = ["Father", "Mother", "Son", "Daughter"]
EMOJI = {"Father": "👨", "Mother": "👩", "Son": "👦", "Daughter": "👧"}

# Checked for colour-blind separation on the dark surface.
MEMBER_COLORS = {"Father": "#0e9fc4", "Mother": "#d9468f", "Son": "#8b5cf6", "Daughter": "#c98500"}
INCOME_COLOR, EXPENSE_COLOR = "#0e9fc4", "#d9468f"

INCOME_SOURCES = ["Salary", "Bonus", "Business", "Freelance", "Rental Income", "Interest",
                  "Tuition Classes", "Internship", "Scholarship", "Pocket Money", "Gifts",
                  "Prize Money", "Other Income"]
EXPENSE_CATEGORIES = ["Home Loan EMI", "Groceries", "Utilities", "Education", "Healthcare",
                      "Insurance", "Transport", "Food & Dining", "Shopping", "Entertainment",
                      "Travel", "Mobile & Internet", "Fitness", "Personal Care", "Gadgets",
                      "Gifts & Donations", "Pocket Money Given", "Other Expense"]
PAYMENT_MODES = ["UPI", "Debit Card", "Credit Card", "Net Banking", "Cash", "Auto Debit"]
PRIORITIES = ["Essential", "Important", "Lifestyle"]

COLUMNS = ["ID", "Date", "Member", "Type", "Category", "Description", "Amount",
           "PaymentMode", "Priority", "Important", "TransferWith"]
