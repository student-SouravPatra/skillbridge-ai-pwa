# ADR-005: Config-Driven Indian Language Support

- **Status**: Accepted
- **Date**: 2026-12-31

## Context
Launch targets 6 Indian languages (`en`, `hi`, `ta`, `te`, `bn`, `mr` — covering Hindi, Bengali, Marathi, Telugu, and Tamil, ~70.9% of India's mother-tongue speakers per Census 2011 Table C-16, plus English), with future expansion to 14+ languages.

## Decision
Drive all localization from configuration rather than branching code:
- Canonical metadata in `packages/language-config/languages.json`
- UI routing & ICU messages in `apps/web/src/i18n/config.ts` and `apps/web/messages/{code}.json`
- Database `languages` table + `*_i18n` JSONB columns for skills, lessons, packs, quizzes, and credentials
- System + Noto Sans Indic fallback font stack (zero render-blocking external font downloads)

## Consequences
- **Positive**: Adding a language requires 4 small config/JSON steps with zero schema migration or component changes.
- **Negative**: Full audio dubbing and native copywriting for every new lesson remain human editorial work (assisted safely by AI drafts with mandatory review).
