# AgentMesh — 5-Minute Hackathon Demo Script

## Minute 1: Network Overview & Identity Foundation
1. Open `http://localhost:5173`.
2. Point out the clean light-mode enterprise UI and real backend KPIs: **3 Registered Agents**, **3 Active Agents**, **1 Completed Baseline Assessment**, real mean **Network Trust Score**, and **0 Security Incidents** initially.
3. Click each node on the interactive React Flow network graph (**Requirements Analyst**, **Security Auditor**, **QA Validator**) to reveal capabilities, reputation, and SHA-256 public identity fingerprint. Note that signing secrets are never returned by the API.

## Minute 2: Agent Registry & Governance
1. Navigate to **Agent Registry**.
2. Show the three specialized agents, their permissions (`read:release_spec`, `read:security_evidence`, `read:test_evidence`), and success rates.
3. Open **Profile & History** on `AGENT-SEC-002` to show the evidence-backed reputation ledger.

## Minute 3: Autonomous Discovery & Three-Agent Collaboration
1. Navigate to **Task Orchestration** and click **Submit Assessment Task**.
2. Select the **Not Ready (CVEs + Failed Tests)** preset and submit.
3. Highlight the **Autonomous Agent Discovery Results**: extracted capabilities, capability match %, composite score, and selection reasons.
4. Click **Advance 1 Step** or **Pause** -> **Resume** to prove human supervision preserves completed steps and blocks further scheduling while paused.
5. Click **Run Collaboration** to execute all three agents:
   - Point out HMAC-SHA256 signed contribution cards and peer handoff messages.
   - Show the **Independent Output Verification** table.
   - Highlight the final decision: **`NOT READY`**.

## Minute 4: Live Security Attack Demonstrations
1. Navigate to **Attack Simulator**.
2. Click **RUN ALL SECURITY TESTS** (or trigger each card individually):
   - **Attack 01 — Impersonation**: Rejected due to HMAC-SHA256 mismatch; `AGENT-SEC-002` score untouched, attacker penalized `-25`.
   - **Attack 02 — Fake Reviews**: 4/5 fraudulent reviews blocked (self-review, duplicate, ineligible Sybil cluster); target score uninflated; orchestrator penalized `-15`.
   - **Attack 03 — Bad Work**: Contradictory QA output caught by independent verification checks; worker penalized `-8`.
3. Note the **honest limitation callout** on Attack 02 regarding isolated Sybil networks.

## Minute 5: Trust, Security Center & Auditability
1. Show **Trust & Reputation** — bar chart reflects live score divergence between verified workers and penalized red-team attackers.
2. Open **Security Center** to inspect all recorded incidents.
3. Open **Audit Logs**, filter by category `security`, and click **Export CSV** to prove persistent, exportable auditability.
