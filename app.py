"""NeonNest - Family Expense Tracker. Run: streamlit run app.py"""
import hmac
import io
from datetime import datetime, timedelta, timezone

import pandas as pd
import streamlit as st

from src import analytics as A
from src import charts, config as C, data_manager as DM, github_sync, ml, photos, report, ui
from src.analytics import inr

st.set_page_config(page_title="Family Expenses Tracker", page_icon="💎", layout="wide")


def password_gate():
    password = github_sync.secret("APP_PASSWORD")
    if not password or st.session_state.get("authed"):
        return
    ui.inject()
    ui.hero("NeonNest", "This family dashboard is private.")
    typed = st.text_input("Password", type="password")
    if typed:
        if hmac.compare_digest(typed.encode(), str(password).encode()):
            st.session_state.authed = True
            st.rerun()
        st.error("Wrong password.")
    st.stop()


@st.cache_data(show_spinner="Loading Excel…")
def load(mtime):
    return DM.read_workbook()


def flash(message, kind="success"):
    st.session_state.setdefault("flash", []).append((kind, message))


def persist(path=C.DATA_FILE):
    ok, msg = github_sync.push(path)
    if msg:
        flash(msg, "success" if ok else "warning")


password_gate()
ui.inject(bubbles=st.sidebar.toggle("🫧 Floating bubbles", True))
for kind, message in st.session_state.pop("flash", []):
    getattr(st, kind)(message)

if not C.DATA_FILE.exists():
    st.error("data/family_finance.xlsx is missing. Run: python scripts/generate_data.py")
    st.stop()
sheets = load(C.DATA_FILE.stat().st_mtime_ns)
tx, budgets, goals = sheets["Transactions"], sheets["Budgets"], sheets["Goals"]
info = sheets["Members"].set_index("Member")
NAMES = {m: str(info["DisplayName"].get(m, m)) for m in C.MEMBERS}
JOBS = {m: str(info["Occupation"].get(m, "")) for m in C.MEMBERS}
TODAY = datetime.now(timezone(timedelta(hours=5, minutes=30))).date()   # IST
FIRST = tx["Date"].min().date() if len(tx) else TODAY

# ---------------------------------------------------------------- sidebar
PAGES = ["🚀 Dashboard", "👨‍👩‍👧‍👦 Family Profiles", "➕ Add Transaction", "📋 Transactions",
         "🎯 Budgets & Goals", "🤖 AI Lab", "📥 Reports", "⚙️ Settings"]
page = st.sidebar.radio("Menu", PAGES, key="page")
st.sidebar.markdown("### 🎛️ Slicers")
preset = st.sidebar.selectbox("📅 Date filter", A.PRESETS, index=A.PRESETS.index("This Year"), key="preset")
custom = None
if preset == "Custom Range":
    custom = st.sidebar.date_input("From / To", (TODAY.replace(month=1, day=1), TODAY),
                                   min_value=FIRST, max_value=max(TODAY, tx["Date"].max().date()))
    if len(custom) < 2:
        st.sidebar.info("Pick the end date too.")
start, end = A.date_range(preset, TODAY, FIRST, custom)
st.sidebar.caption(f"{start:%d %b %Y} → {end:%d %b %Y}")
members = st.sidebar.multiselect("👪 Members", C.MEMBERS, format_func=NAMES.get, placeholder="All members", key="members")
with st.sidebar.expander("More filters", expanded=False):
    f_src = st.multiselect("Income source", sorted(tx.loc[tx.Type == "Income", "Category"].unique()), key="src")
    f_cat = st.multiselect("Expense category", sorted(tx.loc[tx.Type == "Expense", "Category"].unique()), key="cat")
    f_mode = st.multiselect("Payment mode", sorted(tx["PaymentMode"].unique()), key="mode")
    f_pri = st.multiselect("Priority", C.PRIORITIES, key="pri")
    f_imp = st.toggle("⭐ Important only", key="imp")
    f_search = st.text_input("🔎 Search", key="search")
    top_amount = int(tx["Amount"].max()) if len(tx) else 1
    f_amt = st.slider("Amount range (₹)", 0, max(top_amount, 1), (0, max(top_amount, 1)), key=f"amt_{top_amount}")   # key resets the range when data grows
    if f_amt == (0, max(top_amount, 1)):
        f_amt = None
slicers = dict(categories=f_cat, sources=f_src, modes=f_mode, priorities=f_pri,
               important_only=f_imp, search=f_search, amount=f_amt)

selected = members or C.MEMBERS
pool = A.apply_slicers(tx, selected, **slicers)          # all dates
view = A.between(pool, start, end)                       # chosen dates
fam = A.external(view, selected)                         # without internal transfers
prev_end = start - pd.Timedelta(days=1)
prev_start = start - (end - start) - pd.Timedelta(days=1)
previous = A.external(A.between(pool, prev_start, prev_end), selected)


def delta(now, before, higher_is_good=True):
    if not before or preset == "All Time":
        return "no earlier period to compare", ""
    change = (now - before) / abs(before) * 100
    good = (change >= 0) == higher_is_good
    return f"{'▲' if change >= 0 else '▼'} {abs(change):.1f}% vs previous period", "good" if good else "bad"


def kpi_row(current, before, extra=True):
    t, p = A.totals(current), A.totals(before)
    cards = [
        ("Total income", inr(t["income"], True), *delta(t["income"], p["income"]), C.INCOME_COLOR),
        ("Total expense", inr(t["expense"], True), *delta(t["expense"], p["expense"], False), C.EXPENSE_COLOR),
        ("Net savings", inr(t["savings"], True), *delta(t["savings"], p["savings"]), "#8b5cf6"),
        ("Savings rate", f"{t['rate']:.1f}%" if t["income"] else "–", "of income kept", "", "#c98500")]
    if extra:
        exp = current[current["Type"] == "Expense"]
        cats = A.by_category(current, "Expense")
        days = max(1, (min(end, pd.Timestamp(TODAY)) - start).days + 1)
        cards += [
            ("Transactions", f"{t['count']:,}", "after filters", "", "#22d3ee"),
            ("Avg spend / day", inr(t["expense"] / days), f"over {days} days", "", "#f472b6"),
            ("Top category", cats.index[0] if len(cats) else "–", inr(cats.iloc[0]) if len(cats) else "", "", "#a78bfa"),
            ("Biggest expense", inr(exp["Amount"].max(), True) if len(exp) else "–",
             exp.loc[exp["Amount"].idxmax(), "Description"] if len(exp) else "", "", "#fbbf24")]
    # cards are (label, value, note, css_class, colour); ui.kpis wants colour before css_class
    ui.kpis([(c[0], c[1], c[2], c[4], c[3]) for c in cards])


def table(df, key):
    shown = df.sort_values(["Date", "ID"], ascending=False).copy()
    shown["Member"] = shown["Member"].map(NAMES).fillna(shown["Member"])
    st.dataframe(shown, hide_index=True, width="stretch", key=key, column_config={
        "Date": st.column_config.DateColumn(format="DD MMM YYYY"),
        "Amount": st.column_config.NumberColumn("Amount (₹)", format="localized"),
        "Type": st.column_config.TextColumn("Transaction type"),
        "Category": st.column_config.TextColumn("Category / Source")})


def person_cards(rows, who):
    cards = []
    for m in who:
        t = A.totals(rows[rows["Member"] == m])     # own view: pocket money counts
        cards.append((m, NAMES[m], JOBS[m], {"Income": inr(t["income"], True), "Spent": inr(t["expense"], True),
                                             "Saved": inr(t["savings"], True)}))
    ui.family(cards)


# ---------------------------------------------------------------- pages
if page == PAGES[0]:
    ui.hero("Family Expenses Tracker", f"{preset} · {start:%d %b %Y} to {end:%d %b %Y}")
    person_cards(view, selected)
    kpi_row(fam, previous)
    if fam.empty:
        st.info("No transactions match these filters. Try a wider date range.")
    else:
        m = A.monthly(fam)
        a, b = st.columns([3, 2])
        with a:
            charts.show(charts.income_vs_expense(m), "ie")
        with b:
            score = ml.health_score(fam, budgets, start, end)
            if score is None:
                st.info("The health score needs income in the selected data.")
            else:
                charts.show(charts.gauge(score), "gauge")
                st.caption("Savings rate 50 pts · staying in budget 30 pts · steady spending 20 pts")
        a, b = st.columns(2)
        with a:
            charts.show(charts.ranked(A.by_category(fam, "Expense"), "Where the money goes", C.EXPENSE_COLOR), "cat")
        with b:
            charts.show(charts.ranked(A.by_category(fam, "Income"), "Where the money comes from", C.INCOME_COLOR), "src_chart")
        a, b, c = st.columns(3)
        with a:
            charts.show(charts.member_bars(view, NAMES), "mem")
        with b:
            charts.show(charts.donut(fam[fam.Type == "Expense"].groupby("PaymentMode")["Amount"].sum(), "Payment modes"), "pay")
        with c:
            charts.show(charts.donut(fam[fam.Type == "Expense"].groupby("Priority")["Amount"].sum(), "Spending priority"), "prio")
        charts.show(charts.cumulative_savings(m), "cum")
        charts.show(charts.heatmap(A.external(pool, selected)), "heat")
        st.caption("The heatmap follows every slicer except the date filter.")
        with st.expander("📄 Monthly numbers"):
            st.dataframe(m.rename_axis("Month").reset_index(), hide_index=True, width="stretch",
                         column_config={"Month": st.column_config.DateColumn(format="MMM YYYY")})
        st.subheader("🧠 Smart insights")
        for text in ml.insights(fam, previous, budgets, start, end):
            ui.insight(text)

elif page == PAGES[1]:
    ui.hero("Family Profiles", "Pick a person to see income sources, expenses, payment types and dates.")
    who = st.radio("Member", C.MEMBERS, format_func=lambda m: f"{C.EMOJI[m]} {NAMES[m]}", horizontal=True, key="who")
    own_pool = A.apply_slicers(tx, [who], **slicers)
    own = A.between(own_pool, start, end)
    left, right = st.columns([1, 3])
    with left:
        person_cards(own, [who])
        upload = st.file_uploader(f"📸 Upload {NAMES[who]}'s photo", ["png", "jpg", "jpeg", "webp"], key=f"photo_{who}")
        if upload and st.button("Save photo", key=f"save_{who}"):
            try:
                persist(photos.save(who, upload))
                flash("Photo saved.")
                st.rerun()
            except (OSError, ValueError):
                st.error("That file could not be read as an image.")
    with right:
        kpi_row(own, A.between(own_pool, prev_start, prev_end), extra=False)
        if own.empty:
            st.info("No transactions for this person in the selected range.")
        else:
            a, b = st.columns(2)
            with a:
                charts.show(charts.ranked(A.by_category(own, "Income"), "Income sources", C.INCOME_COLOR), "p_src")
            with b:
                charts.show(charts.ranked(A.by_category(own, "Expense"), "Expenses by category", C.EXPENSE_COLOR), "p_cat")
    if not own.empty:
        a, b = st.columns([3, 2])
        with a:
            charts.show(charts.income_vs_expense(A.monthly(own)), "p_month")
        with b:
            charts.show(charts.donut(own.groupby("PaymentMode")["Amount"].sum(), "Payment modes used"), "p_pay")
        st.subheader("🧾 Transaction history")
        kind = st.segmented_control("Transaction type", ["All", "Income", "Expense"], default="All", key="kind")
        table(own if kind in (None, "All") else own[own.Type == kind], "p_table")

elif page == PAGES[2]:
    ui.hero("Add Transaction", "Saved straight into data/family_finance.xlsx")
    if not github_sync.enabled():
        st.caption("ℹ️ On Streamlit Cloud, new entries are lost on restart unless GitHub sync is set up (see README).")
    one, bulk, remove = st.tabs(["✍️ Single entry", "📤 Bulk CSV", "🗑️ Delete"])
    with one:
        a, b, c = st.columns(3)
        member = a.selectbox("Member", C.MEMBERS, format_func=NAMES.get, key="n_member")
        typ = b.radio("Transaction type", ["Expense", "Income"], horizontal=True, key="n_type")
        when = c.date_input("Date", TODAY, key="n_date")
        desc = st.text_input("Description", key="n_desc", max_chars=120,
                             placeholder="e.g. petrol refill, pizza with friends, web design project")
        options = C.INCOME_SOURCES if typ == "Income" else C.EXPENSE_CATEGORIES
        options = options + sorted(set(tx.loc[tx.Type == typ, "Category"]) - set(options))
        guess = ml.suggest_category(ml.train_categoriser(tx, typ), desc)
        index = 0
        if guess and guess[1] >= 0.4 and guess[0] in options:
            index = options.index(guess[0])
            st.success(f"🤖 AI suggests **{guess[0]}** ({guess[1]:.0%} confident). You can change it below.")
        category = st.selectbox("Category / Source", options, index=index, key=f"n_cat_{typ}_{index}")
        other = ""
        if category in ("Pocket Money", "Pocket Money Given"):
            label = "Given to" if typ == "Expense" else "Received from"
            other = st.selectbox(label, [m for m in C.MEMBERS if m != member], format_func=NAMES.get, key="n_other")
            st.caption("The matching entry for the other person is added automatically.")
        a, b, c = st.columns(3)
        amount = a.number_input("Amount (₹)", min_value=0.0, step=100.0, key="n_amount")
        mode = b.selectbox("Payment mode", C.PAYMENT_MODES, key="n_mode")
        priority = c.selectbox("Priority", C.PRIORITIES, index=2, key="n_pri")
        important = st.checkbox("⭐ Mark as important", key="n_imp")
        if st.button("💾 Save transaction", key="n_save"):
            if amount <= 0:
                st.error("Enter an amount above 0.")
            else:
                row = dict(Date=when, Member=member, Type=typ, Category=category, Description=desc.strip(),
                           Amount=amount, PaymentMode=mode, Priority=priority,
                           Important="Yes" if important else "No", TransferWith=other)
                new_rows = [row]
                if other:
                    mirror = "Income" if typ == "Expense" else "Expense"
                    new_rows.append({**row, "Member": other, "Type": mirror, "TransferWith": member,
                                     "Category": "Pocket Money" if mirror == "Income" else "Pocket Money Given"})
                DM.add_transactions(pd.DataFrame(new_rows))
                persist()
                flash(f"Saved {typ.lower()} of {inr(amount)} for {NAMES[member]}.")
                for k in ("n_desc", "n_amount"):
                    st.session_state.pop(k, None)
                st.rerun()
    with bulk:
        st.write("Columns needed: **Date, Member, Type, Category, Amount**. Optional: Description, PaymentMode, Priority, Important.")
        sample = "Date,Member,Type,Category,Amount,Description,PaymentMode\n2026-12-01,Son,Expense,Transport,250,Cab ride,UPI\n"
        st.download_button("Download CSV template", sample, "template.csv", "text/csv")
        csv = st.file_uploader("Upload CSV", ["csv"], key="csv")
        if csv:
            try:
                incoming = pd.read_csv(io.BytesIO(csv.getvalue()))
                DM.clean_new_rows(incoming)
                st.dataframe(incoming, hide_index=True)
                done = st.session_state.get("imported") == csv.file_id
                if st.button(f"Import {len(incoming)} rows", disabled=done):
                    DM.add_transactions(incoming)
                    st.session_state.imported = csv.file_id
                    persist()
                    flash(f"Imported {len(incoming)} rows.")
                    st.rerun()
            except (ValueError, pd.errors.ParserError) as err:
                st.error(f"Cannot import: {err}")
    with remove:
        recent = tx.sort_values("ID", ascending=False).head(50)
        if len(recent):
            labels = {int(r.ID): f"#{int(r.ID)} · {r.Date:%d %b %Y} · {NAMES.get(r.Member, r.Member)} · {r.Category} · {inr(r.Amount)}"
                      for r in recent.itertuples()}
            pick = st.selectbox("Recently added", list(labels), format_func=labels.get)
            sure = st.checkbox("Yes, delete this permanently", key=f"sure_{pick}")
            if st.button("Delete", disabled=not sure):
                DM.delete_transaction(pick)
                persist()
                flash("Transaction deleted.")
                st.rerun()

elif page == PAGES[3]:
    ui.hero("Transactions", f"{len(view):,} rows match your slicers")
    kpi_row(fam, previous, extra=False)
    table(view, "all_table")
    st.download_button("⬇️ Download CSV", view.to_csv(index=False).encode("utf-8-sig"), "transactions.csv", "text/csv")

elif page == PAGES[4]:
    ui.hero("Budgets & Goals", "Family budgets for the selected dates, and progress towards big dreams.")
    household = A.between(tx[tx.Type == "Expense"], start, end)
    status = A.budget_status(household, budgets, start, end)
    st.subheader("Budget usage")
    for r in status.rename(columns={"Used %": "Used"}).itertuples():
        used = r.Used
        flag = "🔴 Over" if used > 105 else "🟡 Close" if used > 85 else "🟢 OK"
        st.progress(min(used / 100, 1.0), text=f"{flag} · {r.Category}: {inr(r.Spent)} of {inr(r.Budget)} ({used:.0f}%)")
    with st.expander("✏️ Edit monthly budgets"):
        edited = st.data_editor(budgets, num_rows="dynamic", hide_index=True, width="stretch", key="bud_edit",
                                column_config={"Category": st.column_config.SelectboxColumn(options=C.EXPENSE_CATEGORIES, required=True),
                                               "MonthlyBudget": st.column_config.NumberColumn(min_value=0, required=True)})
        if st.button("Save budgets"):
            DM.save_sheet("Budgets", edited.dropna())
            persist()
            flash("Budgets saved.")
            st.rerun()
    st.subheader("🎯 Savings goals")
    cards = []
    for i, g in enumerate(goals.dropna().itertuples()):
        left_amt = max(g.Target - g.Saved, 0)
        months_left = max(1, round((pd.Timestamp(g.Deadline) - pd.Timestamp(TODAY)).days / 30.44))
        pct = g.Saved / g.Target * 100 if g.Target else 0
        cards.append((str(g.Goal), f"{pct:.0f}%", f"Save {inr(left_amt / months_left)}/month till {pd.Timestamp(g.Deadline):%b %Y}",
                      list(C.MEMBER_COLORS.values())[i % 4], ""))
    ui.kpis(cards)
    with st.expander("✏️ Edit goals"):
        edited = st.data_editor(goals, num_rows="dynamic", hide_index=True, width="stretch", key="goal_edit",
                                column_config={"Deadline": st.column_config.DateColumn()})
        if st.button("Save goals"):
            DM.save_sheet("Goals", edited.dropna())
            persist()
            flash("Goals saved.")
            st.rerun()
    st.subheader("🔮 What-if savings simulator")
    base = A.external(A.between(tx, pd.Timestamp(TODAY) - pd.DateOffset(months=12), pd.Timestamp(TODAY)), C.MEMBERS)
    t = A.totals(base)
    a, b, c = st.columns(3)
    cut = a.slider("Cut expenses by %", 0, 40, 10)
    ret = b.slider("Expected yearly return %", 0.0, 15.0, 7.0, 0.5)
    yrs = c.slider("Years", 1, 20, 5)
    saving = (t["income"] - t["expense"] * (1 - cut / 100)) / 12
    rate = ret / 1200
    future = max(saving, 0) * (((1 + rate) ** (yrs * 12) - 1) / rate if rate else yrs * 12)
    ui.kpis([("Monthly saving", inr(saving), "based on the last 12 months", "#22d3ee", ""),
             (f"Value after {yrs} years", inr(future, True), "an estimate, not a guaranteed return", "#d9468f", "")])

elif page == PAGES[5]:
    ui.hero("AI Lab", "Machine learning on your own data. Runs locally, no API key needed.")
    st.caption("Uses the Members slicer and all history. The date filter does not apply here.")
    history = A.external(tx[tx.Member.isin(selected)], selected)
    t1, t2, t3, t4 = st.tabs(["📈 Forecast", "🚨 Anomalies", "🧩 Spending clusters", "💬 Ask your data"])
    with t1:
        a, b = st.columns(2)
        target = a.selectbox("Predict", ["Expense", "Income", "Savings"])
        horizon = b.slider("Months ahead", 3, 12, 6)
        complete = history[history.Date < pd.Timestamp(TODAY).replace(day=1)]   # skip the unfinished month
        series = A.monthly(complete).get(target, pd.Series(dtype=float))
        if target == "Savings":
            parts = [ml.forecast(A.monthly(complete).get(k, pd.Series(dtype=float)), horizon) for k in ("Income", "Expense")]
            result = None
            if all(parts):
                i, e = parts[0]["table"], parts[1]["table"]
                st.dataframe(pd.DataFrame({"Month": i.index.strftime("%b %Y"), "Expected savings": (i.Forecast - e.Forecast).round()}),
                             hide_index=True, width="stretch")
                st.caption("Forecast income minus forecast expense.")
        else:
            result = ml.forecast(series, horizon)
        if result:
            charts.show(charts.forecast_chart(series, result["table"], target), "fc")
            st.info(f"Model: **{result['model']}** · average error on the last 6 months: **{result['mape']:.1f}%**")
            st.dataframe(result["table"].round().rename_axis("Month").reset_index(), hide_index=True, width="stretch",
                         column_config={"Month": st.column_config.DateColumn(format="MMM YYYY")})
        elif len(series) < 18:
            st.warning("Forecasting needs at least 18 complete months of data.")
    with t2:
        odd = ml.anomalies(history)
        st.write(f"**{len(odd)}** expenses are far above what is normal for that person and category.")
        st.dataframe(odd[["Date", "Member", "Category", "Description", "Amount", "Typical", "Times"]], hide_index=True,
                     width="stretch", column_config={"Date": st.column_config.DateColumn(format="DD MMM YYYY"),
                                                     "Times": st.column_config.NumberColumn("× usual", format="%.1f")})
    with t3:
        clustered = ml.cluster_months(A.monthly(history))
        if clustered.empty:
            st.warning("Needs at least 6 months of data.")
        else:
            summary = clustered.groupby("Cluster")["Expense"].agg(["count", "mean"])
            colors = {"Low spend": "#22d3ee", "Normal": "#8b5cf6", "Heavy spend": "#d9468f"}
            ui.kpis([(n, inr(summary.loc[n, "mean"], True), f"average · {int(summary.loc[n, 'count'])} months", colors[n], "")
                     for n in colors if n in summary.index])
            st.dataframe(clustered.rename_axis("Month").reset_index()[["Month", "Expense", "Cluster"]], hide_index=True,
                         width="stretch", column_config={"Month": st.column_config.DateColumn(format="MMM YYYY")})
    with t4:
        st.write("Try: *how much did son spend on food last year* · *mother income 2024* · *father groceries last 3 months*")
        question = st.text_input("Your question", key="q")
        if question and len(tx):
            answer, rows = ml.ask(question, tx, TODAY, NAMES)
            ui.insight("🤖 " + answer)
            table(rows, "ask_table")

elif page == PAGES[6]:
    ui.hero("Reports", "A formatted Excel report of whatever your slicers show.")
    kpi_row(fam, previous, extra=False)
    title = f"Family report · {start:%d %b %Y} to {end:%d %b %Y}"
    if view.empty:
        st.info("Nothing to report for these filters.")
    else:
        st.download_button("📊 Download Excel report (charts + formulas)", report.build(view, fam, title),
                           f"family_report_{start:%Y%m%d}_{end:%Y%m%d}.xlsx",
                           "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    st.download_button("🗄️ Download full data workbook (backup)", C.DATA_FILE.read_bytes(), "family_finance.xlsx",
                       "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

else:
    ui.hero("Settings", "Names, photos and data sync.")
    st.subheader("Names and occupations")
    edited = st.data_editor(sheets["Members"], disabled=["Member"], hide_index=True, width="stretch", key="mem_edit")
    if st.button("Save names"):
        DM.save_sheet("Members", edited.fillna(""))
        persist()
        flash("Saved.")
        st.rerun()
    st.subheader("Family photos")
    for col, m in zip(st.columns(4), C.MEMBERS):
        with col:
            st.markdown(f"**{NAMES[m]}**")
            st.image(photos.uri(m), width=150)
            up = st.file_uploader("Photo", ["png", "jpg", "jpeg", "webp"], key=f"set_{m}", label_visibility="collapsed")
            if up and st.button("Save photo", key=f"setsave_{m}"):
                try:
                    persist(photos.save(m, up))
                    flash("Photo saved.")
                    st.rerun()
                except (OSError, ValueError):
                    st.error("That file could not be read as an image.")
    st.subheader("Sync")
    if github_sync.enabled():
        st.success("GitHub sync is ON: changes are committed to your repository.")
    else:
        st.warning("GitHub sync is OFF: changes are saved only on the machine running the app.")
