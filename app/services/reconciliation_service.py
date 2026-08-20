from difflib import SequenceMatcher


def match_bank_transactions(internal, bank):
    used = set()
    for bank_item in bank:
        candidates = []
        for item in internal:
            if item.id in used:
                continue
            amount_match = abs(item.amount - bank_item.amount) <= 0.01
            date_match = abs((item.date - bank_item.date).days) <= 1
            description_score = SequenceMatcher(None, item.description.lower(), bank_item.description.lower()).ratio()
            if amount_match and date_match:
                candidates.append((description_score, item))
        if candidates:
            candidates.sort(key=lambda pair: pair[0], reverse=True)
            score, item = candidates[0]
            bank_item.matched = True
            bank_item.matched_transaction_id = item.id
            bank_item.match_status = "Matched" if score >= 0.35 else "Possible Match"
            item.status = "Reconciled" if bank_item.match_status == "Matched" else "Possible Match"
            used.add(item.id)
        else:
            bank_item.match_status = "Unmatched"
    return bank
