import numpy as np
from sklearn.ensemble import IsolationForest


def score_transactions(transactions):
    if not transactions:
        return []
    amounts = np.array([abs(float(t.amount)) for t in transactions], dtype=float)
    categories = {category: index for index, category in enumerate(sorted({t.category for t in transactions}))}
    features = np.array([
        [amount, categories[t.category], t.date.weekday(), 1 if t.transaction_type.lower() == "income" else 0]
        for amount, t in zip(amounts, transactions)
    ])
    if len(transactions) < 5 or len(set(amounts)) < 2:
        raw_scores = np.zeros(len(transactions))
        flags = np.zeros(len(transactions), dtype=bool)
    else:
        model = IsolationForest(n_estimators=150, contamination="auto", random_state=42)
        model.fit(features)
        raw_scores = -model.decision_function(features)
        flags = model.predict(features) == -1
    category_stats = {}
    for transaction in transactions:
        category_stats.setdefault(transaction.category, []).append(abs(transaction.amount))
    for transaction, score, flag in zip(transactions, raw_scores, flags):
        values = category_stats[transaction.category]
        average = sum(values) / len(values)
        deviation = abs(transaction.amount) / average if average else 0
        transaction.anomaly_score = round(float(score), 4)
        transaction.is_anomaly = bool(flag or deviation >= 3.0)
        if deviation >= 3.0:
            transaction.anomaly_reason = "Amount is significantly higher than the category average."
        elif flag:
            transaction.anomaly_reason = "Isolation Forest identified an unusual transaction pattern."
        else:
            transaction.anomaly_reason = ""
    return transactions
