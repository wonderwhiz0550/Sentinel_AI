# Signal Lab | From a customer call to a testable fraud signal

Standalone demo edition of https://github.com/wonderwhiz0550/genai\_transcript at 0d0c402.
Extract the folder. Open PowerShell inside fraud\_demo. Use Python 3.12 (tested) or a compatible Python 3.13 installation.

&#x20;   python -m venv .venv
    .\\.venv\\Scripts\\python.exe -m pip install -r requirements.txt
    .\\.venv\\Scripts\\python.exe -m streamlit run dashboard\_styled.py


Only the last command is needed next time. On Linux/macOS replace the Windows Python path with .venv/bin/python.
Run tests with the same virtual environment: python -m unittest -v

## A 90-second conversation

1. Open Unexpected transfer. The call suggests a reset and payee change. The login feature already exists. A new beneficiary alone is observable but a reset sequence requires another feed.
2. Ask: "Could your payments engine see a password reset in real time?" Select Password resets in the data list. The flag becomes 1: reset at -18, payee added at -7, payment at 0 minutes. This is an illustrative event stream, not confirmation of the allegation.
3. Shortlist the sequence. Download the JSON. The next step would be a chronological backtest on labelled transactions, measuring additional fraud value detected at a fixed review capacity and checking customer friction.
4. Show Insufficient evidence. The correct result is no recommendation. Switch to the card case to show two earlier small charges, excluding one outside the window and one in the future.
5. Ask who owns the handoff from customer complaints to model validation today.

## Optional Gemini mode

Offline is deliberate: a literal phrase matcher with five pre-defined hypotheses. It is NOT generative AI. For a trusted presenter session only, set GEMINI\_API\_KEY and GEMINI\_MODEL as environment variables before launch. Use a new restricted key, and a Gemini model ID available to your account supporting JSON output. Do not put keys in source. Toggle Gemini and click Analyse with Gemini. Only built-in fictional samples and candidate definitions go to Google. Requests may cost money. Responses are restricted to known IDs and quotes; analysts must still verify relevance. Invalid responses fall back to clearly labelled offline suggestions. No live API call was made during package tests.

Custom examples stay on the Streamlit server, not necessarily the visitor's device. Use fictional text only. Prefix each line with Customer: and use cues such as new payee, password reset, small payments, new device or failed login. Offline matching does not understand negation. Queue entries are session snapshots; refresh to start over. Custom cases share one queue ID per feature.

## Deployment and changes

Use a separate clean repository or subfolder. Keep all files together. Set dashboard\_styled.py as Streamlit entry point. Link to the hosted app from your website; this is Python, not static HTML. For an open demo keep Gemini disabled, restrict uploads and access appropriately. Do not deploy old notebooks, logs or credentials.

* Both old UI entry points now use one implementation. No required history files, shared CSV writes or transcript logging. catalogue.json preserves the eight original IDs and descriptions without simulated scores.
* gemini\_feature\_store.py replaces placeholder generation with constrained recommendations and executable examples. Input feeds are illustrative, not proof your bank has the data. Matching is by exact ID, not semantic similarity. No production registration, live connection, risk decision or performance estimate.
* Original dashboard\_styled.py lines 241–325 used heuristic scores and random labels for explanatory plots. Those cannot demonstrate detection uplift. The replacement shows event timing, missing inputs and explicit review instead.
* Original unrestricted feature ideation is intentionally narrowed for demos. Keep the original research notebooks separately. This package is not an in-place migration of prior history.

