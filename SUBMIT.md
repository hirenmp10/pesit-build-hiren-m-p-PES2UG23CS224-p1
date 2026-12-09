## How to run

Use the Python environment prepared in README.md. From the repository root, run:

```sh
python -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501 --server.headless true --browser.gatherUsageStats false
```

Open <http://127.0.0.1:8501>.

## Assumptions I made

- Three retries means three additional attempts after the initial attempt, for four total. The limit applies across hubs.
- Any delivery closes the shipment. For an unresolved shipment, the latest timestamp determines its outcome and hub. Timestamps share one local time basis. For a tie between distinct rows, the later CSV row wins.
- Identical CSV rows count as one attempt. Outcome case and separators are normalized. A blank hub appears as `Unknown`. Blank or unfamiliar outcomes go to support. A malformed timestamp or shipment ID produces a visible data error.

## One thing the AI got wrong and how I caught it

Candidate confirmation needed. During validation, the assistant gave the CSV parser two `outcome` columns. Its first implementation silently treated a damaged parcel as delivered when the later column said `DELIVERED`. The parser now rejects duplicate headers, and a regression test checks that behavior.

## One bug I hit and how I fixed it

Candidate confirmation needed. An exploratory UI test supplied a hub named `All Hubs` and reproduced two identical dropdown entries. The app now uses a separate value for the unfiltered view and labels the literal hub `All Hubs (hub)`. A UI test verifies that selecting that hub returns only its shipment.

## What I would do with more time

I would use unique attempt IDs to distinguish duplicate imports from separate attempts and work with operations to define how to review contradictory or malformed records.
