# taz-backbone

Always-on free backend for Taz OS — no laptop dependency.

- `modal_heartbeat.py` — Modal cron (every 30 min) + public status endpoint
- `status/index.html` — Vercel status page watching the Modal endpoint

Deploy:
- `modal deploy modal_heartbeat.py`
- `cd status && vercel deploy --prod`
