import pandas as pd

REQUIRED_COLUMNS = {"transaction_id", "date", "description", "amount", "transaction_type", "payment_method"}


def read_transaction_csv(file):
    frame = pd.read_csv(file)
    missing = REQUIRED_COLUMNS - set(frame.columns)
    if missing:
        raise ValueError(f"Missing required columns: {', '.join(sorted(missing))}")
    if frame[list(REQUIRED_COLUMNS)].isnull().any().any():
        raise ValueError("Required columns cannot contain blank values.")
    frame["date"] = pd.to_datetime(frame["date"], errors="coerce")
    if frame["date"].isnull().any():
        raise ValueError("One or more dates are invalid. Use YYYY-MM-DD.")
    frame["amount"] = pd.to_numeric(frame["amount"], errors="coerce")
    if frame["amount"].isnull().any() or (frame["amount"] < 0).any():
        raise ValueError("Amounts must be non-negative numbers.")
    if frame["transaction_id"].duplicated().any():
        raise ValueError("Duplicate transaction IDs found in the uploaded file.")
    return frame
