from datetime import date
from io import BytesIO

from app import db
from app.models import Transaction
from app.services.anomaly_detection import score_transactions
from app.services.categorization import categorize
from app.services.duplicate_detection import find_duplicate_candidates


def test_categorization():
    assert categorize("AWS cloud billing") == "Software"
    assert categorize("Uber ride") == "Travel"


def test_transaction_creation_and_upload(client, app):
    response = client.post('/transactions/add', data={'transaction_id':'T-1','date':'2026-01-01','description':'Swiggy order','amount':'500','transaction_type':'Expense','payment_method':'UPI'}, follow_redirects=True)
    assert response.status_code == 200
    with app.app_context():
        item = Transaction.query.one()
        assert item.category == 'Food'
    csv = b'transaction_id,date,description,amount,transaction_type,payment_method\nT-2,2026-01-02,Monthly salary,1000,Income,Bank\n'
    response = client.post('/upload', data={'file': (BytesIO(csv), 'transactions.csv')}, content_type='multipart/form-data', follow_redirects=True)
    assert response.status_code == 200


def test_anomaly_and_duplicates():
    records = [Transaction(transaction_id=f'T-{i}', date=date(2026, 1, i), description='AWS cloud billing', amount=100, transaction_type='Expense', category='Software') for i in range(1, 6)]
    records.append(Transaction(transaction_id='T-X', date=date(2026, 1, 5), description='AWS cloud billing unusual', amount=10000, transaction_type='Expense', category='Software'))
    score_transactions(records)
    assert records[-1].is_anomaly
    assert find_duplicate_candidates([records[0], Transaction(transaction_id='T-Y', date=date(2026, 1, 1), description='AWS cloud billing', amount=100, transaction_type='Expense', category='Software')])
