# SkillBridge AI — Post-Launch Roadmap

## Horizon 1: Language & Regional Reach
- Expand from 6 launch languages (`en`, `hi`, `ta`, `te`, `bn`, `mr`) to **14+ Indian languages** via config-driven `next-intl` bundles: Kannada, Malayalam, Gujarati, Punjabi, Odia, Assamese, Urdu (RTL tested), and Maithili.
- Partner with community translators and native speakers to localize all 45+ lesson audio tracks in compact **Opus 16 kbps** (~120 KB/min).

## Horizon 2: Feature-Phone & Ultra-Low-Connectivity Channels
- **SMS + IVR Gateway**: Swap `SMS_PROVIDER=mock` with BSNL/Exotel/Gupshup adapters so users on 2G feature phones can take daily 1-question quizzes via SMS or toll-free voice call.
- **WhatsApp Bot Channel**: Mirror the RAG-grounded tutor and live scam-checker inside an official opt-in WhatsApp Business webhook so families can verify suspicious messages right inside chat.

## Horizon 3: Stronger Offline & On-Device AI
- **Opt-In On-Device LLM (`WebLLM` / `Transformers.js`)**: Download quantized 1B–2B multilingual models (`Qwen2.5-1.5B-Instruct` / `SmolLM2`) over Wi-Fi strictly after explicit user opt-in for full offline tutoring.
- **Self-Hosted Open-Source Speech**: Deploy optional `faster-whisper-small` and regional `Piper` / `Indic-TTS` voices inside GPU-optional worker containers.
- **Federated / On-Device Personalization**: Train local lesson-pacing and trade-example preference weights inside IndexedDB; explore DP-FedAvg updates with explicit opt-in consent.

## Horizon 4: Adaptive & Credential Ecosystem
- **BKT → DKT Upgrade**: Transition from Bayesian Knowledge Tracing to Deep Knowledge Tracing once ~50K consented interaction sequences are collected.
- **W3C Verifiable Credentials & DigiLocker Bridge**: Upgrade HMAC-SHA256 Skill Passport signatures to asymmetric **Ed25519** keys with public `/.well-known/jwks.json` and explore DigiLocker/Skill India Digital interoperability.
- **Live Cohort Stipends (UPI Auto-Verify)**: Swap the mock stipend ledger behind `StipendPaymentProvider` for licensed NPCI/UPI partner payouts for verified NGO programs.
