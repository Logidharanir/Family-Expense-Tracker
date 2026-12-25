"""Plotly charts in one consistent neon-dark style."""
import math

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from . import config as C
from .analytics import inr

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def _style(fig, title, height=360, legend=False):
    fig.update_layout(
        title=dict(text=title, font=dict(family="Orbitron, sans-serif", size=15, color="#fff")),
        height=height, margin=dict(l=12, r=12, t=62 if legend else 48, b=12),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Poppins, sans-serif", color="#c9cef5"), showlegend=legend,
        legend=dict(orientation="h", y=1.02, yanchor="bottom", x=1, xanchor="right"),
        hoverlabel=dict(bgcolor="#1b1e4a", font_color="#fff"), bargap=0.28, bargroupgap=0.08)
    fig.update_xaxes(gridcolor="rgba(148,163,255,.12)", zeroline=False, automargin=True)
    fig.update_yaxes(gridcolor="rgba(148,163,255,.12)", zeroline=False, automargin=True)
    return fig


def _rupee_axis(fig, values):
    """Y ticks in Indian units (L = lakh, Cr = crore)."""
    top = max([float(v) for v in values if pd.notna(v)] + [1.0])
    low = min([float(v) for v in values if pd.notna(v)] + [0.0])
    raw = (top - low) / 4
    mag = 10 ** math.floor(math.log10(raw))
    step = next(k * mag for k in (1, 2, 2.5, 5, 10) if k * mag >= raw)
    ticks = [i * step for i in range(math.floor(low / step), math.ceil(top / step) + 1)]
    fig.update_yaxes(tickvals=ticks, ticktext=[inr(t, True) for t in ticks])


def show(fig, key):
    st.plotly_chart(fig, width="stretch", theme=None, key=f"chart_{key}", config={"displayModeBar": False})


def income_vs_expense(m):
    fig = go.Figure()
    for col, color in (("Income", C.INCOME_COLOR), ("Expense", C.EXPENSE_COLOR)):
        fig.add_bar(x=m.index, y=m[col], name=col, marker=dict(color=color, cornerradius=4),
                    hovertemplate=f"%{{x|%b %Y}}<br>{col}: ₹%{{y:,.0f}}<extra></extra>")
    _rupee_axis(fig, [*m["Income"], *m["Expense"]])
    fig.update_xaxes(tickformat="%b %y")
    if len(m) == 1:
        fig.update_xaxes(tickvals=list(m.index))
    return _style(fig, "Monthly income vs expense", legend=True)


def cumulative_savings(m):
    fig = go.Figure(go.Scatter(x=m.index, y=m["Savings"].cumsum(), mode="lines+markers",
                               line=dict(color="#22d3ee", width=2.5), fill="tozeroy",
                               fillcolor="rgba(34,211,238,.14)",
                               hovertemplate="%{x|%b %Y}<br>Saved so far: ₹%{y:,.0f}<extra></extra>"))
    _rupee_axis(fig, m["Savings"].cumsum())
    fig.update_xaxes(tickformat="%b %y")
    return _style(fig, "Cumulative savings")


def ranked(series, title, color, top=12):
    s = series.head(top).iloc[::-1]
    fig = go.Figure(go.Bar(x=s.values, y=s.index, orientation="h", marker=dict(color=color, cornerradius=4),
                           text=[inr(v, True) for v in s.values], textposition="outside", cliponaxis=False,
                           hovertemplate="%{y}: ₹%{x:,.0f}<extra></extra>"))
    fig.update_xaxes(visible=False, range=[0, (s.max() if len(s) else 1) * 1.22])
    return _style(fig, title, height=max(300, 34 * len(s) + 80))


def donut(series, title):
    s = series.sort_values(ascending=False)
    if len(s) > 4:
        s = pd.concat([s.iloc[:3], pd.Series({"Other": s.iloc[3:].sum()})])
    colors = ["#0e9fc4", "#d9468f", "#8b5cf6", "#c98500"][:len(s)]
    if "Other" in s.index:
        colors[-1] = "#64748b"
    fig = go.Figure(go.Pie(labels=s.index, values=s.values, hole=0.62, sort=False,
                           marker=dict(colors=colors, line=dict(color="#10122e", width=2)),
                           textinfo="percent", hovertemplate="%{label}: ₹%{value:,.0f}<extra></extra>"))
    fig.add_annotation(text=inr(s.sum(), True), showarrow=False, font=dict(size=17, color="#fff", family="Orbitron"))
    _style(fig, title, legend=True)
    fig.update_layout(legend=dict(orientation="h", y=-0.04, yanchor="top", x=0.5, xanchor="center", font=dict(size=10)),
                      margin=dict(t=48, b=56))
    return fig


def member_bars(df, names):
    fig = go.Figure()
    for typ, color in (("Income", C.INCOME_COLOR), ("Expense", C.EXPENSE_COLOR)):
        vals = df[df["Type"] == typ].groupby("Member")["Amount"].sum()
        members = [m for m in C.MEMBERS if m in df["Member"].unique()]
        fig.add_bar(x=[names[m] for m in members], y=[vals.get(m, 0) for m in members], name=typ,
                    marker=dict(color=color, cornerradius=4),
                    hovertemplate=f"%{{x}} {typ}: ₹%{{y:,.0f}}<extra></extra>")
    _rupee_axis(fig, df.groupby(["Member", "Type"])["Amount"].sum())
    fig.update_xaxes(tickangle=-30)
    return _style(fig, "Member comparison", legend=True)


def heatmap(df):
    e = df[df["Type"] == "Expense"]
    p = e.pivot_table(index=e["Date"].dt.year, columns=e["Date"].dt.month, values="Amount", aggfunc="sum")
    p = p.reindex(columns=range(1, 13))
    fig = go.Figure(go.Heatmap(z=p.values, x=MONTHS, y=[str(y) for y in p.index], xgap=3, ygap=3,
                               colorscale=[[0, "#1c1b4b"], [0.5, "#6d4bd8"], [1, "#d9c8ff"]],
                               hovertemplate="%{x} %{y}: ₹%{z:,.0f}<extra></extra>",
                               colorbar=dict(tickprefix="₹", tickformat="~s")))
    fig.update_yaxes(autorange="reversed")
    return _style(fig, "Spending heatmap (month x year)", height=320)


def gauge(score):
    fig = go.Figure(go.Indicator(
        mode="gauge+number", value=score, number=dict(suffix="/100", font=dict(family="Orbitron", color="#fff")),
        gauge=dict(axis=dict(range=[0, 100]), bar=dict(color="#22d3ee", thickness=0.3), borderwidth=0,
                   bgcolor="rgba(148,163,255,.12)")))
    return _style(fig, "Family financial health score", height=300)


def forecast_chart(history, table, label):
    fig = go.Figure()
    fig.add_scatter(x=table.index.tolist() + table.index.tolist()[::-1],
                    y=table["High"].tolist() + table["Low"].tolist()[::-1], fill="toself",
                    fillcolor="rgba(139,92,246,.2)", mode="lines", line=dict(width=0), name="Likely range", hoverinfo="skip")
    fig.add_scatter(x=history.index, y=history.values, name="Actual", line=dict(color="#0e9fc4", width=2),
                    hovertemplate="%{x|%b %Y}: ₹%{y:,.0f}<extra></extra>")
    fig.add_scatter(x=table.index, y=table["Forecast"], name="Forecast", mode="lines+markers",
                    line=dict(color="#d9468f", width=2, dash="dash"),
                    hovertemplate="%{x|%b %Y}: ₹%{y:,.0f}<extra></extra>")
    _rupee_axis(fig, [*history.values, *table["High"]])
    return _style(fig, f"{label} forecast", height=400, legend=True)
