"""Machine learning: forecasting, anomaly detection, auto-categorising, clustering, insights."""
import re

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.ensemble import IsolationForest
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.pipeline import make_pipeline

from . import analytics as A
from . import config as C


def _features(idx, t0):
    t = np.array([(d.year - t0.year) * 12 + d.month - t0.month for d in idx])
    season = np.eye(12)[[d.month - 1 for d in idx]]
    return np.column_stack([t / 12.0, season])


def _ridge(train, future):
    model = Ridge(alpha=0.6).fit(_features(train.index, train.index[0]), train.values)
    return np.clip(model.predict(_features(future, train.index[0])), 0, None)


def _average(train, future):
    return np.repeat(train.tail(6).mean(), len(future))


def forecast(series: pd.Series, horizon: int = 6):
    """Forecast monthly values. Two models compete on the last 6 months; the better one wins."""
    series = series.astype(float)
    if len(series) < 18:
        return None
    train, test = series.iloc[:-6], series.iloc[-6:]
    models = {"Seasonal Ridge regression": _ridge, "6-month moving average": _average}
    errors = {n: np.abs(f(train, test.index) - test.values) for n, f in models.items()}
    best = min(errors, key=lambda n: errors[n].mean())
    future = pd.date_range(series.index[-1] + pd.offsets.MonthBegin(1), periods=horizon, freq="MS")
    pred = models[best](series, future)
    spread = float(np.quantile(errors[best], 0.8))
    table = pd.DataFrame({"Forecast": pred, "Low": np.clip(pred - spread, 0, None),
                          "High": pred + spread}, index=future)
    mape = float(np.mean(errors[best] / np.maximum(test.values, 1)) * 100)
    return {"table": table, "model": best, "mape": mape}


def anomalies(df: pd.DataFrame) -> pd.DataFrame:
    """Unusual expenses: IsolationForest on how far each amount is from its category's normal."""
    exp = df[df["Type"] == "Expense"].copy()
    if len(exp) < 30:
        return exp.head(0).assign(Typical=[], Times=[])
    exp["Typical"] = exp.groupby(["Member", "Category"])["Amount"].transform("median")
    exp["Times"] = exp["Amount"] / exp["Typical"].clip(lower=1)
    x = np.column_stack([np.log(exp["Times"].clip(lower=0.01)), np.log(exp["Amount"])])
    flags = IsolationForest(contamination=0.03, random_state=7).fit_predict(x)
    out = exp[(flags == -1) & (exp["Times"] >= 1.8) & (exp["Amount"] >= 2000)]
    return out.sort_values("Times", ascending=False)


def train_categoriser(df: pd.DataFrame, typ: str):
    """Learns 'description -> category' from your own history."""
    data = df[(df["Type"] == typ) & (df["Description"].str.len() > 2)]
    if data["Category"].nunique() < 2:
        return None
    model = make_pipeline(TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5)),
                          LogisticRegression(C=20, max_iter=2000))
    return model.fit(data["Description"], data["Category"])


def suggest_category(model, text):
    if model is None or len(text.strip()) < 3:
        return None
    probs = model.predict_proba([text])[0]
    i = int(probs.argmax())
    return model.classes_[i], float(probs[i])


def cluster_months(m: pd.DataFrame) -> pd.DataFrame:
    """KMeans groups months into low / normal / heavy spending."""
    if len(m) < 6:
        return m.head(0).assign(Cluster=[])
    km = KMeans(n_clusters=3, n_init=10, random_state=3).fit(m[["Expense"]])
    order = np.argsort(km.cluster_centers_.ravel())
    names = {int(order[0]): "Low spend", int(order[1]): "Normal", int(order[2]): "Heavy spend"}
    return m.assign(Cluster=[names[int(i)] for i in km.labels_])


def health_score(df, budgets, start, end):
    """0-100: savings rate (50), budget discipline (30), steady spending (20)."""
    t = A.totals(df)
    if not t["count"] or not t["income"]:
        return None
    save = min(max(t["rate"], 0) / 30, 1) * 50
    b = A.budget_status(df[df["Type"] == "Expense"], budgets, start, end)
    discipline = (b["Used %"] <= 105).mean() * 30 if len(b) else 15
    exp = A.monthly(df)["Expense"]
    cv = exp.std() / exp.mean() if len(exp) > 2 and exp.mean() else 0.3
    steady = max(0, 1 - cv) * 20
    return int(round(save + discipline + steady))


def insights(df, previous, budgets, start, end):
    """Plain-language findings computed from the numbers (rule based)."""
    t, p = A.totals(df), A.totals(previous)
    out = []
    if not t["count"]:
        return ["No transactions match these filters."]
    if t["income"]:
        if t["rate"] >= 20:
            out.append(f"💚 You saved {t['rate']:.0f}% of income, above the common 20% guideline.")
        elif t["rate"] >= 0:
            out.append(f"🟡 Savings rate is {t['rate']:.0f}%, below the common 20% guideline.")
        else:
            out.append(f"🔴 Spending is higher than income by {A.inr(-t['savings'])}.")
    cats = A.by_category(df, "Expense")
    if len(cats):
        out.append(f"🏆 Biggest expense: {cats.index[0]} at {A.inr(cats.iloc[0])} "
                   f"({cats.iloc[0] / cats.sum() * 100:.0f}% of spending).")
    if p["expense"]:
        change = (t["expense"] / p["expense"] - 1) * 100
        out.append(f"📊 Expenses are {'up' if change >= 0 else 'down'} {abs(change):.0f}% "
                   "against the previous period of the same length.")
        diff = cats.subtract(A.by_category(previous, "Expense"), fill_value=0).sort_values(ascending=False)
        if len(diff) and diff.iloc[0] > 0:
            out.append(f"📈 Largest increase: {diff.index[0]} (+{A.inr(diff.iloc[0])}).")
    b = A.budget_status(df[df["Type"] == "Expense"], budgets, start, end)
    over = b[b["Used %"] > 105]
    if len(over):
        out.append("⚠️ Over budget: " + ", ".join(over["Category"].head(4)) + ".")
    life = df[(df["Type"] == "Expense") & (df["Priority"] == "Lifestyle")]["Amount"].sum()
    if t["expense"] and life:
        out.append(f"✂️ Cutting lifestyle spending by 10% would save {A.inr(life * 0.1)}.")
    return out


def ask(question: str, df: pd.DataFrame, today, names: dict):
    """Answer simple questions like 'how much did son spend on food last month'."""
    q = question.lower()
    members = [m for m in C.MEMBERS
               if re.search(rf"\b{m.lower()}\b", q) or re.search(rf"\b{re.escape(names[m].lower())}\b", q)]
    typ = "Income" if re.search(r"\b(earn|earned|income|receive|received|got|salary|gain)", q) else "Expense"
    pool = C.INCOME_SOURCES if typ == "Income" else C.EXPENSE_CATEGORIES
    cats = [c for c in pool if c.lower() in q or c.split()[0].lower().rstrip("s") in q.split()]
    preset = next((p for p in A.PRESETS if p.lower() in q), "All Time")
    start, end = A.date_range(preset, today, df["Date"].min().date())
    year = re.search(r"\b(20\d{2})\b", q)
    if year:
        y = int(year.group(1))
        start, end, preset = pd.Timestamp(y, 1, 1), pd.Timestamp(y, 12, 31), str(y)
    view = A.between(df[df["Type"] == typ], start, end)
    if members:
        view = view[view["Member"].isin(members)]
    view = A.external(view, members or C.MEMBERS)
    if cats:
        view = view[view["Category"].isin(cats)]
    who = " & ".join(names[m] for m in members) or "The family"
    what = ", ".join(cats) or ("all sources" if typ == "Income" else "all categories")
    verb = "received" if typ == "Income" else "spent"
    return (f"{who} {verb} {A.inr(view['Amount'].sum())} ({what}, {preset}) "
            f"across {len(view)} transactions."), view
