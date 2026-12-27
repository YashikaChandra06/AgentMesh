# AgentMesh Architecture

## System Overview

```mermaid
flowchart LR
    UI["React + TypeScript + Vite<br/>(Light-Mode Dashboard)"] --> API["FastAPI REST Layer<br/>(Operator Token Auth)"]
    API --> DISC["Autonomous Discovery Engine"]
    API --> ORCH["Task Orchestrator<br/>(8-Stage Pipeline)"]
    API --> SEC["Attack Simulator<br/>(Synthetic Harness)"]
    API --> TRUST["Trust & Reputation Engine"]
    ORCH --> ID["Identity Service<br/>(HMAC-SHA256)"]
    ORCH --> AGENTS["Specialist Agents<br/>REQ / SEC / QA"]
    ORCH --> VER["Independent Verification Service"]
    AGENTS -. optional prose .-> GEM["Gemini API<br/>(Deterministic Fallback)"]
    ID --> DB[("SQLite + SQLAlchemy")]
    VER --> DB
    TRUST --> DB
    SEC --> DB
    API --> AUDIT["Audit Service + CSV Export"]
    AUDIT --> DB
```

## Backend Layer (`backend/app/`)

| Layer | Responsibility |
|---|---|
| `models/` | Persistent SQLAlchemy entities: `Agent`, `Task`, `DiscoveryResult`, `TaskAssignment`, `TaskContribution`, `VerificationResult`, `AgentMessage`, `ReputationEvent`, `ReviewRecord`, `SecurityEvent`, `AuditLog`, `SystemSettings`. |
| `schemas/` | Strict Pydantic v2 request/response contracts ensuring `signing_secret` is never serialized. |
| `utils/signatures.py` | HMAC-SHA256 canonical signing, constant-time verification (`hmac.compare_digest`), SHA-256 public fingerprints, and operator session token signing. |
| `services/discovery_engine.py` | Capability extraction via taxonomy + whole-word matching, filtering out generic words (`analysis`, `validation`, etc.), identity & permission gating, composite ranking (`0.72 × capability + 0.28 × reputation`), and transparent rejection tracking. |
| `services/orchestrator.py` | Stateful 8-step lifecycle persisting progress in SQLite. Checks `paused` and `cancelled` before every step so human intervention safely halts scheduling without losing completed work. |
| `services/verification_service.py` | Deterministic 8-check verifier: signature integrity, required fields, valid verdict, summary depth, structured findings, evidence references, confidence bounds, and task-evidence contradiction checks. |
| `services/trust_engine.py` | Evidence-backed reputation adjustments, unverified-allegation safeguard, self-review blocking, participant eligibility verification, duplicate prevention, and origin-cluster burst detection. |
| `services/attack_simulator.py` | Executable red-team tests running against isolated synthetic agents and synthetic tasks (`is_synthetic=True`). |
| `services/audit_service.py` | Persistent audit trail helper and configurable settings lookup. |

## Frontend Layer (`frontend/src/`)

- **Routing**: React Router v6 serving all 9 navigation pages inside a responsive light-mode shell (`Sidebar` + `Header` + `PageContainer`).
- **State & Data Fetching**: TanStack Query with automatic invalidation across Overview, Registry, Tasks, Trust, Security, and Audit after mutations.
- **Visualizations**: React Flow (`@xyflow/react`) for both the interactive live `NetworkGraph` and the 8-stage `AgentWorkflow` pipeline; Recharts for trust score distributions.
- **Security**: Automatically acquires a scoped operator token from `GET /api/auth/session` and attaches `X-Operator-Token` on privileged mutations, retrying cleanly if ephemeral secrets rotate.

## Trust & Security Invariant

AI models (optional Gemini) **never** verify identities, validate schemas, execute security decisions, or mutate reputation scores. All enforcement logic is strictly deterministic Python code backed by persistent SQLite records.
