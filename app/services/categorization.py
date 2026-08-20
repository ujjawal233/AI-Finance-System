CATEGORY_KEYWORDS = {
    "Food": ("swiggy", "zomato", "restaurant", "cafe", "food", "grocery", "blinkit"),
    "Travel": ("uber", "ola", "flight", "hotel", "travel", "taxi", "airlines"),
    "Shopping": ("amazon", "flipkart", "mall", "shopping", "retail"),
    "Salary": ("salary", "payroll", "wages", "stipend"),
    "Utilities": ("electricity", "water bill", "internet", "utility", "mobile", "airtel"),
    "Rent": ("rent", "lease", "property"),
    "Software": ("aws", "azure", "github", "software", "notion", "zoom", "hosting", "adobe"),
    "Marketing": ("google ads", "meta ads", "marketing", "advertising", "campaign"),
    "Healthcare": ("hospital", "pharmacy", "medical", "doctor", "health"),
    "Entertainment": ("netflix", "spotify", "cinema", "movie", "entertainment"),
    "Transfer": ("transfer", "neft", "imps", "upi transfer"),
}


def categorize(description, transaction_type="Expense"):
    text = (description or "").lower()
    if transaction_type.lower() == "income" and any(k in text for k in ("salary", "payroll", "revenue", "client")):
        return "Salary"
    for category, keywords in CATEGORY_KEYWORDS.items():
        if any(keyword in text for keyword in keywords):
            return category
    return "Other"
