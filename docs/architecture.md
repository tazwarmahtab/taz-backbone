# Architecture — the always-on free backbone

No laptop in the request path. Three tiers, each on a different free host,
glued by a router and watched by a status page.

```
                 ┌───────────────────────────────────────────────┐
  agents ───────▶│  llm-pool  (router · token buckets · failover) │
  claude-code    │  host: duet-dev   :8090                       │
  noca, crons    └───────┬─────────────────────┬─────────────────┘
                         │                     │
                ┌────────▼───────┐    ┌────────▼─────────┐
                │ free API tiers │    │ local model      │
                │ gemini · nim   │    │ llama.cpp (fallbk)│
                │ groq · or · …  │    └──────────────────┘
                └────────────────┘

  ┌─────────────────────┐        ┌────────────────────────┐
  │ Modal               │        │ Vercel                 │
  │ taz-heartbeat cron  │◀──────▶│ taz-status (observatory)│
  │ every 30 min + API  │        │ polls the API every 30s │
  └─────────────────────┘        └────────────────────────┘

  ┌─────────────────────┐   ┌──────────────┐   ┌──────────────┐
  │ duet-dev (InstaBox) │   │ Altare Go ×3 │   │ R2 / U3 / git│
  │ resident services   │   │ disposable   │   │ state, never │
  │ + noca stack        │   │ workers      │   │ on the box   │
  └─────────────────────┘   └──────────────┘   └──────────────┘
```

## Tiers and their rules

| Tier | Host | Lifetime | Owns |
|---|---|---|---|
| **Trigger** | Modal (`modal_heartbeat.py`) | free $30/mo credit | cron, public health endpoint |
| **Observatory** | Vercel (`status/index.html`) | free Hobby | one page that says whether the backbone is up |
| **Resident** | InstaBox `duet-dev` (4 vCPU / 8 GB / 20 GB) | persistent disk | llm-pool gateway, noca stack, anything resident |
| **Disposable** | Altare Go ×3 (8 GB / 4 CPU / 12 h) | throwaway | query jobs, builds, experiments |
| **State** | R2 / U3 / git |forever | anything that must survive a box dying |

## Rules that keep it free and alive
1. **Never keep state on a disposable box.** git for source, object storage for data.
2. **One repo per concern.** `taz-backbone` = infra; `llm-pool-router` = the gateway; `llm-pool-worker` = the worker.
3. **Model access is the scarce resource.** Compute is free and plentiful; free inference is not. Route through the pool, degrade to a local model, never hard-fail.
4. **Rate limits are per account, not per key.** More keys on the same account buy nothing.
5. **Everything is watched.** The Vercel page is the single source of truth for "is it up".
6. **Every host is disposable.** A free tier can vanish; the architecture must survive losing any one of them.

## Verified state (2026-12-29)
- Modal cron live — heartbeat count incrementing every 30 min
- Vercel observatory — HTTP 200
- InstaBox `duet-dev` — running; noca gateway connected, sandbox `docs-native` linked,
  controllers (computer/browser/terminal) READY, router probe `pong`
- First NOCA task — blocked at the model call (`model_http_403/402`): no free provider
  key with inference entitlement. Fix = any key that can actually call chat completions.
