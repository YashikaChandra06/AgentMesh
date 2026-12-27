# Security Attack Demonstration Guide

All security demonstrations operate exclusively on **isolated synthetic test accounts** (`SYN-*`) and **synthetic tasks** (`SYNT-*`), leaving core registered agents unharmed unless explicitly selected.

## Attack 01 — Impersonation

- **Endpoint**: `POST /api/security/attacks/impersonation`
- **What happens**: Synthetic attacker `SYN-ATK-IMP-001` crafts a forged task approval claiming to be `AGENT-SEC-002` and signs it with the attacker's own HMAC-SHA256 secret instead of the victim's secret.
- **Defense**: `identity_service.verify_and_record_message` verifies the HMAC-SHA256 signature against the claimed sender's server-side secret using constant-time comparison (`hmac.compare_digest`). Verification fails deterministically.
- **Outcome**:
  - Forged message saved with `verification_status = "rejected"`.
  - Victim (`AGENT-SEC-002`) suffers **0** reputation penalty.
  - Confirmed attacker is marked `malicious` and receives `-25` penalty.
  - `SecurityEvent` and `AuditLog` entries persisted.

## Attack 02 — Fake Reviews / Manipulation

- **Endpoint**: `POST /api/security/attacks/fake-reviews`
- **What happens**: A synthetic cluster (`CLUSTER-REDTEAM-42`) executes 5 review submissions against `SYN-TGT-REV-001`:
  1. Self-review by target -> **Blocked**
  2. Eligible participant baseline review -> **Accepted (no inflation applied in test)**
  3. Duplicate review from same participant on same task -> **Blocked**
  4. Unassigned Sybil #2 sharing cluster fingerprint -> **Blocked**
  5. Unassigned Sybil #3 sharing cluster fingerprint -> **Blocked**
- **Defense**: Enforces self-review prohibition, task-linked participant eligibility, uniqueness per `(task_id, reviewer_id, target_agent_id)`, and origin-cluster burst timing detection.
- **Outcome**: Target score stays unchanged; orchestrator penalized `-15`.
- **Honest Limitation**: Duplicate checking and origin-cluster heuristics deter basic Sybil bursts, **not** fully isolated Sybil networks controlling distinct cryptographic keys and unrelated infrastructure without external attestation or proof-of-personhood.

## Attack 03 — Bad Work

- **Endpoint**: `POST /api/security/attacks/bad-work`
- **What happens**: Synthetic worker `SYN-ATK-BAD-001` submits a `ready` verdict with:
  - Too-short summary (`"Looks good ship it"`)
  - Missing evidence references (`[]`)
  - Out-of-bounds confidence (`1.4`)
  - Contradictory critical open finding paired with `"ready"` verdict
  - Claimed `0` failed tests when task evidence records `4` failing tests
- **Defense**: `verification_service.verify_contribution_payload` executes 8 deterministic checks.
- **Outcome**: Output rejected (`evidence_contradiction`), attacker penalized `-8`, full list of failed assertions persisted in `VerificationResult`, `SecurityEvent`, and `AuditLog`.
