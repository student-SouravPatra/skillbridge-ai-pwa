# SkillBridge AI — Privacy & DPDP Act (India) Compliance

SkillBridge AI is engineered around the **Digital Personal Data Protection (DPDP) Act, 2023 (India)** principles of purpose limitation, data minimization, explicit consent, and user control.

## Key Commitments

1. **Zero Sale of Personal Data & Zero Ads**: Core learning, voice tutoring, offline packs, Skill Passports, and job applications are free forever without advertising trackers or data brokerage.
2. **Ephemeral Voice Processing by Default**: Audio recordings sent to `/api/v1/tutor/stt` are processed in temporary memory/files and **deleted immediately**. Long-term storage occurs only when a user explicitly enables `store_voice_opt_in`.
3. **Granular Consent Ledger (`consent_records`)**: Separate timestamped records track `terms`, `privacy`, `data_processing`, `voice_storage`, `guardian`, `notifications`, and `cohort_share`, including policy version and revocation timestamps.
4. **Right to Access / Export (`GET /api/v1/users/me/export`)**: Download a complete portable JSON archive of account details, profile, consents, mastery states, quiz attempts count, credentials, and job applications from **Settings**.
5. **Right to Erasure (`DELETE /api/v1/users/me`)**: Permanently deletes the user record and cascades across personal data tables while retaining only an anonymized audit entry noting the erasure request.
6. **Minors Protection**: Users indicating under-18 status (`is_minor=true`) cannot register via OTP/email without `guardian_consent_verified=true`, and optional marketing/profiling stays disabled.
7. **Anonymized NGO Analytics**: Cohort analytics endpoints (`/api/v1/ngo/cohorts/{id}/analytics`) expose only aggregate metrics (total learners, average mastery, credentials issued, mock stipend sums) — never individual PII.
8. **Respectful Notifications**: Web push / SMS reminders honor each learner's quiet hours window (default `21:00–08:00 IST`).
9. **PII Redaction in Logs**: Structured JSON logs automatically redact Indian mobile numbers, emails, Aadhaar-like 12-digit numbers, PAN numbers, UPI IDs, OTPs, and passwords.
