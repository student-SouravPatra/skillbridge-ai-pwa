# Security Policy & OWASP Top 10 Review

## Threat Model Summary

| Asset | Primary Threats | Mitigations |
|---|---|---|
| Learner accounts & phones | Credential stuffing, OTP brute force, token theft | Argon2id hashing, 15-min JWT + rotating single-use refresh `jti`, HttpOnly + SameSite=Lax cookies, Redis sliding-window rate limits (`/auth`: 20/min) |
| AI tutor & community | Prompt injection, jailbreaks, toxicity, XSS, hallucinations | `inspect_user_input()` regex/policy guard, toxicity block/hold, strict React escaping, citation-gated `"I don't know"` fallback |
| Skill Passport credentials | Forgery, tampering, revoked credential reuse | Canonical SHA-256 payload digest + HMAC-SHA256 signature (`hmac.compare_digest`), public `/verify/[code]` tamper check, `key_id` rotation ready for Ed25519 |
| Multi-role APIs | Privilege escalation (IDOR / BOLA) | `require_roles(...)` RBAC on employer/NGO/admin routes + object-level ownership checks |
| Logs & analytics | PII leakage (phone, OTP, Aadhaar, PAN, UPI) | Automatic regex PII redactor in JSON structured logs (`apps/api/app/core/logging.py`), anonymized aggregate NGO cohort analytics |
| Supply chain & secrets | Leaked `.env`/keys, vulnerable dependencies | Gitleaks CI job, Dependabot (pip/npm/Actions/Docker), `pip-audit` step, strict `.gitignore`, production startup validator rejects weak/dev secrets |

## OWASP Top 10 Status
- **A01 Broken Access Control**: RBAC + ownership checks tested (`403` verified).
- **A02 Cryptographic Failures**: Argon2id, JWT, HMAC-SHA256; HTTPS required in production.
- **A03 Injection**: Parameterized SQLAlchemy 2.0 ORM, Pydantic V2 validation, prompt-injection guard.
- **A04 Insecure Design**: Ephemeral voice default; AI-drafted CMS lessons forced into `in_review`.
- **A05 Misconfiguration**: `CSP`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy`, non-root Docker containers, `poweredByHeader: false`.
- **A06 Vulnerable Components**: Weekly Dependabot + CI `pip-audit`.
- **A07 Auth Failures**: Rate limiting verified under Locust load (30× `200`, then 22× `429` on `/tutor/scam-check`).
- **A08 Integrity Failures**: Signed Skill Passport digests + idempotent `client_id` sync.
- **A09 Logging Failures**: Redacted JSON logs with `request_id` (OTel-ready) + `audit_logs` storing `model_version`.
- **A10 SSRF**: Optional LLM base URLs come strictly from server `.env`, never client input.

## Known Dev-Only Defaults
`apps/api/app/core/config.py` and `docker-compose.yml` contain clearly labeled development fallback strings (`dev-only-...`) so local testing works out of the box. Setting `APP_ENV=production` **rejects** weak defaults, `CHANGE_ME` placeholders, and `OTP_PROVIDER=mock` at startup.

## Coordinated Vulnerability Disclosure
Please **do not** open public GitHub issues for security vulnerabilities. Use **GitHub Private Security Advisories** on the repository or contact the maintainer privately. Include reproduction steps without real user PII or credentials.
