# Evaluation results

Executed in the build environment using the deterministic classifier and the 20 labelled cases in `tests/evaluation_cases.json`.

```text
EVAL-01 expected=bug actual=bug PASS :: The collection dashboard is showing incorrect numbers.
EVAL-02 expected=bug actual=bug PASS :: The login page crashes with an error.
EVAL-03 expected=bug actual=bug PASS :: Customers are not receiving WhatsApp messages.
EVAL-04 expected=bug actual=bug PASS :: The dialer is very slow.
EVAL-05 expected=bug actual=bug PASS :: The payment report shows duplicate transactions.
EVAL-06 expected=feature actual=feature PASS :: Add an Excel export option.
EVAL-07 expected=feature actual=feature PASS :: We need an option to download reports.
EVAL-08 expected=feature actual=feature PASS :: Build a customer reminder workflow.
EVAL-09 expected=feature actual=feature PASS :: Introduce a monthly report download.
EVAL-10 expected=feature actual=feature PASS :: Add a bulk upload feature.
EVAL-11 expected=enhancement actual=enhancement PASS :: Improve agent productivity.
EVAL-12 expected=enhancement actual=enhancement PASS :: Make dashboard loading faster.
EVAL-13 expected=enhancement actual=enhancement PASS :: Optimize search performance.
EVAL-14 expected=enhancement actual=enhancement PASS :: Enhance the existing call summary.
EVAL-15 expected=configuration actual=configuration PASS :: The system blocks calls after 7 PM due to policy.
EVAL-16 expected=configuration actual=configuration PASS :: Agents cannot access calling permissions.
EVAL-17 expected=configuration actual=configuration PASS :: Calling is disabled outside approved hours.
EVAL-18 expected=duplicate actual=duplicate PASS :: This is already reported in ticket ENG-100.
EVAL-19 expected=duplicate actual=duplicate PASS :: Duplicate of the existing WhatsApp issue.
EVAL-20 expected=needs_clarification actual=needs_clarification PASS :: Please investigate this problem.
RESULT: 20/20
```

Automated workflow tests: `12 passed` (pytest). Python compilation: passed. Synthetic sandbox: known-bug reproduction failed as expected; candidate-fix verification passed. These are local demo tests, not independent production-quality or real-company integration validation.
