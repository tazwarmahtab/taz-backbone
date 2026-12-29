# NOCA on `duet-dev` (InstaBox) — runbook

Everything needed to rebuild the NOCA stack on the InstaBox box, because the
setup only ever existed as shell history.

## Host
- InstaBox box `duet-dev` — free plan, 1 of 1 quota
- 4 vCPU / 8 GB / 20 GB `/data`, x86_64 Debian (kernel 6.18), **systemd is PID 1**
- no `/dev/kvm` (so no Multipass VM; use `vm add local`)

```
instabox start duet-dev
instabox exec duet-dev -- 'bash -lc "<cmd>"'
```

## Install sequence (as run)

```bash
# 1. noca CLI (linux/amd64)
curl -fsSL "https://github.com/NVIDIA/NOCA/releases/download/v0.0.2/install.sh" \
  | NOCA_INSTALL_VERSION="v0.0.2" sh
export PATH="$HOME/.local/bin:$PATH"; noca version   # 0.0.2

# 2. headless credentials backend (required on Linux)
noca credentials configure --backend systemd
noca credentials doctor                     # {"status":"ready"}

# 3. gateway
noca gateway start
noca gateway status                         # Status: connected

# 4. sandbox
noca sandbox create --name docs-native --base-tag v0.0.2 --pull-policy always

# 5. cosign must be in a trusted system dir (else signature verify fails)
curl -fsSL -o /tmp/cosign https://github.com/sigstore/cosign/releases/latest/download/cosign-linux-amd64
sudo install -m 755 /tmp/cosign /usr/local/bin/cosign

# 6. target + link
sudo apt-get update && sudo apt-get install -y lsof
noca vm add local --name box-desktop
noca sandbox link docs-native box-desktop
noca router probe docs-native               # pong
noca vm services status box-desktop         # computer/browser/terminal READY

# 7. router models — needs a provider key with inference access
noca router provider create --name <p> --type <openai|anthropic|nvidia> \
  --base-url <url> --api-key-env <ENV> --from-existing
noca router route update noca/planning --provider <p> --model <model>
noca router route update noca/general  --provider <p> --model <model>
noca router stop && noca router start       # routes are read at start
noca task start docs-native --task-id t1 --query "..."
```

## Gotchas hit on the way
| Symptom | Cause | Fix |
|---|---|---|
| `lsof is required to inspect NOCA service listeners` | lsof missing | `apt-get install -y lsof` |
| `Cosign not found in trusted system directories` | cosign not in `/usr/local/bin` | `sudo install -m 755` |
| `permission denied /usr/local/bin/cosign` | not root | prefix `sudo` |
| `model_http_502` / `model_http_404` | provider key has no inference entitlement (403) or no credits (402) | use a key that can actually call chat completions |
| `model_http_403` | Anthropic shim rejects non-loopback `Host` header | can't tunnel the local shim |
| task fails after `Started harness task` | model call fails before any step (`steps: []`) | check `noca task events docs-native --task-id <id>` |
