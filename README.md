# Failed Delivery Triage

A small Streamlit app for the Shadowfax P1 exercise. It reads the supplied CSV, shows one decision per unresolved shipment, and filters by the hub on that shipment's latest attempt.

## Install

Run the commands from the repository root, the folder containing `app.py` and
`requirements.txt`. Python 3.10 is the minimum. Use 64-bit Python 3.12 for the
tested setup, especially if pip cannot find a dependency wheel.

### Windows PowerShell

Use 64-bit CPython 3.12 for the pinned Windows setup. The commands use the
virtual environment's Python directly, so PowerShell does not need to run an
activation script.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -c "import numpy, pandas, pyarrow; print(numpy.__version__, pandas.__version__, pyarrow.__version__)"
```

The import check should print `2.5.3 2.2.3 26.0.1`. If `py` is unavailable,
check that `python --version` reports Python 3.12, then use
`python -m venv .venv`.

### macOS and Linux

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
```

## Run

Run the app in Windows PowerShell with this command.

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

On macOS and Linux, activate the virtual environment and run this command.

```sh
python -m streamlit run app.py
```

Keep the terminal running and open <http://127.0.0.1:8501> in your browser.
Press **Ctrl+C** in the server terminal to stop it.

### Windows troubleshooting

| Symptom | What to check |
| --- | --- |
| `py` and `python` are unavailable, or `python` opens the Microsoft Store | Install 64-bit Python 3.12 from [python.org](https://www.python.org/downloads/windows/), then reopen PowerShell. Check `py -3.12 --version`. |
| PowerShell blocks `Activate.ps1` | Use `.\.venv\Scripts\python.exe` as shown above. Activation and execution-policy changes are unnecessary. |
| `No module named streamlit` or `streamlit` is unrecognized | Install with `.\.venv\Scripts\python.exe -m pip install -r requirements.txt` and launch with `-m streamlit` using the same interpreter. |
| Pip reports no compatible distribution or tries to build PyArrow | Check `.\.venv\Scripts\python.exe --version` and upgrade pip as shown above. If the interpreter is unsupported or 32-bit, create a new virtual environment with 64-bit Python 3.12. |
| Pandas or PyArrow fails to import | Reinstall from `requirements.txt` in a fresh Python 3.12 virtual environment, then repeat the import check. |
| Streamlit cannot find `app.py` or reports a missing CSV | Run from the repository root and check that `app.py` and `p1_delivery_attempts.csv` are both present. |
| Port `8501` is in use | Stop the earlier app with **Ctrl+C** in its terminal, or append `--server.port 8502` to the launch command and open <http://127.0.0.1:8502>. |
| The browser cannot connect | Check that the server is still running and use the exact URL printed in its terminal. |

### ASGI error when loading static assets

Streamlit 1.58.0's gzip middleware can send a PNG response body before its
headers with Starlette 1.8 or later. The Starlette 1.7.0 pin fixes the
reproduced error on Linux while keeping HTTP gzip enabled.

Stop the running server with **Ctrl+C**, then apply the updated requirements
from the repository root in PowerShell.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m streamlit run app.py
```

In a second PowerShell window, request both files with gzip negotiation.

```powershell
curl.exe --fail --silent --show-error --compressed --dump-header - --output NUL http://127.0.0.1:8501/index.html
curl.exe --fail --silent --show-error --compressed --dump-header - --output NUL http://127.0.0.1:8501/favicon.png
```

Both requests should return HTTP 200. The HTML should include
`Content-Encoding: gzip`. The PNG is already compressed, so it should return
without a gzip encoding header. Check that neither request produces an ASGI
exception in the Streamlit terminal.

## How decisions work

- Any delivered attempt closes the shipment. The latest attempt supplies the displayed hub and outcome for each remaining shipment.
- Damage goes to support, refusal goes back to the seller, and an unrecognized outcome goes to support for review.
- Customer-unreachable and address-issue outcomes are retried tomorrow through the third total attempt. At the fourth total attempt or later, they go back to the seller.

`triage.py` reads the repository's CSV using the Python standard library and applies these rules. `app.py` renders the results. [SUBMIT.md](SUBMIT.md) records the data assumptions.

## Test

```sh
python -m unittest discover -s tests -v
```

On Windows PowerShell, run `.\.venv\Scripts\python.exe -m unittest discover -s tests -v`.

The suite checks policy boundaries, CSV quality cases, the supplied dataset, and the Streamlit hub dropdown.
