# Local Runbook

**Scope**: the offline GigSim demo. There is no production deployment, Postgres, Redis, Celery
worker or live Upwork account in this build; those requirements are listed as gaps in
`docs/IMPLEMENTATION_CHECKLIST.md` and the README, not simulated.

## 1. Start and stop

```bash
python -m pip install -e ".[dev]"
cd apps/web && npm install && npm run build && cd ../..

python -m uvicorn apps.api.main:app --host 127.0.0.1 --port 8000
# open http://127.0.0.1:8000
```

For hot-reload frontend development, run `python -m uvicorn apps.api.main:app --reload --port 8000`
and `cd apps/web && npm run dev` (Vite on :3000 proxies `/api` to :8000).

Stop the API with Ctrl+C in its terminal. Do not run two uvicorn processes on :8000.

## 2. Reset to a clean demo

All generated state is under `data/processed/` (git-ignored). Stop the API, **move** the directory
aside, then restart; seeds are recreated automatically:

```bash
mv data/processed data/processed_backup_$(date +%Y%m%d_%H%M%S)
python -m uvicorn apps.api.main:app --host 127.0.0.1 --port 8000
```

This restores the seed pipeline cards, 120 Connects, the seeded style rules and an empty run log.
Keep the backup if you want to inspect the old demo state.

## 3. Crash-resume (viva scenario)

1. Draft a proposal and stop at the approval interrupt.
2. Stop uvicorn (Ctrl+C or kill the process), then start it again.
3. The pending approval is reloaded from `data/processed/ui_state/pending_approvals.json`; the graph
   thread state is reloaded from `data/processed/checkpoints/gigbid.sqlite`.
4. Approve in the UI. The graph resumes from `interrupt()` without rerunning analyst/risk/fit, and
   the submission key `bid-<job>-<persona>-<thread>` makes a second submit a no-op
   (`already_submitted` / 404 on the second approval).

Observed in this build: submission `SUB-7164e9` was created once; the second approval returned 404.

## 4. Degraded mode (viva scenario)

- The studio shows the amber banner when a draft/approval request fails (network error or non-2xx)
  and offers **Recover** to retry.
- The **Simulate marketplace outage** button is a UI control for the demo; it does not kill a
  process.
- The marketplace MCP server is a separate stdio process. Killing it affects standalone MCP clients
  (`python -m mcp_servers.marketplace.server`), not the API, because the offline API calls the same
  functions in-process. Say this honestly in the viva; do not claim the UI detects the server death.

## 5. Tests and evaluation

```bash
python -m pytest -q                        # 5 tests: hand-offs + real MCP stdio contracts
python -m evals.runners.run_demo_eval      # rewrites evals/results/*.json
cd apps/web && npm run test:e2e            # 8 Playwright journeys; starts API if needed
```

The Playwright config reuses an API already listening on 127.0.0.1:8000, otherwise starts one.

## 6. Background work (not implemented)

`worker/README.md` remains a stub. Scouting is triggered by the UI/inbox requests, not a scheduled
worker; there is no Redis queue and no restart-safe analysis queue beyond the SQLite checkpoint.
Treat this as a known gap rather than a production feature.

## 7. Logs and privacy

- The demo logs no LLM prompts or OAuth tokens; there is no OAuth token store.
- Email addresses/phones are masked by the compliance guard in draft text.
- Demo state under `data/processed/` is synthetic and safe to delete/reset.