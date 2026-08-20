from datetime import date
from app.services.reconciliation_service import match_bank_transactions
from app.models import Transaction, BankTransaction


def test_reconciliation_matches_amount_and_date():
    internal = [Transaction(id=1, transaction_id='T-1', date=date(2026, 1, 4), description='AWS billing', amount=100, transaction_type='Expense')]
    bank = [BankTransaction(bank_reference='B-1', date=date(2026, 1, 4), description='AWS billing payment', amount=100, transaction_type='Expense')]
    match_bank_transactions(internal, bank)
    assert bank[0].matched
    assert bank[0].match_status == 'Matched'
