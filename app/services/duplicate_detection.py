from difflib import SequenceMatcher


def find_duplicate_candidates(transactions):
    candidates = []
    for index, current in enumerate(transactions):
        for other in transactions[index + 1:]:
            same_amount = abs(current.amount - other.amount) <= max(1.0, abs(current.amount) * 0.005)
            close_date = abs((current.date - other.date).days) <= 1
            similar_description = SequenceMatcher(None, current.description.lower(), other.description.lower()).ratio() >= 0.72
            if same_amount and close_date and similar_description:
                candidates.append((current, other))
    return candidates
