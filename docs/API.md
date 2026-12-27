# AgentMesh REST API Reference

Base URL: `http://localhost:8000`  
Interactive OpenAPI docs: `http://localhost:8000/docs`

## Authentication

Read endpoints are open for local dashboard inspection. State-mutating endpoints require a valid operator token supplied via either:
- `X-Operator-Token: <token>`
- `Authorization: Bearer <token>`

Obtain a local demo session token via:
- `GET /api/auth/session`

## Endpoints

### Health & Overview
| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/health` | Service health check |
| `GET` | `/api/overview` | Aggregated metrics, agents, recent tasks, security activity, audit events, and messages |

### Agents
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/api/agents` | No | List agents (`?include_synthetic=true`, `?status=active`) |
| `POST` | `/api/agents` | Operator | Register a new agent and issue cryptographic identity |
| `GET` | `/api/agents/{agent_id}` | No | Retrieve single agent profile (secret redacted) |
| `PUT` | `/api/agents/{agent_id}` | Operator | Update profile, capabilities, or permissions |
| `POST` | `/api/agents/{agent_id}/suspend` | Operator | Suspend agent (excluded from discovery) |
| `POST` | `/api/agents/{agent_id}/reactivate` | Operator | Reactivate suspended agent |
| `GET` | `/api/agents/{agent_id}/history` | No | Agent reputation ledger, assignments, messages, and security events |

### Autonomous Discovery
| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/discovery/match` | Match capabilities against eligible verified agents |
| `GET` | `/api/discovery/results/{task_id}` | Retrieve persisted discovery breakdown for a task |

### Tasks & Human Controls
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/api/tasks` | No | List tasks (`?include_synthetic=true`) |
| `POST` | `/api/tasks` | Operator | Submit a new task (optionally runs discovery immediately) |
| `GET` | `/api/tasks/{task_id}` | No | Full task detail: discovery, contributions, verifications, messages, reputation deltas |
| `POST` | `/api/tasks/{task_id}/execute` | Operator | Run orchestration (supports `{ "max_steps": 1 }` for step-by-step demos) |
| `POST` | `/api/tasks/{task_id}/pause` | Operator | Pause task scheduling while preserving completed work |
| `POST` | `/api/tasks/{task_id}/resume` | Operator | Resume a paused task from the next incomplete step |
| `POST` | `/api/tasks/{task_id}/cancel` | Operator | Permanently stop execution and record cancellation |
| `POST` | `/api/tasks/{task_id}/approve` | Operator | Record human release approval |
| `POST` | `/api/tasks/{task_id}/reject` | Operator | Reject task and set final decision to `NOT READY` |

### Trust & Reputation
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/api/reputation` | No | Rankings, recent reputation events, peer reviews, and policy config |
| `GET` | `/api/reputation/{agent_id}` | No | Agent reputation summary |
| `GET` | `/api/reputation/{agent_id}/history` | No | Chronological reputation adjustments |
| `POST` | `/api/reputation/reviews` | Operator | Submit peer review (enforces eligibility, uniqueness, cluster detection) |

### Security & Attack Simulator
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `POST` | `/api/security/attacks/impersonation` | Operator | Execute Attack 01 (forged HMAC-SHA256 signature) |
| `POST` | `/api/security/attacks/fake-reviews` | Operator | Execute Attack 02 (self/duplicate/ineligible/Sybil cluster reviews) |
| `POST` | `/api/security/attacks/bad-work` | Operator | Execute Attack 03 (incomplete/contradictory output) |
| `POST` | `/api/security/attacks/run-all` | Operator | Execute all three attacks sequentially and return consolidated report |
| `GET` | `/api/security/events` | No | List persistent security events (`?attack_type=...`) |

### Audit Logs & Settings
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/api/audit` | No | Search/filter audit logs (`search`, `category`, `event_type`, `agent_id`, `outcome`, `start_date`, `end_date`) |
| `GET` | `/api/audit/{event_id}` | No | Single audit event details |
| `GET` | `/api/audit/export` | No | Download filtered audit trail as `text/csv` |
| `GET` | `/api/settings` | No | Read trust & discovery thresholds + Gemini status |
| `PUT` | `/api/settings` | Operator | Update scoring deltas and discovery policy |
