# 💎 NeonNest: Family Expense Tracker

A neon-styled family finance dashboard built with **Python, Streamlit, Excel, Plotly and scikit-learn**
for Father, Mother, Son and Daughter.

> The bundled 2022–2026 records are **made-up sample data**. Replace them with your own.

## Features
| Area | What you get |
|---|---|
| Dashboard | KPI cards, member cards, income vs expense, category & source ranking, heatmap, health score, insights |
| Family Profiles | Photo upload, income sources, expenses, payment modes, dated history per person |
| Slicers | This month, last month, last 3/6 months, this/last year, all time, custom dates, member, source, category, payment mode, priority, important only, search, amount |
| Add Transaction | Form with AI category suggestion, CSV bulk import, delete. Saved to Excel |
| Budgets & Goals | Editable budgets and goals, what-if savings simulator |
| AI Lab | Forecast, anomaly detection (IsolationForest), month clustering (KMeans), simple question answering |
| Reports | Excel report with formulas and native charts, full workbook backup |

The "insights" and "ask your data" features are rule-based. No data is sent to any AI service.

## Run locally (Python 3.10+)
```bash
pip install -r requirements.txt
streamlit run app.py
```
Windows: double-click `run_windows.bat`.

## Upload to GitHub
**Create a PRIVATE repository**: it will hold your family's photos and money records.
```bash
git init
git add .
git commit -m "Family expense tracker"
git branch -M main
git remote add origin https://github.com/YOUR-NAME/family-expense-tracker.git
git push -u origin main
```
If you upload through the GitHub website instead, include the `.streamlit` folder (it is hidden on Mac/Linux).

## Deploy on Streamlit Community Cloud
1. Go to https://share.streamlit.io and sign in with GitHub.
2. Create an app, pick your repository, branch `main`, main file `app.py`.
3. In the app's **Secrets**, add at least `APP_PASSWORD = "your-strong-password"`.
4. In the app's sharing settings, limit who can view it.

## ⚠️ Keeping your data on Streamlit Cloud
Streamlit Cloud storage is **temporary**. Without sync, added transactions and uploaded photos disappear
when the app restarts. To keep them, add these secrets (see `.streamlit/secrets.toml.example`):
```toml
GITHUB_TOKEN = "..."   # fine-grained token, this repo only, Contents: Read and write
GITHUB_REPO = "YOUR-NAME/family-expense-tracker"
GITHUB_BRANCH = "main"
```
Every save is then committed to your repo. Never commit the token itself.
This suits one family adding entries one at a time, not many people saving at once.

## Using your own data
- Change names and jobs in **Settings**, upload photos there or in **Family Profiles**.
- Edit `data/family_finance.xlsx` (sheet `Transactions`) or import a CSV.
  To start empty, delete the data rows in that sheet but keep the header row, then add entries in the app.
- `TransferWith` marks pocket money moved inside the family, so family totals don't count it twice.
- `python scripts/generate_data.py` restores the sample data (**overwrites** the workbook).

## Project layout
```
app.py              pages and slicers
src/                data, analytics, ML, charts, styles, reports, GitHub sync
data/               Excel database
assets/photos/      family photos
tests/test_app.py   checks:  python tests/test_app.py
```
