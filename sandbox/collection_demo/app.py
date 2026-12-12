def calculate_collection(transactions):
    # Intentionally defective: excludes pending-but-collected transactions.
    return sum(x["amount"] for x in transactions if x.get("status") == "settled")
