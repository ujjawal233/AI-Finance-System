from datetime import datetime, date

from app import db


class Transaction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    transaction_id = db.Column(db.String(100), unique=True, nullable=False, index=True)
    date = db.Column(db.Date, nullable=False, index=True)
    description = db.Column(db.String(255), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    transaction_type = db.Column(db.String(20), nullable=False)
    category = db.Column(db.String(50), nullable=False, default="Other")
    payment_method = db.Column(db.String(50), default="Bank")
    source = db.Column(db.String(50), default="Internal")
    status = db.Column(db.String(30), default="Unreconciled")
    is_anomaly = db.Column(db.Boolean, default=False)
    anomaly_score = db.Column(db.Float, default=0.0)
    anomaly_reason = db.Column(db.String(255), default="")
    is_duplicate = db.Column(db.Boolean, default=False)
    duplicate_status = db.Column(db.String(30), default="Pending Review")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class BankTransaction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    bank_reference = db.Column(db.String(100), unique=True, nullable=False)
    date = db.Column(db.Date, nullable=False)
    description = db.Column(db.String(255), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    transaction_type = db.Column(db.String(20), nullable=False)
    matched = db.Column(db.Boolean, default=False)
    matched_transaction_id = db.Column(db.Integer, db.ForeignKey("transaction.id"))
    match_status = db.Column(db.String(30), default="Unmatched")

    matched_transaction = db.relationship("Transaction", backref="bank_matches")


class AuditLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    action = db.Column(db.String(80), nullable=False)
    description = db.Column(db.String(255), nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
