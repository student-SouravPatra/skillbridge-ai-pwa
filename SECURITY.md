# SkillBridge AI — Security Architecture & OWASP Top 10 Review

## Threat Controls Summary (OWASP Top 10)

| Risk | Mitigation Implemented |
|---|---|
| **A01 Broken Access Control** | Explicit RBAC dependencies (`require_roles(...)`) on every employer, NGO, and admin route; object-level ownership checks on credentials, applications, profile updates, and messages. |
| **A02 Cryptographic Failures** | Passwords hashed with **Argon2id**; short-lived JWT access tokens (15m) + rotating refresh tokens (14d, single-use `jti` revoked on refresh/logout); tamper-evident credential signatures via **HMAC-SHA256** with constant-time compare (`hmac.compare_digest`). |
| **A03 Injection** | Parameterized SQLAlchemy 2.0 ORM queries everywhere; strict Pydantic V2 input validation; prompt-injection regex/policy guard on `/tutor/chat`; zero `eval`/`dangerouslySetInnerHTML`. |
| **A04 Insecure Design** | Free-core, ephemeral voice default, AI-drafted CMS lessons forced into `in_review` requiring human approval, production startup validator rejects weak/dev secrets or mock OTP. |
| **A05 Security Misconfiguration** | Secure response headers on both API and Next.js (`CSP`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy`), non-root Docker users, `poweredByHeader: false`. |
| **A06 Vulnerable Components** | Version-pinned dependencies, GitHub Actions CI runs `pip-audit` for Python dependencies (and `npm audit` recommended before releases). |
| **A07 Identification & Auth Failures** | Sliding-window rate limiting on `/auth`, `/tutor`, `/tutor/stt`, `/tutor/scam-check` via Redis (memory fallback in single-process dev); HttpOnly + SameSite=Lax cookies; rotating refresh `jti`. |
| **A08 Software & Data Integrity** | SHA-256 canonical payload digest + HMAC signature on every Skill Passport credential; idempotent `client_id` deduplication for offline sync replay. |
| **A09 Logging & Monitoring Failures** | Structured JSON logs with `request_id` (OTel-ready fields) and automatic **PII redaction** (Indian mobile numbers, emails, Aadhaar-like numbers, PAN, UPI IDs, OTPs/tokens/passwords); immutable `audit_logs` table recording `model_version`. |
| **A10 SSRF** | Optional Ollama/hosted LLM URLs come strictly from server `.env` configuration — never user-supplied URLs. |

## Secrets Policy
- Never commit `.env`, API keys, or signing secrets.
- Copy `.env.example` to `.env` and generate production keys with `openssl rand -hex 32`.
- Demo passwords exist solely when `SEED_DEMO_DATA=true` in development.

## Reporting Vulnerabilities
Please report security findings responsibly to your deployment maintainer before public disclosure.
