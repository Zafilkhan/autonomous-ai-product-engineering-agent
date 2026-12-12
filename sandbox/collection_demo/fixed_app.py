def calculate_collection(transactions):
    # Candidate fix: include every valid collection record; real business rules
    # should define which statuses count before production use.
    return sum(float(x["amount"]) for x in transactions if x.get("status") in {"settled", "pending"})
