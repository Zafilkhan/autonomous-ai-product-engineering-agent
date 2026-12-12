from app import calculate_collection

rows = [{"amount": 100, "status": "settled"}, {"amount": 50, "status": "pending"}]
actual = calculate_collection(rows)
expected = 150
print(f"BUG DEMO: expected={expected}, actual={actual}")
assert actual == expected, "Known bug reproduced: pending collection is omitted"
