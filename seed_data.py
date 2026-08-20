from datetime import date, timedelta
from pathlib import Path
import csv
import random

from app import create_app, db
from app.models import BankTransaction, Transaction
from app.services.anomaly_detection import score_transactions
from app.services.categorization import categorize
from app.services.duplicate_detection import find_duplicate_candidates
from app.services.reconciliation_service import match_bank_transactions

random.seed(42)
BASE = Path(__file__).resolve().parent
DATA = BASE / "data"
DATA.mkdir(exist_ok=True)

DESCRIPTIONS = [("Swiggy order", "Expense", 650), ("Uber ride", "Expense", 420), ("AWS cloud billing", "Expense", 4800), ("Electricity bill", "Expense", 2200), ("Monthly rent", "Expense", 30000), ("Amazon office supplies", "Expense", 3500), ("Google Ads campaign", "Expense", 8500), ("Pharmacy purchase", "Expense", 1200), ("Netflix subscription", "Expense", 650), ("Client payment", "Income", 55000), ("Monthly salary", "Income", 95000)]


def build_rows():
    rows = []
    start = date.today() - timedelta(days=180)
    for index in range(1, 161):
        description, kind, typical = DESCRIPTIONS[(index * 7) % len(DESCRIPTIONS)]
        amount = round(max(100, typical * random.uniform(.72, 1.3)), 2)
        if index in (37, 112):
            description, kind, amount = "AWS cloud billing unusual spike", "Expense", 98000
        if index == 75:
            description, kind, amount = "Swiggy order", "Expense", 1450
        rows.append({"transaction_id": f"TXN-{index:04d}", "date": (start + timedelta(days=index)).isoformat(), "description": description, "amount": amount, "transaction_type": kind, "payment_method": "Bank" if index % 3 else "UPI"})
    rows.append({**rows[74], "transaction_id": "TXN-0161"})
    return rows


def write_samples(rows):
    with (DATA / "sample_transactions.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0].keys()); writer.writeheader(); writer.writerows(rows)
    bank_rows = [{"bank_reference": f"BANK-{i:04d}", "date": row["date"], "description": row["description"], "amount": row["amount"], "transaction_type": row["transaction_type"]} for i, row in enumerate(rows[:130], 1)]
    bank_rows.extend([{"bank_reference": "BANK-UNMATCH-1", "date": date.today().isoformat(), "description": "Unknown bank debit", "amount": 7777, "transaction_type": "Expense"}])
    with (DATA / "sample_bank_statement.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=bank_rows[0].keys()); writer.writeheader(); writer.writerows(bank_rows)


def seed():
    app = create_app()
    with app.app_context():
        db.drop_all(); db.create_all()
        rows = build_rows(); write_samples(rows)
        for row in rows:
            db.session.add(Transaction(transaction_id=row["transaction_id"], date=date.fromisoformat(row["date"]), description=row["description"], amount=row["amount"], transaction_type=row["transaction_type"], category=categorize(row["description"], row["transaction_type"]), payment_method=row["payment_method"], source="Seed data"))
        db.session.flush()
        transactions = Transaction.query.all()
        for first, second in find_duplicate_candidates(transactions):
            first.is_duplicate = second.is_duplicate = True
        score_transactions(transactions)
        with (DATA / "sample_bank_statement.csv").open(encoding="utf-8") as handle:
            for line in csv.DictReader(handle):
                db.session.add(BankTransaction(bank_reference=line["bank_reference"], date=date.fromisoformat(line["date"]), description=line["description"], amount=float(line["amount"]), transaction_type=line["transaction_type"]))
        db.session.flush(); match_bank_transactions(transactions, BankTransaction.query.all())
        db.session.commit()
        print(f"Seeded {len(transactions)} transactions and {BankTransaction.query.count()} bank records.")


if __name__ == "__main__":
    seed()
