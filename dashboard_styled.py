"""Streamlit front end. No writes to a shared feature repository."""
import json
import os
import streamlit as st
import gemini_feature_store as lab


def main():
    st.set_page_config(page_title="Signal Lab | Fraud research", layout="wide")
    st.markdown("""<style>
    .block-container{max-width:1190px;padding-top:3.5rem}
    h1,h2,h3{letter-spacing:-.035em}
    .mast{background:#102f40;color:white;padding:26px 30px;border-radius:16px;
    margin-bottom:18px}.mast b{color:#79e7cc;letter-spacing:.15em;font-size:12px}
    .mast div{font-size:clamp(24px,3.3vw,39px);font-weight:650;line-height:1.2;
    letter-spacing:-.035em;margin:12px 0}
    </style><div class="mast"><b>SIGNAL LAB &nbsp; / &nbsp; FRAUD RESEARCH</b>
    <div>What could we have seen before the payment?</div>
    Start with a customer call. Test a proposed signal against earlier events.</div>""",
                unsafe_allow_html=True)
    state = st.session_state
    if "queue" not in state:
        state.queue = {}
    left, right = st.columns([4, 6], gap="large")
    with left:
        st.subheader("01   Customer account")
        case = st.selectbox("Synthetic call", [*lab.CASES, "Custom synthetic call"])
        custom = case not in lab.CASES
        if custom:
            st.caption("Fictional data only. Use one Customer: line per statement.")
            upload = st.file_uploader("Optional UTF-8 text · up to 8 KB", type="txt")
            if upload and upload.size > 8192:
                st.error("Choose a smaller file.")
                st.stop()
            try:
                text = (upload.getvalue().decode("utf-8-sig") if upload else
                        st.text_area("Transcript", max_chars=8000, height=140))
            except UnicodeDecodeError:
                st.error("Save the file as UTF-8.")
                st.stop()
            if upload:
                st.text(text)
        else:
            text = lab.CASES[case]
            with st.container(border=True):
                for line in text.splitlines():
                    role, words = line.split(": ", 1)
                    st.caption(role.upper())
                    st.write(words)
        ready = all(os.getenv(k) for k in ("GEMINI_MODEL", "GEMINI_API_KEY"))
        live = False
        if ready and not custom:
            live = st.toggle("Use Gemini for this synthetic case", key="ai_" + case)
            if live:
                st.caption("Sends this built-in sample to Google. API fees may apply.")
        if not live:
            st.caption("Offline · literal cue matching, not a live AI call.")
        feeds = st.multiselect("Data available at authorisation", lab.FEEDS,
                               default=[f for f in lab.FEEDS if f != "Password resets"],
                               key="feeds")
        with st.expander("Existing features · 8"):
            for name, desc in lab.STORE.items():
                st.code(name, language=None)
                st.caption(desc)
        with st.expander("How the replay works"):
            st.write("Sample payment: £850 at minute 0. Negative offsets precede it. "
                     "The card example includes a later event to demonstrate exclusion. "
                     "Each stream is prefiltered to the relevant entity.")
            st.json({f: lab.EVENTS[f] for f in feeds})
            st.caption("A missing feed is not the same as zero events. No call text "
                       "is used in the payment-time calculation.")
    mode = "Offline cues"
    matches = lab.offline(text)
    with right:
        st.subheader("02   Signal review")
        if live:
            cache_key = "response_" + case
            if st.button("Analyse with Gemini", type="primary"):
                state.pop(cache_key, None)
                try:
                    with st.spinner("Checking the synthetic call…"):
                        state[cache_key] = lab.gemini(text)
                except Exception:
                    st.warning("Gemini unavailable or response rejected. Showing offline results.")
            if cache_key in state:
                matches = state[cache_key]
                mode = "Gemini selection"
        st.caption(f"{mode}  ·  {len(matches)} suggestions  ·  Exact feature ID comparison")
        if not matches:
            st.info("Insufficient evidence. Ask which account changes or transactions "
                    "the customer noticed. No feature suggested.")
        for key, quote in matches:
            _, theory, definition, needed = lab.RULES[key]
            status, missing = lab.assess(key, feeds)
            with st.container(border=True):
                st.markdown("**" + theory + "**")
                st.text("“" + quote + "”")
                st.code(key, language=None)
                st.write(definition)
                st.caption("Inputs: " + " + ".join(sorted(needed)))
                if status == "Already catalogued":
                    st.info("Already catalogued. Check whether the current model uses it.")
                if missing:
                    st.warning("Missing feed: " + ", ".join(missing))
                else:
                    value = lab.replay(key, lab.EVENTS)
                    st.write(f"**Sample replay:** {value}  ·  {status}")
                if status == "Ready to test":
                    if st.button("Shortlist for validation", key="add_" + key):
                        state.queue[(case, key)] = dict(
                            case=case, new_feature_name=key, description=definition,
                            required_raw_variables=sorted(needed), example_value=value,
                            method=mode, status="Pending backtest")
                        st.success("Added to the research queue below.")
    st.divider()
    st.subheader("03   Research queue")
    st.caption("Session only. Entries record availability at selection time. "
               "No transcripts in the export. No deployment or performance claims.")
    if state.queue:
        for item, row in list(state.queue.items()):
            a, b = st.columns([5, 1])
            a.write(row["case"] + " · " + row["new_feature_name"])
            if b.button("Remove", key="remove_" + str(item)):
                del state.queue[item]
                st.rerun()
        st.download_button("Download review pack · JSON",
                           json.dumps(list(state.queue.values()), indent=2),
                           "signal_review.json", "application/json")
    else:
        st.caption("Shortlist a testable signal to create a review pack.")
    st.info("Where would this idea stall at your bank: access to events, feature ownership, "
            "or evidence that it reduces losses without blocking genuine payments?")
    st.caption("Synthetic demonstration · Suggestions require analyst review. "
               "Matching a phrase is not proof of fraud.")


if __name__ == "__main__":
    main()
