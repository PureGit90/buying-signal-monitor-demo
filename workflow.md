# Buying Signal Monitor — Workflow

```mermaid
graph LR
    A["Trigger: Cron every 15min\nor event-driven via RSS webhook"] --> B["Input: Public sources\nSEC EDGAR RSS · News APIs\nJob boards · PR feeds"]
    B --> C["Process: LLM Scoring Layer\nClassify · Dedupe · Score 1-10\nExtract: company, intent, urgency"]
    C --> D["Output: Postgres DB write\n+ Slack alert to #buying-signals\nwith score + recommended action"]
    D --> E["Verify: Dedup fingerprint check\nStructured JSON logged\nAudit trail per signal"]
```

## Layers

| Layer | Tech |
|-------|------|
| Signal collectors | SEC EDGAR RSS, news APIs, job board scrapers (Playwright / Apify) |
| Job queue | Celery + Redis (or Arq for async-first) |
| LLM scoring | DeepInfra / Together / Groq — open-weight model |
| Storage | PostgreSQL (Supabase) with signal fingerprinting |
| Alerting | Slack API |
| Deployment | Docker + systemd on DigitalOcean, restart-on-failure |
