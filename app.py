import json
import os
import streamlit as st
from datetime import datetime

st.set_page_config(page_title="Buying Signal Monitor", page_icon="📡", layout="wide")

SAMPLE_PATH = os.path.join(os.path.dirname(__file__), "sample_data", "sample_signals.json")

SOURCE_ICONS = {
    "SEC EDGAR": "🏛️",
    "Job Board": "💼",
    "News Feed": "📰",
}

SIGNAL_COLORS = {
    "8-K Filing": "#e74c3c",
    "DEF 14A Proxy": "#8e44ad",
    "10-Q Filing": "#2980b9",
    "Hiring Signal": "#27ae60",
    "Press Release": "#e67e22",
    "Acquisition": "#c0392b",
    "Leadership Change": "#16a085",
}


def _mock_score_signals(signals: list[dict]) -> list[dict]:
    scores = {
        "sig_001": {"score": 8.7, "intent": "Technology Modernization", "urgency": "High", "action": "Outreach within 48hrs — capital allocated, Q3 deadline", "confidence": "High"},
        "sig_002": {"score": 9.1, "intent": "Sales Operations Scaling", "urgency": "Very High", "action": "Contact VP hiring manager — transformation mandate is live", "confidence": "High"},
        "sig_003": {"score": 8.4, "intent": "GTM Expansion", "urgency": "High", "action": "SDR build-out = outbound tooling budget imminent", "confidence": "High"},
        "sig_004": {"score": 7.2, "intent": "Vendor Evaluation", "urgency": "Medium", "action": "Get on vendor shortlist before Q3 RFP closes", "confidence": "Medium"},
        "sig_005": {"score": 9.3, "intent": "Intent Data Platform Purchase", "urgency": "Very High", "action": "Job description explicitly calls out your product category", "confidence": "Very High"},
        "sig_006": {"score": 6.8, "intent": "Post-Merger Integration", "urgency": "Medium", "action": "Integration chaos = process gap — good timing for outreach", "confidence": "Medium"},
        "sig_007": {"score": 7.9, "intent": "Outbound Tooling Investment", "urgency": "High", "action": "10-Q explicitly mentions automated lead qualification", "confidence": "High"},
        "sig_008": {"score": 8.9, "intent": "GTM Strategy Overhaul", "urgency": "Very High", "action": "New CRO from signal-based background — immediate opportunity", "confidence": "High"},
    }
    result = []
    for sig in signals:
        scored = dict(sig)
        s = scores.get(sig["id"], {"score": 5.0, "intent": "General Interest", "urgency": "Low", "action": "Monitor for follow-up signals", "confidence": "Low"})
        scored.update(s)
        result.append(scored)
    return sorted(result, key=lambda x: x["score"], reverse=True)


def _score_with_claude(signals: list[dict], api_key: str) -> list[dict]:
    try:
        import anthropic
        client = anthropic.Anthropic(api_key=api_key)
        result = []
        for sig in signals:
            prompt = f"""You are a B2B sales intelligence analyst. Score this buying signal for outbound relevance.

Signal:
Company: {sig['company']}
Source: {sig['source']} ({sig['signal_type']})
Text: {sig['raw_text']}

Return ONLY valid JSON (no markdown):
{{
  "score": <float 1-10>,
  "intent": "<buying intent category in 3-5 words>",
  "urgency": "<Low|Medium|High|Very High>",
  "action": "<specific recommended outreach action in 1 sentence>",
  "confidence": "<Low|Medium|High|Very High>"
}}"""
            response = client.messages.create(
                model="claude-haiku-4-5-20251001",
                max_tokens=256,
                messages=[{"role": "user", "content": prompt}]
            )
            scored = dict(sig)
            try:
                scored.update(json.loads(response.content[0].text))
            except Exception:
                scored.update({"score": 5.0, "intent": "Parse error", "urgency": "Low", "action": "Review manually", "confidence": "Low"})
            result.append(scored)
        return sorted(result, key=lambda x: x["score"], reverse=True)
    except Exception:
        return _mock_score_signals(signals)


def load_signals() -> list[dict]:
    with open(SAMPLE_PATH) as f:
        return json.load(f)


def urgency_badge(urgency: str) -> str:
    colors = {"Very High": "🔴", "High": "🟠", "Medium": "🟡", "Low": "🟢"}
    return colors.get(urgency, "⚪")


def main():
    st.title("📡 Buying Signal Monitor")
    st.caption("Watches public buying signals, scores them with LLM, routes alerts to sales team")

    with st.sidebar:
        st.header("Configuration")
        api_key = st.text_input("Anthropic API Key (optional)", type="password",
                                help="Leave blank to use pre-scored demo data")
        st.divider()
        st.header("Signal Sources")
        show_edgar = st.checkbox("SEC EDGAR Filings", value=True)
        show_jobs = st.checkbox("Job Board Signals", value=True)
        show_news = st.checkbox("News & PR Feeds", value=True)
        st.divider()
        st.header("Score Filter")
        min_score = st.slider("Minimum Score", 1.0, 10.0, 6.0, 0.5)
        st.divider()
        st.markdown("**Stack:** Python worker · DeepInfra/Claude · Postgres · Slack")
        st.markdown("**Runs on:** DigitalOcean (Docker/systemd)")

    signals = load_signals()

    source_filter = []
    if show_edgar:
        source_filter.append("SEC EDGAR")
    if show_jobs:
        source_filter.append("Job Board")
    if show_news:
        source_filter.append("News Feed")

    signals = [s for s in signals if s["source"] in source_filter]

    with st.spinner("Scoring signals..." if api_key else "Loading pre-scored signals..."):
        if api_key:
            scored = _score_with_claude(signals, api_key)
        else:
            scored = _mock_score_signals(signals)

    scored = [s for s in scored if s["score"] >= min_score]

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Signals Detected", len(load_signals()))
    col2.metric("Above Threshold", len(scored))
    very_high = sum(1 for s in scored if s.get("urgency") in ("Very High", "High"))
    col3.metric("High / Very High Urgency", very_high)
    col4.metric("Avg Score", f"{sum(s['score'] for s in scored) / len(scored):.1f}" if scored else "—")

    st.divider()

    if not scored:
        st.info("No signals above threshold. Lower the minimum score or enable more sources.")
        return

    st.subheader(f"Top Signals ({len(scored)} matched)")

    for sig in scored:
        score = sig["score"]
        bar_color = "#e74c3c" if score >= 8.5 else "#e67e22" if score >= 7.0 else "#27ae60"
        icon = SOURCE_ICONS.get(sig["source"], "📌")
        sig_color = SIGNAL_COLORS.get(sig["signal_type"], "#7f8c8d")

        with st.container():
            c1, c2 = st.columns([5, 1])
            with c1:
                st.markdown(
                    f"{icon} **{sig['company']}** &nbsp;&nbsp;"
                    f"<span style='background:{sig_color};color:white;padding:2px 8px;border-radius:4px;font-size:12px'>{sig['signal_type']}</span>"
                    f"&nbsp;&nbsp; {urgency_badge(sig.get('urgency',''))} {sig.get('urgency','')} urgency",
                    unsafe_allow_html=True
                )
            with c2:
                st.markdown(
                    f"<div style='text-align:right;font-size:28px;font-weight:bold;color:{bar_color}'>{score:.1f}</div>",
                    unsafe_allow_html=True
                )

            with st.expander("View signal detail + recommended action"):
                st.markdown(f"**Source:** {sig['source']} · **Posted:** {sig['timestamp'][:10]}")
                st.markdown(f"**Buying Intent:** {sig.get('intent', '—')} &nbsp;|&nbsp; **Confidence:** {sig.get('confidence', '—')}")
                st.info(f"**Recommended Action:** {sig.get('action', '—')}")
                st.markdown("**Raw Signal Text:**")
                st.caption(sig["raw_text"])

            st.markdown(
                f"<div style='background:#f0f0f0;border-radius:4px;height:8px;margin-bottom:16px'>"
                f"<div style='background:{bar_color};width:{score*10}%;height:8px;border-radius:4px'></div>"
                f"</div>",
                unsafe_allow_html=True
            )

    st.divider()
    st.subheader("Production Architecture")
    st.markdown("""
    In production, this worker runs continuously on DigitalOcean:

    | Layer | Technology |
    |-------|-----------|
    | Signal collectors | SEC EDGAR RSS, news APIs, job board scrapers (Playwright/Apify) |
    | Job queue | Celery + Redis (or Arq for async) |
    | LLM scoring | DeepInfra / Together / Groq — open-weight model, low cost per classification |
    | Dedup + storage | PostgreSQL (Supabase) with signal fingerprinting |
    | Alerting | Slack API — scored signals routed to #buying-signals channel |
    | Deployment | Docker + systemd on DigitalOcean, restart-on-failure, structured logging |
    | Security | Secrets via platform secrets manager, egress restricted, no sensitive data in logs |
    """)

    st.caption("Demo runs on 8 pre-loaded signals. Production monitors sources 24/7 and scores in near-real-time.")


if __name__ == "__main__":
    main()
