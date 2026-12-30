# Signal Lab | Call-to-feature research
Standalone GitHub + Streamlit demo, Python 3.12. Uses eight original catalogue entries from wonderwhiz0550/genai_transcript (0d0c402); no old checkpoints, keys, output files or notebook setup needed.

## First run: no key
Unzip. Open PowerShell in the folder containing app.py. Use Python 3.12.

    py -3.12 -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    .\.venv\Scripts\python.exe -m streamlit run app.py

On macOS/Linux: python3.12 -m venv .venv, then use .venv/bin/python for the last two commands.
For tests use the same interpreter with -m unittest -v. The initial SHAP import can take time.

## GitHub → Streamlit Community Cloud
1. Create a clean GitHub repository. Put the CONTENTS of this folder at its root, including samples/, catalogue.json, .streamlit/config.toml and .gitignore. Never add secrets.toml, your virtual environment or the parent repo's notebooks.
2. At https://share.streamlit.io create an app from that repository. Pick your branch, app.py as entry point and Python 3.12 in Advanced settings. Deploy without secrets for a public rehearsal.
3. For a private live demonstration, restrict access first. In Streamlit's Secrets settings paste the following with real values, then save and restart. Locally the same two lines go into .streamlit/secrets.toml. Use a fresh restricted key, not a key previously committed to GitHub.

    GEMINI_API_KEY = "replace_with_private_key"
    GEMINI_MODEL = "replace_with_available_Gemini_model_ID"

Use a bare model ID from your Google account supporting generateContent JSON output, without models/ prefix. Both values required. Never put a key into chat, source or a browser form. An accessible live app can incur charges on each request. Use a private deployment, quotas and synthetic data only. Live mode sends the selected call and catalogue to Google after confirmation. Provider terms, data handling and charges apply. Custom fictional calls require Gemini. No automatic substitution on API errors. Live HTTP behaviour was tested with a mock, not paid credentials.
Deployment guide: https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy

## Two-minute walkthrough
Keep 100 alerts and use authored rehearsal for reproducibility. Live proposals may differ.
1. Northlane. What was visible before £486.20? Show the caller's quote, then check the proposed count. Device age is an illustrative non-computable alternative, not another model result. Open Show the maths: two earlier online charges under £5 at the same merchant in ten minutes. Never count the current payment.
2. Compare the models. Before: 42 of 106 frauds. After: 41. Five new catches, six lost. Open signed SHAP for one change. Reject this version with a note: "No net gain at fixed review capacity." An explanation is not evidence of improvement.
3. Try another transcript → Lisbon. Three distinct earlier online merchants in 15 minutes. With no prior approvals the same baseline catches 42, augmented catches 49. Ask whether seven additional synthetic catches justify further testing. Register for research only or reject. Download the store.
4. Repeat an accepted sample: duplicate registration is blocked. Open the sidebar for the catalogue. In a clean session restore the downloaded JSON to reuse approved definitions. Historical notes stay in the original export. No central database or GitHub writes.
5. Ask the banker: "How does a pattern noticed on a customer call reach your model team today?"

## What is real and what is simulated?
- discovery.py: Gemini composes one declarative feature from bounded aggregates, scopes, time windows and filters. Strict input equality, quote containment, allowed ranges, ID and formula checks. No generated Python or SQL is executed. The two rehearsal examples are hand-authored, not cached LLM responses. Quotes are verified for presence, not meaning. Unsupported proposals stop; no invented field is silently dropped.
- catalogue.json holds eight names/descriptions. All eight names are checked. Only two have directly reproducible formulas here (matching category over seven days, secure count over 12 hours). Other aliases need manual review. Additional accepted definitions become part of subsequent baselines. Equal training vectors are blocked against model columns.
- experiment.py: Each row represents one card, with 14 earlier observations and one current authorisation. No card ID is inferred. Dates and times combine as one timestamp. Only events in [t-window,t) enter the aggregate. Amounts are GBP. Category codes and secure flags are illustrative. The two call ledgers are separate from the experiment. A custom call does not import its own dataset.
- Fixed seed 732, fraud-enriched simulation. Hidden behaviour influences both transaction patterns and fraud probabilities. The simulator deliberately includes these patterns; the sample is not real-world evidence. Compare logistic regression on 4,500 earlier cards and 1,500 later cards with a 30-day gap. Identical rows, budget and training-only scaling. The baseline also uses current amount, online and secure flags. SHAP LinearExplainer uses the first 100 training rows as independent background; additivity is checked against log-odds. Global importance is mean absolute SHAP. Local values explain a newly caught case or largest score change.
- Avoid repeated holdout tuning. Real adoption requires governed point-in-time data, label maturity, independent out-of-time confirmation, subgroup checks, operational cost analysis and formal approval. No authentication, production deployment or durable shared audit trail is provided by this prototype.
