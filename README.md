# Failed Delivery Triage

A small Streamlit app for the Shadowfax P1 exercise. It reads the supplied CSV, shows one decision per unresolved shipment, and filters by the hub on that shipment's latest attempt.

## Install

From the repository root, use Python 3.10 or newer. The app was tested with Python 3.12.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
```

## Run

```sh
python -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501 --server.headless true --browser.gatherUsageStats false
```

Open <http://127.0.0.1:8501>.

## How decisions work

- Any delivered attempt closes the shipment. The latest attempt supplies the displayed hub and outcome for each remaining shipment.
- Damage goes to support, refusal goes back to the seller, and an unrecognized outcome goes to support for review.
- Customer-unreachable and address-issue outcomes are retried tomorrow through the third total attempt. At the fourth total attempt or later, they go back to the seller.

`triage.py` reads the repository's CSV using the Python standard library and applies these rules. `app.py` renders the results. [SUBMIT.md](SUBMIT.md) records the data assumptions.

## Test

```sh
python -m unittest discover -s tests -v
```

The suite checks policy boundaries, CSV quality cases, the supplied dataset, and the Streamlit hub dropdown.
