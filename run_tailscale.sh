#!/usr/bin/env bash
# Run BrainWave on this computer's Tailscale address only, so the other
# devices on your tailnet can open it (http://<tailscale-ip>:8000) and it is
# not reachable from the local network or the internet. New sign-ups are off
# on this address: create accounts on the local server (127.0.0.1) first.
# Extra arguments go to webapp.py, e.g. --port 8001 or --answers-user NAME.
set -euo pipefail
cd "$(dirname "$0")"
ip="$(tailscale ip -4 | head -n 1)"
exec python3 webapp.py --host "$ip" --port 8000 "$@"
