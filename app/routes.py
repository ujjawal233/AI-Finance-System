from datetime import date, datetime
from io import BytesIO, StringIO

import pandas as pd
from flask import Blueprint, flash, redirect, render_template, request, send_file, url_for
from sqlalchemy import func

from app import db
from app.models import AuditLog, BankTransaction, Transaction
from app.services.anomaly_detection import score_transactions
from app.services.categorization import categorize
from app.services.csv_service import read_transaction_csv
from app.services.duplicate_detection import find_duplicate_candidates
from app.services.insights import generate_insights
from app.services.reconciliation_service import match_bank_transactions

main = Blueprint("main", __name__)


def log(action, description):
    db.session.add(AuditLog(action=action, description=description))


def summary_data():
    transactions = Transaction.query.order_by(Transaction.date).all()
    income = sum(t.amount for t in transactions if t.transaction_type.lower() == "income")
    expenses = sum(t.amount for t in transactions if t.transaction_type.lower() == "expense")
    bank = BankTransaction.query.all()
    return {"transactions": transactions, "income": income, "expenses": expenses, "net": income - expenses,
            "reconciled": sum(t.status == "Reconciled" for t in transactions),
            "unreconciled": sum(t.status != "Reconciled" for t in transactions),
            "anomalies": sum(t.is_anomaly for t in transactions), "duplicates": sum(t.is_duplicate for t in transactions),
            "bank": bank, "insights": generate_insights(transactions, bank)}


def chart_data(transactions):
    monthly = {}
    categories = {}
    statuses = {}
    for item in transactions:
        key = item.date.strftime("%Y-%m")
        monthly.setdefault(key, {"income": 0, "expense": 0})
        monthly[key][item.transaction_type.lower()] = monthly[key].get(item.transaction_type.lower(), 0) + item.amount
        if item.transaction_type.lower() == "expense":
            categories[item.category] = categories.get(item.category, 0) + item.amount
        statuses[item.status] = statuses.get(item.status, 0) + 1
    labels = sorted(monthly)
    return {"months": labels, "income": [round(monthly[x].get("income", 0), 2) for x in labels], "expense": [round(monthly[x].get("expense", 0), 2) for x in labels], "categories": categories, "statuses": statuses}


@main.route("/")
def dashboard():
    data = summary_data()
    return render_template("dashboard.html", data=data, charts=chart_data(data["transactions"]))


@main.route("/transactions")
def transactions():
    query = Transaction.query
    category = request.args.get("category")
    transaction_type = request.args.get("transaction_type")
    if category:
        query = query.filter_by(category=category)
    if transaction_type:
        query = query.filter_by(transaction_type=transaction_type)
    return render_template("transactions.html", transactions=query.order_by(Transaction.date.desc()).all(), categories=sorted({t.category for t in Transaction.query.all()}))


@main.route("/transactions/add", methods=["POST"])
def add_transaction():
    try:
        transaction = Transaction(transaction_id=request.form["transaction_id"].strip(), date=datetime.strptime(request.form["date"], "%Y-%m-%d").date(), description=request.form["description"].strip(), amount=float(request.form["amount"]), transaction_type=request.form["transaction_type"], payment_method=request.form["payment_method"], category=categorize(request.form["description"], request.form["transaction_type"]))
        if Transaction.query.filter_by(transaction_id=transaction.transaction_id).first():
            raise ValueError("Transaction ID already exists.")
        db.session.add(transaction)
        db.session.flush()
        all_transactions = Transaction.query.all()
        for item in all_transactions:
            item.is_duplicate = False
        for first, second in find_duplicate_candidates(all_transactions):
            first.is_duplicate = second.is_duplicate = True
        score_transactions(all_transactions)
        log("Transaction added", f"Added {transaction.transaction_id}")
        db.session.commit()
        flash("Transaction added and analyzed.", "success")
    except (KeyError, ValueError) as error:
        db.session.rollback()
        flash(str(error), "danger")
    return redirect(url_for("main.transactions"))


@main.route("/upload", methods=["GET", "POST"])
def upload():
    if request.method == "POST":
        file = request.files.get("file")
        if not file or not file.filename:
            flash("Choose a CSV file first.", "danger")
            return redirect(url_for("main.upload"))
        try:
            frame = read_transaction_csv(file)
            added = 0
            for row in frame.to_dict("records"):
                if Transaction.query.filter_by(transaction_id=str(row["transaction_id"])).first():
                    continue
                db.session.add(Transaction(transaction_id=str(row["transaction_id"]), date=row["date"].date(), description=str(row["description"]), amount=float(row["amount"]), transaction_type=str(row["transaction_type"]).title(), payment_method=str(row["payment_method"]), category=categorize(str(row["description"]), str(row["transaction_type"]))))
                added += 1
            db.session.flush()
            all_transactions = Transaction.query.all()
            for first, second in find_duplicate_candidates(all_transactions):
                first.is_duplicate = second.is_duplicate = True
            score_transactions(all_transactions)
            log("CSV imported", f"Imported {added} transactions from {file.filename}")
            db.session.commit()
            flash(f"Imported {added} transactions. Categorization, anomaly and duplicate checks completed.", "success")
        except (ValueError, pd.errors.ParserError) as error:
            db.session.rollback()
            flash(str(error), "danger")
        return redirect(url_for("main.upload"))
    return render_template("upload.html")


@main.route("/reconciliation", methods=["GET", "POST"])
def reconciliation():
    if request.method == "POST":
        file = request.files.get("bank_file")
        if not file or not file.filename:
            flash("Choose a bank statement CSV first.", "danger")
            return redirect(url_for("main.reconciliation"))
        try:
            frame = pd.read_csv(file)
            required = {"bank_reference", "date", "description", "amount", "transaction_type"}
            missing = required - set(frame.columns)
            if missing:
                raise ValueError(f"Missing required columns: {', '.join(sorted(missing))}")
            for row in frame.to_dict("records"):
                if BankTransaction.query.filter_by(bank_reference=str(row["bank_reference"])).first():
                    continue
                db.session.add(BankTransaction(bank_reference=str(row["bank_reference"]), date=pd.to_datetime(row["date"]).date(), description=str(row["description"]), amount=float(row["amount"]), transaction_type=str(row["transaction_type"]).title()))
            db.session.flush()
            match_bank_transactions(Transaction.query.all(), BankTransaction.query.all())
            log("Reconciliation run", f"Processed bank file {file.filename}")
            db.session.commit()
            flash("Bank statement processed and matching completed.", "success")
        except (ValueError, TypeError, pd.errors.ParserError) as error:
            db.session.rollback()
            flash(f"Bank CSV error: {error}", "danger")
        return redirect(url_for("main.reconciliation"))
    bank = BankTransaction.query.order_by(BankTransaction.date.desc()).all()
    return render_template("reconciliation.html", bank=bank, matched=sum(x.matched for x in bank), rate=(sum(x.matched for x in bank) / len(bank) * 100 if bank else 0))


@main.route("/reconciliation/match/<int:bank_id>/<int:transaction_id>", methods=["POST"])
def confirm_reconciliation(bank_id, transaction_id):
    bank_item = db.get_or_404(BankTransaction, bank_id)
    transaction = db.get_or_404(Transaction, transaction_id)
    bank_item.matched = True
    bank_item.matched_transaction_id = transaction.id
    bank_item.match_status = "Matched"
    transaction.status = "Reconciled"
    log("Manual match confirmed", f"Matched {bank_item.bank_reference} to {transaction.transaction_id}")
    db.session.commit()
    flash("Reconciliation match confirmed.", "success")
    return redirect(url_for("main.reconciliation"))


@main.route("/anomalies")
def anomalies():
    return render_template("anomalies.html", transactions=Transaction.query.filter_by(is_anomaly=True).order_by(Transaction.anomaly_score.desc()).all())


@main.route("/analytics")
def analytics():
    transactions = Transaction.query.order_by(Transaction.date).all()
    return render_template("analytics.html", transactions=transactions, charts=chart_data(transactions))


@main.route("/reports")
def reports():
    return render_template("reports.html")


@main.route("/export/<report>")
def export(report):
    transactions = Transaction.query.order_by(Transaction.date).all()
    if report == "anomalies":
        transactions = [t for t in transactions if t.is_anomaly]
    elif report == "expenses":
        transactions = [t for t in transactions if t.transaction_type.lower() == "expense"]
    if report == "reconciliation":
        rows = [{"bank_reference": b.bank_reference, "date": b.date, "description": b.description, "amount": b.amount, "status": b.match_status, "matched_transaction_id": b.matched_transaction_id} for b in BankTransaction.query.all()]
    else:
        rows = [{"transaction_id": t.transaction_id, "date": t.date, "description": t.description, "amount": t.amount, "transaction_type": t.transaction_type, "category": t.category, "status": t.status, "is_anomaly": t.is_anomaly, "anomaly_score": t.anomaly_score, "is_duplicate": t.is_duplicate} for t in transactions]
    output = StringIO()
    pd.DataFrame(rows).to_csv(output, index=False)
    return send_file(BytesIO(output.getvalue().encode()), mimetype="text/csv", as_attachment=True, download_name=f"{report}_report.csv")


@main.route("/duplicate/<int:transaction_id>/<decision>", methods=["POST"])
def duplicate_decision(transaction_id, decision):
    item = db.get_or_404(Transaction, transaction_id)
    item.duplicate_status = "Confirmed Duplicate" if decision == "confirm" else "Not Duplicate"
    log("Duplicate reviewed", f"{item.transaction_id}: {item.duplicate_status}")
    db.session.commit()
    return redirect(url_for("main.transactions"))
