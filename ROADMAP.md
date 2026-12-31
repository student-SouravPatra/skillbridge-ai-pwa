# SkillBridge AI — Roadmap

## Shipped (`v0.1.0`)
- Monorepo (`/apps/web`, `/apps/api`, `/ml`, `/content`, `/packages`, `/infra`, `/docs`, `/tests`)
- 6 config-driven Indian languages (`en`, `hi`, `ta`, `te`, `bn`, `mr`)
- 3 learning modes (Beginner, Intermediate, Pro), 9 skills, 45 modular lessons, 54 quizzes & placement test
- Offline-first PWA shell, Workbox-compatible service worker, Dexie IndexedDB pack cache, idempotent per-field LWW sync
- Streaming AI voice tutor with RAG citations, safety/injection/hallucination guards, ephemeral STT/TTS adapters, live scam SMS checker
- BKT adaptive knowledge tracing + SM-2 spaced repetition with manual mode override
- Tamper-evident Skill Passport (SHA-256 + HMAC-SHA256 + QR + `/verify/[code]`)
- Local opportunity board (22 seeded roles), explainable GBDT matcher (synthetic dataset disclosed), fairness audit, Employer dashboard, AI Career Coach (voice resume + PDF CV + mock interview)
- Community study groups & skill swaps, NGO cohort dashboard (anonymized analytics + mock UPI stipends), Admin CMS (AI draft + mandatory human review)
- DPDP Act consent ledger, export & erasure endpoints, minor/guardian check, PII-redacted JSON logging, Locust load test & GitHub Actions CI

## In Progress / Immediate Next Steps
- Complete first live frontend build (`npm run build`), `bundle:check` (< 150 KB gzipped), Playwright E2E run, Lighthouse low-end Android audit, and real browser screenshots in `docs/assets/`.
- Record native-speaker compressed Opus (~16 kbps) audio files for all 45 lessons (hosted via CDN/object storage or Git LFS).
- Expand `ml/eval_rag.py` gold set from 12 to 100+ queries covering Telugu, Bengali, and Marathi edge cases.
- Replace synthetic job-matcher training set with consented, anonymized pilot outcomes and re-run `ml/eval_bias.py`.

## Planned
- **More Languages**: Kannada, Malayalam, Gujarati, Punjabi, Odia, Assamese, Urdu (RTL verification), Maithili (target 14+ languages).
- **Feature-Phone IVR & SMS**: Swap mock `SMS_PROVIDER` with BSNL/Exotel/Gupshup gateways for 2G daily voice/SMS quizzes.
- **WhatsApp Bot Channel**: Opt-in official webhook exposing the RAG tutor and `"Is this message a scam?"` checker inside WhatsApp.
- **On-Device Model Upgrades**: Opt-in lazy-loaded quantized multilingual models (`WebLLM` / `Transformers.js`, e.g., `Qwen2.5-1.5B` / `SmolLM2`) downloaded over Wi-Fi.
- **Ed25519 / W3C Verifiable Credentials & DigiLocker Bridge**: Upgrade HMAC-SHA256 signatures to asymmetric Ed25519 with `/.well-known/jwks.json`.
- **NGO & Skilling Program Partnerships**: Real pilot cohorts with district skilling missions, SHGs, and ITI centers; real NPCI/UPI stipend payout adapters.
