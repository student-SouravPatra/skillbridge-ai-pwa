# Content & Lesson Pack Catalog

Lesson content seeded into SkillBridge AI lives canonically in [`apps/api/app/db/seed_data.py`](../apps/api/app/db/seed_data.py) and is packaged via `GET /api/v1/lessons/packs/{slug}/download` into compact offline bundles (JSON + Opus audio reference metadata).

## Modes & Coverage
- **Beginner** (3 skills, 15 lessons): Smartphone Basics, Safe UPI & Scam Defense, Digital Forms & First AI
- **Intermediate** (3 skills, 15 lessons): AI Customer Replies & Translation, Smart Bookkeeping & Shop Ops, Trade Content & Local Marketing
- **Pro** (3 skills, 15 lessons): Prompt Engineering & Automation, Data & Spreadsheet Analytics, Web Coding & Freelance Prep

## Audio Note
No large audio files are committed to git. Production deployments generate compressed Opus (~16 kbps, ~120 KB/min) audio packs using Piper/Coqui TTS and store them in object storage / CDN or Git LFS (`.gitattributes`).
