"""Run with streamlit run app.py."""

import json
import os
from datetime import datetime, timezone
from urllib.error import HTTPError
import pandas as pd
import streamlit as st
import discovery as d
from experiment import compare, sample

st.set_page_config(page_title="Signal Lab | Feature discovery", layout="centered")
s = st.session_state
s.setdefault("registered", {})
s.setdefault("audit", [])
s.setdefault("step", 1)


def secret(k):
    if os.getenv(k):
        return os.getenv(k)
    try:
        return st.secrets.get(k, "")
    except FileNotFoundError:
        return ""


def go(i):
    s.step = i
    st.rerun()


def restart():
    for k in [
        "proposal",
        "results",
        "failure",
        "decision",
        "notes",
        "reason",
        "source",
        "text",
    ]:
        s.pop(k, None)
    go(1)


def verification():
    f = d.validate(s.proposal, s.text, s.registered)
    return f


def evidence():
    st.caption("CUSTOMER EVIDENCE")
    st.text("“" + s.proposal["quote"] + "”")
    st.caption("HYPOTHESIS • NOT A FRAUD DETERMINATION")
    st.text(s.proposal["hypothesis"])


with st.sidebar:
    st.title("Demo feature store")
    st.caption("Session only · download before closing.")
    if s.step == 1 and not s.audit and not s.registered:
        with st.expander("Restore approved definitions"):
            upload = st.file_uploader(
                "Previous store JSON · definitions only", type="json"
            )
            if st.button("Restore store", disabled=not upload):
                try:
                    if upload.size > 500000:
                        raise ValueError()
                    s.registered = d.restore(json.loads(upload.getvalue()))
                except (ValueError, TypeError, KeyError, RecursionError):
                    st.error(
                        "Use an exported JSON with 1–50 valid approved definitions."
                    )
                else:
                    st.rerun()
    for k, v in s.registered.items():
        st.success(k)
        st.caption(d.describe(v))
    with st.expander("Original catalogue · 8"):
        for k, v in d.STORE.items():
            st.code(k, language=None)
            st.caption(v)
    st.download_button(
        "Export store & decisions",
        json.dumps(
            {"original": d.STORE, "registered": s.registered, "decisions": s.audit},
            indent=2,
        ),
        "feature_store.json",
        "application/json",
    )
    if st.button("Start another call"):
        restart()
    if st.button("Reset demo & clear decisions"):
        s.clear()
        st.rerun()

st.markdown(
    """<style>.block-container{padding-top:3.5rem} h1,h2,h3{letter-spacing:-.035em}
.banner{background:#102e42;color:#90e4d5;padding:19px 24px;border-radius:12px;letter-spacing:.13em;font-size:12px;font-weight:650}
.banner div{color:white;font-size:27px;line-height:1.25;letter-spacing:-.03em;margin-top:7px}</style>
<div class="banner">SIGNAL LAB &nbsp; / &nbsp; SYNTHETIC CARD FRAUD
<div>From a customer call to a model feature</div></div>""",
    unsafe_allow_html=True,
)
steps = [
    "Read the call",
    "Review the proposal",
    "Verify the inputs",
    "Compare models",
    "Decide",
]
st.progress(s.step / 5)
st.caption(
    "   →   ".join(
        [f"**{i}. {t}**" if i == s.step else t for i, t in enumerate(steps, 1)]
    )
)
if s.step > 1:
    st.caption(s.case_id + "   /   " + s.source)
if s.step == 1:
    st.subheader("What did the customer notice?")
    case = st.selectbox("Choose a fictional call", [*d.CALLS, "Custom synthetic call"])
    key, model = secret("GEMINI_API_KEY"), secret("GEMINI_MODEL")
    configured = bool(key and model)
    if case in d.CALLS:
        call = d.CALLS[case]
        with st.container(border=True):
            for line in call.splitlines():
                role, words = line.split(": ", 1)
                st.text(role + ": " + words)
    else:
        call = st.text_area(
            "Fictional text only. Prefix each customer line with Customer:",
            max_chars=5000,
        )
    live = configured and (case not in d.CALLS or st.toggle("Live Gemini", value=True))
    if live:
        ok = st.checkbox(
            "Send this synthetic call and catalogue to Google Gemini. API charges may apply."
        )
    elif case not in d.CALLS:
        st.warning("Configure Gemini to analyse a custom fictional transcript.")
        st.stop()
    else:
        st.info(
            "Rehearsal mode · an authored proposal, not a live LLM response. The checks, model training and SHAP are real."
        )
        ok = True
    if st.button(
        "Ask Gemini for a feature" if live else "Reveal sample proposal",
        type="primary",
        disabled=not ok or not call.strip(),
    ):
        try:
            with st.spinner("Preparing proposal…"):
                p = (
                    d.propose(call, key, model, s.registered)
                    if live
                    else d.example(case)
                )
        except HTTPError as e:
            st.error(
                f"Gemini returned HTTP {e.code}. Check the model, access and quota. No proposal was substituted."
            )
        except Exception:
            st.error(
                "No usable Gemini response. Check connectivity or retry. No proposal was substituted."
            )
        else:
            if p == {}:
                st.warning("No supported pattern found. Try another example.")
            else:
                s.proposal = p
                s.text = call
                s.case_id = case
                s.source = ("Gemini · " + model) if live else "Authored rehearsal"
                go(2)
elif s.step == 2:
    st.subheader("Which signal might be missing?")
    try:
        verification()
    except (ValueError, TypeError) as e:
        st.error("Proposal blocked: " + str(e))
        with st.expander("Returned structure"):
            st.json(s.proposal)
        if st.button("Return to calls"):
            restart()
        st.stop()
    evidence()
    st.success(d.describe(s.proposal["formula"]))
    st.code(s.proposal["name"], language=None)
    st.caption(
        "One card at a time. The current transaction is excluded from the history."
    )
    if st.button("Check data & catalogue", type="primary"):
        go(3)
elif s.step == 3:
    st.subheader("Can we compute it before authorisation?")
    f = verification()
    st.success(d.describe(f))
    st.write("**Required and available**")
    st.code("  ·  ".join(d.inputs(f)), language=None, wrap_lines=True)
    st.write("**Catalogue check** · No matching ID or known formula.")
    st.caption(
        "All eight original IDs checked. Formula checks cover two reproducible original definitions and session additions. Review similar meanings manually."
    )
    if s.case_id == "Northlane":
        st.info(
            "Rejected alternative: device age. No registration timestamp or device ID exists in the schema."
        )
    demo = sample(s.case_id, f)
    if demo:
        rows, value = demo
        with st.expander("Show the maths · fictional card history", expanded=True):
            st.caption(
                "Only the listed rows are assumed. Last row = current payment. Codes and flags are illustrative."
            )
            st.dataframe(rows, hide_index=True)
            st.metric("Calculated feature value", f"{value:g}")
    with st.expander("Available raw fields"):
        st.write(", ".join(sorted(d.RAW)))
        st.caption(
            "Date and time combine into a timestamp. Each history is already partitioned by card."
        )
    k = st.select_slider(
        "Alerts investigators can review", options=[50, 100, 150, 200], value=100
    )
    if st.button("Train & compare both models", type="primary"):
        try:
            with st.spinner("Training two models and calculating SHAP…"):
                s.results = compare(s.proposal["name"], f, s.registered, k)
                s.budget = k
        except ValueError as e:
            st.error(str(e))
        else:
            go(4)
else:
    a, b, total, vals = s.results
    k = s.budget
    before, after = len(a["hits"]), len(b["hits"])
    gained = b["hits"] - a["hits"]
    lost = a["hits"] - b["hits"]
    name = s.proposal["name"]
    st.subheader(
        "What changed at the same alert volume?"
        if s.step == 4
        else "Should we register this feature?"
    )
    st.write(d.describe(s.proposal["formula"]))
    st.caption(
        f"Synthetic holdout · 1,500 later payments · {total} frauds · {k} alerts per model"
    )
    c1, c2, c3 = st.columns(3)
    c1.metric("Frauds before", before)
    c2.metric("Frauds after", after)
    c3.metric("Net change", f"{after - before:+d}")
    st.write(f"**{len(gained)} newly caught · {len(lost)} no longer caught**")
    st.warning(
        "The simulator deliberately includes both scam patterns. This is a workflow test, not an estimate of bank performance."
    )
    if s.step == 4:
        st.dataframe(
            pd.DataFrame(
                {
                    "Metric": [
                        "False alerts",
                        "Precision",
                        "Recall",
                        "Average precision",
                    ],
                    **{
                        title: [
                            str(k - hits),
                            f"{hits / k:.1%}",
                            f"{hits / total:.1%}",
                            f"{m['ap']:.3f}",
                        ]
                        for title, hits, m in [
                            ("Before", before, a),
                            ("After", after, b),
                        ]
                    },
                }
            ),
            hide_index=True,
        )
        st.subheader("What influenced the scores?")
        importance = pd.DataFrame(
            {
                label: m["effects"].abs().mean()
                for label, m in [("Before", a), ("After", b)]
            }
        ).fillna(0)
        st.caption(
            "Mean absolute SHAP · log-odds. The new feature was absent before. Importance is not evidence of uplift."
        )
        st.bar_chart(
            importance.sort_values("After"),
            horizontal=True,
            stack=False,
            color=["#88A6BA", "#008477"],
        )
        with st.expander("Explain one payment · signed SHAP", expanded=True):
            idx = (
                min(gained) if gained else int(abs(b["scores"] - a["scores"]).argmax())
            )
            st.caption(
                ("Newly caught fraud" if gained else "Largest score movement")
                + f" · holdout row {idx + 1} · feature value {vals[idx]:g}"
            )
            st.write(f"Model score: {a['scores'][idx]:.1%} → {b['scores'][idx]:.1%}")
            st.dataframe(
                pd.DataFrame(
                    {
                        label: m["effects"].iloc[idx]
                        for label, m in [("Before", a), ("After", b)]
                    }
                ).round(4)
            )
            st.caption(
                "Positive contributions raise the score relative to each model’s baseline. Blank means the feature was absent."
            )
        with st.expander("Experiment design"):
            st.write(
                "Both logistic models train on the same 4,500 earlier cards. Baseline: amount, online and secure flags, seven-day category count, twelve-hour secure count and previously accepted features. After adds just this candidate. No transcript enters scoring."
            )
        if st.button("Review analyst decision", type="primary"):
            go(5)
    else:
        st.code(name, language=None)
        if "decision" not in s:
            st.caption(
                "Registration adds the definition to this session’s store, not to a production model."
            )
            note = st.text_input("Reason for the decision", max_chars=250)
            c1, c2 = st.columns(2)
            approve = c1.button(
                "Add to demo store", type="primary", disabled=not note.strip()
            )
            reject = c2.button("Reject feature", disabled=not note.strip())
            if approve or reject:
                f = verification()
                if approve:
                    s.registered[name] = f
                s.decision = "Registered" if approve else "Rejected"
                s.audit.append(
                    dict(
                        timestamp=datetime.now(timezone.utc).isoformat(),
                        case=s.case_id,
                        source=s.source,
                        name=name,
                        formula=f,
                        inputs=d.inputs(f),
                        decision=s.decision,
                        reason=note,
                        alerts=k,
                        before=before,
                        after=after,
                        new=len(gained),
                        lost=len(lost),
                        total_frauds=total,
                        mean_abs_shap_after=float(b["effects"][name].abs().mean()),
                    )
                )
                st.rerun()
        else:
            st.success(s.decision + " · " + name)
            st.download_button(
                "Download updated store & audit",
                json.dumps(
                    {
                        "original": d.STORE,
                        "registered": s.registered,
                        "decisions": s.audit,
                    },
                    indent=2,
                ),
                "feature_store.json",
                "application/json",
            )
            if st.button("Try another transcript"):
                restart()
if 1 < s.step and "decision" not in s:
    if st.button("← Back"):
        go(s.step - 1)
