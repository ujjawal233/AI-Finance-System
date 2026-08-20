from collections import defaultdict
from datetime import date


def generate_insights(transactions, bank_transactions):
    insights = []
    expenses = [t for t in transactions if t.transaction_type.lower() == "expense"]
    income = sum(t.amount for t in transactions if t.transaction_type.lower() == "income")
    expense_total = sum(t.amount for t in expenses)
    if expense_total and income < expense_total:
        insights.append(("warning", "Cash flow is negative", f"Expenses of {expense_total:,.2f} exceed income of {income:,.2f} in the selected data."))
    elif transactions:
        insights.append(("success", "Positive cash flow", f"Income exceeds expenses by {(income - expense_total):,.2f}."))
    grouped = defaultdict(float)
    for item in expenses:
        grouped[item.category] += item.amount
    if grouped:
        category, amount = max(grouped.items(), key=lambda pair: pair[1])
        insights.append(("info", f"{category} is the largest expense", f"This category accounts for {amount:,.2f} across the loaded transactions."))
    anomalies = [t for t in transactions if t.is_anomaly]
    if anomalies:
        insights.append(("danger", "Potential anomalies need review", f"{len(anomalies)} transactions were flagged by the local anomaly model or category rules."))
    total_bank = len(bank_transactions)
    matched = sum(1 for item in bank_transactions if item.matched)
    if total_bank and matched / total_bank < 0.95:
        insights.append(("warning", "Reconciliation rate is below 95%", f"{matched} of {total_bank} bank transactions are currently matched."))
    return insights
