# AI-Powered Financial Reconciliation & Expense Controller

A local-first prototype for the Razorpay AI Builder Internship 2026, Track 4: AI Finance Controller. It turns transaction and bank CSV files into a reviewable finance-control workflow.

## Problem and solution
Finance teams need more than a ledger: they need to see what changed, what does not reconcile, and which records deserve human attention. This app validates source data, classifies expenses, scores potential anomalies, detects duplicate candidates, reconciles bank records, generates deterministic insights, and exports evidence.

**Data -> Processing -> AI/ML -> Decision -> Action**

CSV/manual transaction -> validation and categorization -> Isolation Forest plus category-deviation rules -> Potential Anomaly / Duplicate / Match status -> controller review and CSV report.

## Features
- SQLite-backed transaction management and manual entry
- CSV upload with required-column, date, amount, blank-value, and duplicate-ID validation
- Transparent keyword categorization with 12 finance categories
- Scikit-learn Isolation Forest anomaly scoring with human-readable reasons
- Similar amount/date/description duplicate candidates with review actions
- Bank reconciliation using amount, date, and description similarity
- Dashboard metrics, Chart.js cash-flow/category/status charts, and insights
- Analytics view, anomaly queue, audit log model, and CSV exports
- Deterministic sample data with 161 transactions and 131 bank records

## Tech stack and architecture
Python 3.11+, Flask, Flask-SQLAlchemy, SQLite, Pandas, NumPy, scikit-learn, Bootstrap 5, Chart.js.

`app/models.py` owns persistence. `app/services/` owns validation, categorization, anomaly detection, duplicate detection, reconciliation, and insights. `app/routes.py` is the HTTP/controller layer. Templates and static assets provide the browser experience.

## Run locally
Windows PowerShell:

```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python seed_data.py
python run.py
```

Open http://127.0.0.1:5000. The seed command creates `instance/finance.db` and writes `data/sample_transactions.csv` plus `data/sample_bank_statement.csv`.

## CSV formats
Transactions require: `transaction_id,date,description,amount,transaction_type,payment_method`.
Bank statements require: `bank_reference,date,description,amount,transaction_type`.
Dates use `YYYY-MM-DD`; amounts are non-negative numbers.

## How the local AI works
Isolation Forest receives amount, category encoding, weekday, and income/expense features. A second transparent rule compares each amount with its category average; a flag is stored with a score and explanation. This is anomaly triage, not guaranteed fraud detection. Keyword classification is intentionally explainable and is not presented as advanced language AI.

## Tests

```powershell
venv\Scripts\python.exe -m pytest -q
```

## Screenshots
Add screenshots of the dashboard, anomaly queue, reconciliation view, and upload validation here after running the demo.

## Limitations and future improvements
This prototype has no authentication, multi-tenant controls, currency normalization, background job queue, or production database migrations. Future work could add learned categorization from reviewed labels, richer fuzzy matching, role-based approvals, and PDF report generation.

## Disclaimer
This is a prototype/demo financial controller. It does not provide guaranteed fraud detection, accounting compliance, investment guidance, or financial advice. Review all signals with a qualified finance professional.

## Suggested repository metadata
Repository name: `ai-powered-financial-controller`
Description: `Local-first AI finance controller for transaction categorization, anomaly triage, duplicate review, reconciliation, and evidence exports.`

Suggested commits: `feat: add SQLite finance controller core`; `feat: add local anomaly and reconciliation services`; `feat: add dashboard and reporting workflow`; `test: cover transaction upload and matching`.
"# AI-Finance-System" 
