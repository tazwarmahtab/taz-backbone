"""taz-heartbeat — first piece of the always-on free backbone.

Lives on Modal (free $30/mo credit): a cron job every 30 minutes plus a
public web endpoint that reports the last heartbeat. No laptop required.
"""
from datetime import datetime, timezone

import modal

image = modal.Image.debian_slim().pip_install("fastapi")
app = modal.App("taz-heartbeat", image=image)

STATE = modal.Dict.from_name("taz-heartbeat-state", create_if_missing=True)


@app.function(schedule=modal.Cron("*/30 * * * *"))
def heartbeat() -> str:
    ts = datetime.now(timezone.utc).isoformat()
    STATE["last"] = ts
    n = STATE.get("count", 0) + 1
    STATE["count"] = n
    print(f"[heartbeat] {ts} (#{n})")
    return ts


@app.function()
@modal.fastapi_endpoint(method="GET")
def status():
    return {
        "ok": True,
        "app": "taz-heartbeat",
        "last_heartbeat": STATE.get("last"),
        "count": STATE.get("count", 0),
    }
