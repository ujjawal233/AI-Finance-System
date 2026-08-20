"""Train a reusable Isolation Forest artifact from the current transaction table."""
from pathlib import Path
import pickle
import numpy as np
from sklearn.ensemble import IsolationForest

from app import create_app
from app.models import Transaction

app = create_app()
with app.app_context():
    transactions = Transaction.query.all()
    if len(transactions) < 5:
        raise SystemExit("Seed the database before training the model.")
    categories = {value: index for index, value in enumerate(sorted({t.category for t in transactions}))}
    features = np.array([[abs(t.amount), categories[t.category], t.date.weekday()] for t in transactions])
    model = IsolationForest(n_estimators=150, contamination="auto", random_state=42).fit(features)
    output = Path(__file__).with_name("anomaly_model.pkl")
    output.write_bytes(pickle.dumps(model))
    print(f"Saved model to {output}")
