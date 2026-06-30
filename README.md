# Buying Signal Monitor Demo

Streamlit demo of an always-on buying signal detection and LLM scoring pipeline for B2B outbound teams.

## What It Does

- Monitors 3 signal source types: SEC EDGAR filings, job board postings, news/PR feeds
- Scores each signal 1–10 for buying intent using an LLM
- Extracts: company, intent category, urgency level, recommended outreach action
- Displays ranked signals with per-signal detail pane

## Run Locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

## With Claude API

Add your Anthropic API key in the sidebar to score signals live via Claude.  
Without a key, the app uses pre-scored demo data from `sample_data/sample_signals.json`.

## Production Architecture

In production this runs as a long-running Python worker on DigitalOcean:
- **Job queue:** Celery + Redis (or Arq)
- **LLM:** DeepInfra / Together / Groq (open-weight, low cost per call)
- **Storage:** PostgreSQL (Supabase) with dedup fingerprinting
- **Alerting:** Slack API to #buying-signals channel
- **Deploy:** Docker + systemd, restart-on-failure, restricted egress
