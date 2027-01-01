# VEER AI — Phase 5 Privacy & Compliance Evidence

**Verification Date:** `2027-01-01 22:02 +05:30`
**Important Notice:** Public vendor documentation describes **available capabilities**, NOT proof that this specific VEER AI project account has Zero Data Retention (ZDR) enabled or a signed Business Associate Agreement (BAA). **Do NOT transmit real patient health information (PHI/ePHI) to Nebius.**

---

## 1. Separation of Verified Public Facts vs Account-Specific Evidence vs Pending Approvals

| Area | Public Vendor Facts (Nebius Docs, `2027-01-01`) | Account-Specific Evidence (This Workspace) | Approval / Compliance Status |
| --- | --- | --- | --- |
| **Data Role & Training** | Nebius acts as **Data Processor** under DPA for API content; customer prompts/outputs are not used to train models unless explicitly submitted for fine-tuning. | **None** — no Nebius account linked or audited in this workspace. | **`PENDING APPROVAL`** (Legal/Privacy review of executed DPA) |
| **Zero Data Retention (ZDR)** | Supported as an **organization-level console setting** for supported chat-completion endpoints (in-flight memory only, not persisted). | **`UNVERIFIED`** (`NEBIUS_ZDR_VERIFIED=UNSET`, no console access). | **`BLOCKED`** (requires org admin screenshot/attestation) |
| **HIPAA / Signed BAA** | Nebius supports HIPAA workloads **strictly subject to a signed BAA** and adherence to Nebius HIPAA Implementation Guidelines. Not automatic upon signup. | **`NONE`** (`NEBIUS_BAA_SIGNED=UNSET`, no executed BAA recorded). | **`BLOCKED`** (required before any ePHI/PHI processing) |
| **Security & Technical Logs** | Infrastructure/security logs may be retained (e.g. up to 24 months) without API prompt/completion payload contents. | Local VEER AI backend enforces strict `ALLOWED_AUDIT_METADATA_KEYS` allowlist — zero prompt/response/OCR/key persistence verified in `test_nebius_ai.py`. | **PASS** *(VEER AI app side)* / **`UNVERIFIED`** *(Nebius account side)* |
| **Data Residency & Cross-Border Transfer** | Public endpoints may route globally; dedicated endpoints and storage respect regional constraints (e.g. EU/Finland frameworks). | No region-pinned endpoint configured; `NEBIUS_BASE_URL` unset. | **`PENDING APPROVAL`** (Privacy/Legal cross-border review) |
| **User Consent Controls** | Application-level requirement (VEER AI). | Enforced in code: `ai_disclaimer` required for all AI calls; `health_data_notice` required for doc context & `health_history_summary`; verified `403` when missing/revoked. | **PASS** *(technical control)* |
| **Inherited Phase 4 Malware Gate (`RISK-P4-001`)** | N/A | ClamAV `1.5.5` Claim A=`PASS`, Claim B=`PASS`, **Claim C=`NOT VERIFIED`** (`CONDITIONAL ACCEPTANCE`, formal sign-off `PENDING`). | **`OPEN`** (must close before production PHI uploads) |

## 2. VEER AI Application-Side Data Minimization & Logging Controls

- **Omitted from upstream LLM prompt:** User email, internal `user_id`, session cookie, CSRF token, and `original_filename` (verified in `test_nebius_ai.py`).
- **Response caching:** `Cache-Control: no-store` and `Pragma: no-cache` on `/api/v1/ai/*`.
- **Metrics isolation:** Aggregate operational metrics on `GET /api/v1/ai/status` are restricted to `role == "admin"` only (`None` for regular users).
- **Conversation storage:** Stateless server-side by default (no unencrypted medical prompt/response transcripts stored in PostgreSQL/SQLite).
- **Test data rule:** Synthetic, non-identifying fixtures used exclusively in automated tests; zero real patient data used.

## 3. Required Pre-PHI Checklist (Not Satisfied)

Before permitting real patient data through Phase 5 in staging or production:

1. Execute Nebius **DPA** and (if HIPAA-applicable) **signed BAA**; record reviewer sign-off.
2. Enable **Zero Data Retention (ZDR)** in the Nebius organization console and store redacted attestation evidence.
3. Confirm endpoint regional residency / cross-border transfer compliance (evaluate dedicated endpoint if required by policy).
4. Close **`RISK-P4-001`** (ClamAV Claim C live official-DB EICAR detection in an authorized isolated environment) and complete Phase 4 formal sign-off.
5. Complete legal/healthcare safety review of EN/TE disclaimers, emergency escalation guidance, and `RISK-P5-002` residual heuristic limits.
