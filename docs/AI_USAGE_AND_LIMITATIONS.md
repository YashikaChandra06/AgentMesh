# AI Usage & Honest Limitations Log

## How AI Is Used in AgentMesh

- **Optional Narrative Polishing (`backend/app/services/gemini_service.py`)**: If `GEMINI_API_KEY` is provided in `backend/.env`, Gemini may polish the executive summary paragraph for Requirements Analyst, Security Auditor, and QA Validator outputs. Responses are strictly validated using Pydantic JSON schemas.
- **Deterministic Fallback**: When `GEMINI_API_KEY` is absent (default local setup) or an API call fails, AgentMesh generates structured deterministic findings directly from the submitted task text and evidence payload.
- **Hard Security Boundary**: AI models are **never** allowed to:
  - Verify cryptographic signatures or sender identity
  - Decide whether an agent output passes verification checks
  - Approve or reject peer reviews
  - Adjust agent reputation scores
  - Override human pause/cancel/suspend controls

## Known Limitations & Future Improvements

1. **Sybil Resistance**: Current defenses combine task-linked eligibility, uniqueness constraints, self-review blocking, and origin-cluster burst detection. Sophisticated Sybil attackers using isolated infrastructure and distinct identities would require external hardware attestation, stake/cost barriers, or organization-level identity proofing (e.g., mTLS/SPIFFE).
2. **Symmetric vs. Asymmetric Cryptography**: The hackathon MVP uses server-side HMAC-SHA256 secrets stored in SQLite. Production deployments should migrate to asymmetric Ed25519 keypairs where agents hold private keys in isolated enclaves or KMS and the registry stores only public keys.
3. **Database Concurrency**: SQLite with WAL mode works smoothly for local hackathon demos. Multi-node production clusters should migrate SQLAlchemy's `DATABASE_URL` to PostgreSQL.
4. **Synchronous In-Process Execution**: Task execution currently runs synchronously per request (with persistent step checkpoints enabling pause/resume). Large distributed deployments should run agent steps over a durable message queue (e.g., Celery/Redis or Temporal).
5. **Local Demo Authentication**: Operator authentication issues a signed demo token from `/api/auth/session` for frictionless local evaluation. Production deployments must replace this with enterprise SSO/OIDC and fine-grained RBAC.
