import os,sys,json
sys.path.insert(0,os.path.dirname(os.path.dirname(__file__)))
from agent.core import classify
cases=json.load(open(os.path.join(os.path.dirname(__file__),"evaluation_cases.json"),encoding="utf-8"))
results=[]
for c in cases:
    actual=classify(c["input"])["category"]
    results.append((c["id"],c["expected"],actual,actual==c["expected"],c["input"]))
for row in results:
    print(f"{row[0]} expected={row[1]} actual={row[2]} {'PASS' if row[3] else 'FAIL'} :: {row[4]}")
print(f"RESULT: {sum(x[3] for x in results)}/{len(results)}")
raise SystemExit(0 if all(x[3] for x in results) else 1)
