from fixed_app import calculate_collection

rows = [{"amount": 100, "status": "settled"}, {"amount": 50, "status": "pending"}]
assert calculate_collection(rows) == 150
print("CANDIDATE FIX VERIFIED: total=150")
