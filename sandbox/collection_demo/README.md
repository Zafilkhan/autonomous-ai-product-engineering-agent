# Collection dashboard bug sandbox

This is a deliberately small local demonstration fixture, not a production connector.

Run from this directory:
- `python buggy_test.py` — expected to fail, reproducing the known aggregation defect.
- `python verify_fix.py` — expected to pass against the candidate fix in `fixed_app.py`.

The candidate fix assumes both `settled` and `pending` rows count as collections. Confirm actual business semantics before applying any real-world patch. No production data or system is accessed.
