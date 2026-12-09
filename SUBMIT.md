## How to run

Use the virtual environment's Python as `python`. From the repository root, run:

```sh
python -m streamlit run app.py
```

Open <http://127.0.0.1:8501>. See [README.md](README.md) for Windows setup.

## Assumptions I made

- Three retries means three additional attempts after the initial attempt, for four total. The limit applies across hubs.
- Any delivery closes the shipment. For an unresolved shipment, the latest timestamp determines its outcome and hub. Timestamps share one local time basis. For a tie between distinct rows, the later CSV row wins.
- Identical CSV rows count as one attempt. Outcome case and separators are normalized. A blank hub appears as `Unknown`. Blank or unfamiliar outcomes go to support. An invalid timestamp or missing shipment ID produces a visible data error.

## One thing the AI got wrong and how I caught it

During Windows troubleshooting, ChatGPT recommended downgrading NumPy to 1.26.4 alongside Pandas 2.2.3. Although Pandas subsequently imported successfully, this introduced a compatibility conflict with PyArrow. I caught the problem by running the application locally and inspecting the terminal errors. Restoring NumPy 2.5.3 resolved the import conflict, and I verified the result through dependency imports and manual browser testing.

## One bug I hit and how I fixed it

On Windows, the app launched, but Pandas failed to import and the shipment table did not render. I installed Pandas 2.2.3 and initially downgraded NumPy to 1.26.4. That introduced a PyArrow compatibility conflict. I restored NumPy 2.5.3 and verified that NumPy, Pandas, and PyArrow all imported successfully.

I restarted Streamlit and manually verified all four hub filters and the 25 unresolved shipments. The table showed 13 to retry tomorrow, 3 to return to seller, and 9 to escalate to support.

## What I would do with more time

I would use unique attempt IDs to distinguish duplicate imports from separate attempts and work with operations to define how to review contradictory or malformed records.
