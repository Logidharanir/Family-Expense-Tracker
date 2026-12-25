"""Date presets, slicers, KPIs and Indian number formatting."""
from datetime import date

import pandas as pd

PRESETS = ["This Month", "Last Month", "Last 3 Months", "Last 6 Months", "This Year",
           "Last Year", "All Time", "Custom Range"]


def date_range(preset: str, today: date, first: date, custom=None):
    t = pd.Timestamp(today)
    month_start = t.replace(day=1)
    if preset == "This Month":
        s, e = month_start, t
    elif preset == "Last Month":
        e = month_start - pd.Timedelta(days=1)
        s = e.replace(day=1)
    elif preset in ("Last 3 Months", "Last 6 Months"):
        n = 3 if "3" in preset else 6
        s, e = t - pd.DateOffset(months=n) + pd.Timedelta(days=1), t
    elif preset == "This Year":
        s, e = t.replace(month=1, day=1), t
    elif preset == "Last Year":
        s, e = pd.Timestamp(t.year - 1, 1, 1), pd.Timestamp(t.year - 1, 12, 31)
    elif preset == "Custom Range" and custom:
        s, e = pd.Timestamp(custom[0]), pd.Timestamp(custom[-1])
    else:
        s, e = pd.Timestamp(first), t
    return s.normalize(), e.normalize()


def between(df, start, end):
    return df[(df["Date"] >= start) & (df["Date"] < end + pd.Timedelta(days=1))]


def apply_slicers(df, members, categories=(), sources=(), modes=(), priorities=(),
                  important_only=False, search="", amount=None):
    """Filter everything except dates. An empty selection means 'all'."""
    out = df[df["Member"].isin(members)] if members else df
    if categories:
        out = out[(out["Type"] != "Expense") | out["Category"].isin(categories)]
    if sources:
        out = out[(out["Type"] != "Income") | out["Category"].isin(sources)]
    if modes:
        out = out[out["PaymentMode"].isin(modes)]
    if priorities:
        out = out[out["Priority"].isin(priorities)]
    if important_only:
        out = out[out["Important"].str.lower() == "yes"]
    if search:
        hit = (out["Description"].str.contains(search, case=False, regex=False)
               | out["Category"].str.contains(search, case=False, regex=False))
        out = out[hit]
    if amount:
        out = out[out["Amount"].between(*amount)]
    return out


def external(df, members):
    """Drop transfers whose both sides are in view, so family totals are not double counted."""
    members = members or list(df["Member"].unique())
    inside = df["TransferWith"].isin(members) & df["Member"].isin(members)
    return df[~inside]


def totals(df):
    inc = float(df.loc[df["Type"] == "Income", "Amount"].sum())
    exp = float(df.loc[df["Type"] == "Expense", "Amount"].sum())
    return {"income": inc, "expense": exp, "savings": inc - exp,
            "rate": (inc - exp) / inc * 100 if inc else 0.0, "count": len(df)}


def monthly(df):
    """Month x (Income, Expense, Savings) table, with empty months filled as 0."""
    if df.empty:
        return pd.DataFrame(columns=["Income", "Expense", "Savings"])
    p = df.pivot_table(index=df["Date"].dt.to_period("M"), columns="Type", values="Amount",
                       aggfunc="sum", fill_value=0)
    p = p.reindex(pd.period_range(p.index.min(), p.index.max(), freq="M"), fill_value=0)
    for col in ("Income", "Expense"):
        if col not in p:
            p[col] = 0.0
    p = p[["Income", "Expense"]]
    p["Savings"] = p["Income"] - p["Expense"]
    p.index = p.index.to_timestamp()
    p.columns.name = None
    return p


def by_category(df, typ):
    return df[df["Type"] == typ].groupby("Category")["Amount"].sum().sort_values(ascending=False)


def inr(x, short=False):
    sign, x = ("-" if x < 0 else ""), abs(float(x))
    if short:
        if x >= 1e7:
            return f"{sign}₹{x / 1e7:.2f} Cr"
        if x >= 1e5:
            return f"{sign}₹{x / 1e5:.2f} L"
    s = str(int(round(x)))
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        s = ",".join([head, *parts, tail])
    return f"{sign}₹{s}"


def budget_status(df_expense, budgets, start, end):
    months = max(1, round(((end - start).days + 1) / 30.44))
    spent = df_expense.groupby("Category")["Amount"].sum()
    out = budgets.dropna().copy()
    out["Budget"] = out["MonthlyBudget"] * months
    out["Spent"] = out["Category"].map(spent).fillna(0)
    out["Used %"] = (out["Spent"] / out["Budget"].where(out["Budget"] > 0) * 100).fillna(0)
    return out.sort_values("Used %", ascending=False)
