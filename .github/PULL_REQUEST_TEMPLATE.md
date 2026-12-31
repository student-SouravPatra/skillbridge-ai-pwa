## Summary
- What changed and why?

## Area(s) Touched
- [ ] `/apps/web` (Next.js PWA)
- [ ] `/apps/api` (FastAPI)
- [ ] `/ml` (RAG, BKT, Matching, Safety)
- [ ] `/content` (Lessons, i18n, licenses)
- [ ] `/infra` or `.github/`
- [ ] Docs / ADRs

## Verification Checklist
- [ ] No secrets, `.env`, voice recordings, or raw user data committed
- [ ] Backend: `ruff check app tests` and `pytest` pass
- [ ] Frontend (if touched): `npm run lint`, `npm run typecheck`, `npm run build` pass
- [ ] Responsible AI: AI-authored lesson drafts require human review; model card updated if ML changed
- [ ] Accessibility: keyboard focus, contrast, labels, and low-data mode checked
