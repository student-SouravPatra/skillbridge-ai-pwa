# Privacy Policy Posture — DPDP Act (India) Aware

SkillBridge AI is designed around the **Digital Personal Data Protection (DPDP) Act, 2023 (India)** ([official MeitY portal](https://www.meity.gov.in/content/digital-personal-data-protection-act-2023)).

> **Disclaimer**: This document describes technical privacy engineering in this open-source prototype and is **not legal advice**. Organizations deploying SkillBridge AI publicly should obtain formal legal review.

## Core Privacy Commitments
1. **No Ads & No Data Brokerage**: Core lessons, voice tutor, offline packs, Skill Passports, and job applications are free forever without ad networks or data selling.
2. **Ephemeral Voice by Default**: Audio clips sent to `/api/v1/tutor/stt` are processed in temporary memory/files and discarded immediately. Storage requires explicit `store_voice_opt_in=true`.
3. **Granular Consent Ledger (`consent_records`)**: Separate timestamped records track `terms`, `privacy`, `data_processing`, `voice_storage`, `guardian`, `notifications`, and `cohort_share`, including policy version and revocation timestamps.
4. **Right to Access & Portability**: `GET /api/v1/users/me/export` (and the **Settings** page) downloads a full portable JSON dump.
5. **Right to Erasure**: `DELETE /api/v1/users/me` cascades deletion of account and personal data, keeping only an anonymized audit entry.
6. **Minors Protection**: Accounts marking `is_minor=true` cannot register via OTP or email unless `guardian_consent_verified=true`.
7. **Anonymized Cohort Analytics**: NGO/government endpoints return only aggregate counts, average BKT mastery, credentials count, and mock stipend sums — zero individual PII.
8. **Respectful Quiet Hours**: Notification tasks defer messages during configured quiet hours (default `21:00–08:00 IST`).
9. **PII Redaction in Logs**: Emails, Indian phone numbers, Aadhaar-like 12-digit IDs, PAN, UPI IDs, OTPs, and passwords are redacted automatically before writing JSON logs or audit entries.
